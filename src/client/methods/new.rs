use std::net::{Ipv4Addr, Ipv6Addr, SocketAddrV4, SocketAddrV6};

use grammers_session::types::DcOption;

use super::*;

/// Telegram's test datacenters (`test_mode`), as Pyrogram knows them.
const TEST_DATACENTERS: [(i32, Ipv4Addr, Ipv6Addr); 3] = [
    (
        1,
        Ipv4Addr::new(149, 154, 175, 10),
        Ipv6Addr::new(0x2001, 0xb28, 0xf23d, 0xf001, 0, 0, 0, 0xe),
    ),
    (
        2,
        Ipv4Addr::new(149, 154, 167, 40),
        Ipv6Addr::new(0x2001, 0x67c, 0x4e8, 0xf002, 0, 0, 0, 0xe),
    ),
    (
        3,
        Ipv4Addr::new(149, 154, 175, 117),
        Ipv6Addr::new(0x2001, 0xb28, 0xf23d, 0xf003, 0, 0, 0, 0xe),
    ),
];

/// Point the session at the test datacenters. A datacenter it knew at
/// another address loses its auth key there: keys are per server.
async fn use_test_datacenters(session: &SqliteSession) -> Result<(), String> {
    for (id, ipv4, ipv6) in TEST_DATACENTERS {
        let ipv4 = SocketAddrV4::new(ipv4, 443);
        let current = session.dc_option(id).map_err(|e| e.to_string())?;
        if current.as_ref().is_some_and(|option| option.ipv4 == ipv4) {
            continue;
        }
        session
            .set_dc_option(&DcOption {
                id,
                ipv4,
                ipv6: SocketAddrV6::new(ipv6, 443, 0, 0),
                auth_key: None,
            })
            .await
            .map_err(|e| e.to_string())?;
    }
    Ok(())
}

#[pymethods]
impl PyClient {
    /// Open the session file, start the connection pool and connect to
    /// Telegram. The device and app fields are what `initConnection`
    /// reports (grammers' defaults when left out); requests sleep through
    /// flood waits of up to `sleep_threshold` seconds, then raise.
    /// `proxy_url` (`socks5://[user:password@]host:port`) routes every
    /// connection through a SOCKS5 proxy, and `test_mode` connects to
    /// Telegram's test datacenters.
    #[new]
    #[pyo3(signature = (api_id, api_hash, session_path, device_model = None, system_version = None, app_version = None, lang_code = None, ipv6 = false, sleep_threshold = 10, proxy_url = None, test_mode = false))]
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
        test_mode: bool,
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
            if test_mode {
                use_test_datacenters(&session)
                    .await
                    .map_err(|e| config_err(format!("failed to use the test datacenters: {e}")))?;
            }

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

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_mode_points_the_session_at_the_test_datacenters() {
        let dir = std::env::temp_dir().join(format!("oxigram-test-dc-{}", std::process::id()));
        std::fs::create_dir_all(&dir).unwrap();
        let path = dir.join("t.session");
        runtime().block_on(async {
            let session = SqliteSession::open(&path).await.unwrap();
            let production = session.dc_option(2).unwrap().unwrap();
            assert_ne!(*production.ipv4.ip(), TEST_DATACENTERS[1].1);

            use_test_datacenters(&session).await.unwrap();
            let test = session.dc_option(2).unwrap().unwrap();
            assert_eq!(*test.ipv4.ip(), Ipv4Addr::new(149, 154, 167, 40));
            assert!(test.auth_key.is_none());
            // a key made on the test datacenter stays
            session
                .set_dc_option(&DcOption {
                    auth_key: Some([7; 256]),
                    ..test
                })
                .await
                .unwrap();
            use_test_datacenters(&session).await.unwrap();
            assert!(session.dc_option(2).unwrap().unwrap().auth_key.is_some());
        });
        std::fs::remove_dir_all(&dir).unwrap();
    }
}
