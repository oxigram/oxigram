use super::*;

#[pymethods]
impl PyClient {
    /// Open the session file, start the connection pool and connect to
    /// Telegram. The device and app fields are what `initConnection`
    /// reports (grammers' defaults when left out); requests sleep through
    /// flood waits of up to `sleep_threshold` seconds, then raise.
    /// `proxy_url` (`socks5://[user:password@]host:port`) routes every
    /// connection through a SOCKS5 proxy.
    #[new]
    #[pyo3(signature = (api_id, api_hash, session_path, device_model = None, system_version = None, app_version = None, lang_code = None, ipv6 = false, sleep_threshold = 10, proxy_url = None))]
    #[allow(clippy::too_many_arguments)]
    fn new(
        api_id: i32,
        api_hash: String,
        session_path: String,
        device_model: Option<String>,
        system_version: Option<String>,
        app_version: Option<String>,
        lang_code: Option<String>,
        ipv6: bool,
        sleep_threshold: u64,
        proxy_url: Option<String>,
    ) -> PyResult<Self> {
        if api_id <= 0 {
            return Err(config_err("api_id must be a positive integer"));
        }
        let mut params = ConnectionParams {
            use_ipv6: ipv6,
            retry_policy: Box::new(AutoSleep {
                threshold: Duration::from_secs(sleep_threshold),
                ..AutoSleep::default()
            }),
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
        let (client, session, handle, updates_rx) = runtime().block_on(async {
            let session = match SqliteSession::open(&session_path).await {
                Ok(session) => Arc::new(session),
                Err(e) => {
                    return Err(config_err(format!(
                        "failed to open session file {session_path:?}: {e}"
                    )))
                }
            };

            let SenderPool {
                runner,
                updates,
                handle,
            } = SenderPool::with_configuration(Arc::clone(&session), api_id, params);

            let client = Client::new(handle.clone());
            // Drive the pool on the shared runtime; it lives until quit().
            tokio::spawn(runner.run());

            Ok((client, session, handle, updates))
        })?;

        Ok(Self {
            api_id,
            api_hash,
            client,
            session,
            handle,
            peers: Arc::new(Mutex::new(HashMap::new())),
            peers_full: Arc::new(Mutex::new(HashMap::new())),
            updates_rx: Mutex::new(Some(updates_rx)),
            stream: Arc::new(Mutex::new(None)),
            cancel_slot: Mutex::new(None),
            stopped: AtomicBool::new(false),
        })
    }
}
