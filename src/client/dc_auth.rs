//! Calls to a DC other than the home one. A new connection there has an auth
//! key of its own that no account is logged in on, so Telegram answers
//! `AUTH_KEY_UNREGISTERED` until the login is copied over from the home DC.

use std::collections::HashMap;
use std::future::Future;

use grammers_client::InvocationError;
use grammers_session::Session;
use grammers_tl_types as tl;
use tokio::sync::Mutex;

use crate::client::context::Ctx;

/// How often a login copy is tried when Telegram refuses the exported bytes.
const COPY_ATTEMPTS: u32 = 3;

/// How many times the login was copied to each DC. Counting, rather than
/// remembering that it was done, lets a DC whose key was replaced get the
/// login again.
#[derive(Default)]
pub(crate) struct DcAuth(Mutex<HashMap<i32, u64>>);

impl DcAuth {
    /// Run `call` and, if the DC does not know the login, `copy` the login
    /// there and run it once more. Calls that fail together share one copy.
    async fn with_login<T, Call, Copy>(
        &self,
        dc_id: i32,
        call: impl Fn() -> Call,
        copy: impl FnOnce() -> Copy,
    ) -> Result<T, InvocationError>
    where
        Call: Future<Output = Result<T, InvocationError>>,
        Copy: Future<Output = Result<(), InvocationError>>,
    {
        // Waits for a copy in progress, which this call may need.
        let seen = self.0.lock().await.get(&dc_id).copied().unwrap_or(0);
        match call().await {
            Err(e) if is_rpc(&e, "AUTH_KEY_UNREGISTERED") => {}
            result => return result,
        }
        {
            let mut copies = self.0.lock().await;
            let count = copies.entry(dc_id).or_default();
            if *count == seen {
                copy().await?;
                *count += 1;
            }
        }
        call().await
    }
}

fn is_rpc(error: &InvocationError, name: &str) -> bool {
    matches!(error, InvocationError::Rpc(rpc) if rpc.name == name)
}

impl Ctx {
    /// Invoke `request` on the DC `dc_id`, logging in there first if needed.
    pub(crate) async fn invoke_in_dc<R: tl::RemoteCall>(
        &self,
        dc_id: i32,
        request: &R,
    ) -> Result<R::Return, InvocationError> {
        // On the home DC the error means the login itself is gone.
        if dc_id
            == self
                .session
                .home_dc_id()
                .map_err(|e| InvocationError::Session(Box::new(e)))?
        {
            return self.client.invoke_in_dc(dc_id, request).await;
        }
        self.dc_auth
            .with_login(
                dc_id,
                || self.client.invoke_in_dc(dc_id, request),
                || self.copy_login(dc_id),
            )
            .await
    }

    async fn copy_login(&self, dc_id: i32) -> Result<(), InvocationError> {
        let mut attempt = 1;
        loop {
            let tl::enums::auth::ExportedAuthorization::Authorization(exported) = self
                .client
                .invoke(&tl::functions::auth::ExportAuthorization { dc_id })
                .await?;
            let import = tl::functions::auth::ImportAuthorization {
                id: exported.id,
                bytes: exported.bytes,
            };
            match self.client.invoke_in_dc(dc_id, &import).await {
                Err(e) if attempt < COPY_ATTEMPTS && is_rpc(&e, "AUTH_BYTES_INVALID") => {
                    attempt += 1;
                }
                result => return result.map(drop),
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use std::sync::atomic::{AtomicU32, Ordering::SeqCst};

    use grammers_client::sender::RpcError;

    use super::*;

    fn rpc(code: i32, name: &str) -> InvocationError {
        InvocationError::Rpc(RpcError::from(tl::types::RpcError {
            error_code: code,
            error_message: name.into(),
        }))
    }

    /// A DC whose key is logged in once `copy` ran.
    #[derive(Default)]
    struct FakeDc {
        logged_in: AtomicU32,
        calls: AtomicU32,
        copies: AtomicU32,
    }

    impl FakeDc {
        async fn call(&self) -> Result<bool, InvocationError> {
            self.calls.fetch_add(1, SeqCst);
            let logged_in = self.logged_in.load(SeqCst) == 1;
            tokio::task::yield_now().await;
            if logged_in {
                Ok(true)
            } else {
                Err(rpc(401, "AUTH_KEY_UNREGISTERED"))
            }
        }

        async fn copy(&self) -> Result<(), InvocationError> {
            self.copies.fetch_add(1, SeqCst);
            tokio::task::yield_now().await;
            self.logged_in.store(1, SeqCst);
            Ok(())
        }
    }

    #[tokio::test]
    async fn an_unknown_login_is_copied_and_the_call_retried() {
        let (auth, dc) = (DcAuth::default(), FakeDc::default());
        for _ in 0..2 {
            assert!(
                auth.with_login(4, || dc.call(), || dc.copy())
                    .await
                    .unwrap()
            );
        }
        assert_eq!(dc.copies.load(SeqCst), 1);
        assert_eq!(dc.calls.load(SeqCst), 3);

        // the DC's key was replaced: the login is copied again
        dc.logged_in.store(0, SeqCst);
        assert!(
            auth.with_login(4, || dc.call(), || dc.copy())
                .await
                .unwrap()
        );
        assert_eq!(dc.copies.load(SeqCst), 2);
    }

    #[tokio::test]
    async fn calls_failing_together_share_one_copy() {
        let (auth, dc) = (DcAuth::default(), FakeDc::default());
        let edit = || auth.with_login(4, || dc.call(), || dc.copy());
        let (a, b, c) = tokio::join!(edit(), edit(), edit());
        assert!(a.unwrap() && b.unwrap() && c.unwrap());
        assert_eq!(dc.copies.load(SeqCst), 1);
        assert_eq!(dc.calls.load(SeqCst), 6);
    }

    #[tokio::test]
    async fn other_errors_and_failed_copies_are_raised() {
        let auth = DcAuth::default();
        let dc = FakeDc::default();
        let error = auth
            .with_login(
                4,
                || async { Err::<bool, _>(rpc(400, "MESSAGE_NOT_MODIFIED")) },
                || dc.copy(),
            )
            .await
            .unwrap_err();
        assert!(is_rpc(&error, "MESSAGE_NOT_MODIFIED"));
        assert_eq!(dc.copies.load(SeqCst), 0);

        let error = auth
            .with_login(4, || dc.call(), || async { Err(rpc(400, "DC_ID_INVALID")) })
            .await
            .unwrap_err();
        assert!(is_rpc(&error, "DC_ID_INVALID"));
        assert_eq!(dc.calls.load(SeqCst), 1);
    }

    #[tokio::test]
    async fn a_login_still_unknown_after_the_copy_is_raised() {
        let (auth, dc) = (DcAuth::default(), FakeDc::default());
        let error = auth
            .with_login(4, || dc.call(), || async { Ok(()) })
            .await
            .unwrap_err();
        assert!(is_rpc(&error, "AUTH_KEY_UNREGISTERED"));
        assert_eq!(dc.calls.load(SeqCst), 2);
    }
}
