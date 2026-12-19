use super::*;

#[pymethods]
impl PyClient {
    /// Cache the users and chats of a raw `invoke` reply (each a boxed TL
    /// `User` or `Chat`, as `pyrogram.raw` writes it), as Pyrogram does
    /// with every raw reply, so the peers resolve afterwards. Objects the
    /// bundled schema cannot read are skipped.
    #[pyo3(signature = (users, chats))]
    async fn ingest_raw_peers(&self, users: Vec<Vec<u8>>, chats: Vec<Vec<u8>>) -> PyResult<()> {
        self.run(move |ctx| async move {
            let (users, chats) = decode_peer_lists(&users, &chats);
            ctx.ingest_wire(users, chats).await;
            Ok(())
        })
        .await
    }
}
