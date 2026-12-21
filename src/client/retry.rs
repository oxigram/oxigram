//! The retry policy every native request runs under.

use std::ops::ControlFlow;
use std::time::Duration;

use grammers_client::InvocationError;
use grammers_client::sender::{AutoSleep, RetryContext, RetryPolicy};

/// Pyrogram's flood handling: sleep through every flood wait of up to
/// `threshold` and retry, however many come in a row, and raise the first
/// longer one. grammers' [`AutoSleep`] sleeps through one flood wait only,
/// so a busy chat's second short wait would reach the caller. Anything else
/// (I/O errors) is left to [`AutoSleep`]'s defaults.
pub(crate) struct FloodSleep {
    pub(crate) threshold: Duration,
    pub(crate) fallback: AutoSleep,
}

impl FloodSleep {
    pub(crate) fn new(threshold: Duration) -> Self {
        Self {
            threshold,
            fallback: AutoSleep::default(),
        }
    }
}

impl RetryPolicy for FloodSleep {
    fn should_retry(&self, ctx: &RetryContext) -> ControlFlow<(), Duration> {
        match &ctx.error {
            InvocationError::Rpc(rpc) if rpc.code == 420 => match rpc.value {
                Some(seconds) if u64::from(seconds) <= self.threshold.as_secs() => {
                    ControlFlow::Continue(Duration::from_secs(seconds.into()))
                }
                _ => ControlFlow::Break(()),
            },
            _ => self.fallback.should_retry(ctx),
        }
    }
}

#[cfg(test)]
mod tests {
    use std::num::NonZeroU32;

    use grammers_client::sender::RpcError;
    use grammers_tl_types as tl;

    use super::*;

    fn flood(seconds: u32, fail_count: u32) -> RetryContext {
        RetryContext {
            fail_count: NonZeroU32::new(fail_count).unwrap(),
            slept_so_far: Duration::ZERO,
            error: InvocationError::Rpc(RpcError::from(tl::types::RpcError {
                error_code: 420,
                error_message: format!("FLOOD_WAIT_{seconds}"),
            })),
        }
    }

    #[test]
    fn short_floods_are_slept_through_however_many_come() {
        let policy = FloodSleep::new(Duration::from_secs(10));
        for fail_count in [1, 2, 5, 50] {
            assert_eq!(
                policy.should_retry(&flood(3, fail_count)),
                ControlFlow::Continue(Duration::from_secs(3))
            );
        }
        assert_eq!(
            policy.should_retry(&flood(10, 1)),
            ControlFlow::Continue(Duration::from_secs(10))
        );
    }

    #[test]
    fn floods_over_the_threshold_are_raised() {
        let policy = FloodSleep::new(Duration::from_secs(10));
        assert_eq!(policy.should_retry(&flood(11, 1)), ControlFlow::Break(()));
        let never = FloodSleep::new(Duration::ZERO);
        assert_eq!(never.should_retry(&flood(1, 1)), ControlFlow::Break(()));
    }

    #[test]
    fn other_rpc_errors_are_raised() {
        let policy = FloodSleep::new(Duration::from_secs(10));
        let ctx = RetryContext {
            fail_count: NonZeroU32::MIN,
            slept_so_far: Duration::ZERO,
            error: InvocationError::Rpc(RpcError::from(tl::types::RpcError {
                error_code: 400,
                error_message: "MESSAGE_NOT_MODIFIED".into(),
            })),
        };
        assert_eq!(policy.should_retry(&ctx), ControlFlow::Break(()));
    }
}
