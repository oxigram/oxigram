use std::path::Path;

use crate::client::retry::FloodSleep;
use crate::session::{PyrogramSession, SessionSeed};

use super::*;

/// A Pyrogram session string's fields: DC id, API id (`None` in old
/// strings), test-mode flag, auth key, user id and bot flag.
type SessionStringFields = (i32, Option<i32>, bool, Vec<u8>, i64, bool);

#[pymethods]
impl PyClient {
    /// Open the Pyrogram session file at `session_path` (or an in-memory
    /// session when it is `None`, filled from `session_string` if given),
    /// start the connection pool and connect to Telegram. The device and app fields are what `initConnection`
    /// reports (grammers' defaults when left out); requests sleep through
    /// flood waits of up to `sleep_threshold` seconds, then raise.
    /// `proxy_url` (`socks5://[user:password@]host:port`) routes every
    /// connection through a SOCKS5 proxy, and `test_mode` connects to
    /// Telegram's test datacenters.
    #[new]
    #[pyo3(signature = (api_id, api_hash, session_path, device_model = None, system_version = None, app_version = None, lang_code = None, ipv6 = false, sleep_threshold = 10, proxy_url = None, test_mode = false, session_string: "tuple[int, int | None, bool, bytes, int, bool] | None" = None))]
    #[allow(clippy::too_many_arguments)]
    fn new(
        api_id: i32,
        api_hash: String,
        session_path: Option<String>,
        device_model: Option<String>,
        system_version: Option<String>,
        app_version: Option<String>,
        lang_code: Option<String>,
        ipv6: bool,
        sleep_threshold: u64,
        proxy_url: Option<String>,
        test_mode: bool,
        session_string: Option<SessionStringFields>,
    ) -> PyResult<Self> {
        if api_id <= 0 {
            return Err(config_err("api_id must be a positive integer"));
        }
        let mut params = ConnectionParams {
            use_ipv6: ipv6,
            retry_policy: Box::new(FloodSleep::new(Duration::from_secs(sleep_threshold))),
            proxy_url,
            ..Default::default()
        };
        if let Some(device_model) = device_model {
            params.device_model = device_model;
        }
        if let Some(system_version) = system_version {
            params.system_version = system_version;
        }
        if let Some(app_version) = app_version {
            params.app_version = app_version;
        }
        if let Some(lang_code) = lang_code {
            params.system_lang_code = lang_code.clone();
            params.lang_code = lang_code;
        }
        let seed = session_string.map(
            |(dc_id, string_api_id, test_mode, auth_key, user_id, is_bot)| SessionSeed {
                dc_id,
                api_id: string_api_id,
                test_mode,
                auth_key,
                user_id,
                is_bot,
            },
        );
        let session = PyrogramSession::open(
            session_path.as_deref().map(Path::new),
            api_id,
            test_mode,
            seed,
        )
        .map_err(|e| {
            config_err(match &session_path {
                Some(path) => format!("failed to open session file {path:?}: {e}"),
                None => format!("failed to open the session: {e}"),
            })
        })?;
        let session = Arc::new(session);
        let (client, handle, updates_rx) = runtime().block_on(async {
            let SenderPool {
                runner,
                updates,
                handle,
            } = SenderPool::with_configuration(Arc::clone(&session), api_id, params);

            let client = Client::new(handle.clone());
            // Drive the pool on the shared runtime; it lives until quit().
            tokio::spawn(runner.run());

            (client, handle, updates)
        });

        Ok(Self {
            api_id,
            api_hash,
            client,
            session,
            handle,
            peers: Arc::new(Mutex::new(HashMap::new())),
            peers_full: Arc::new(Mutex::new(HashMap::new())),
            dc_auth: Arc::default(),
            updates_rx: Mutex::new(Some(updates_rx)),
            stream: Arc::new(Mutex::new(None)),
            cancel_slot: Mutex::new(None),
            pump: tokio::sync::Mutex::new(None),
            with_raw: Arc::new(AtomicBool::new(false)),
            stopped: AtomicBool::new(false),
        })
    }
}
