//! `PyClient::get_chat_history_count` — one file per pymethod (see `mod.rs`).

use super::*;

#[pymethods]
impl PyClient {
    /// The number of messages a chat holds — Pyrogram's
    /// `get_chat_history_count` figure: a one-message `messages.getHistory`
    /// window. Private chats and basic groups answer `messages.messages`
    /// (no count field — the wire limitation Pyrogram documents: the page
    /// length is all the server says there), supergroups and channels
    /// answer `channelMessages` with the real total.
    async fn get_chat_history_count(&self, chat_id: i64) -> PyResult<usize> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;

            let res = ctx
                .client
                .invoke(&tl::functions::messages::GetHistory {
                    peer: peer_ref.into(),
                    offset_id: 0,
                    offset_date: 0,
                    add_offset: 0,
                    limit: 1,
                    max_id: 0,
                    min_id: 0,
                    hash: 0,
                })
                .await
                .map_err(|e| invocation_payload(&e))?;

            let (count, users, chats) = match res {
                tl::enums::messages::Messages::Messages(m) => (m.messages.len(), m.users, m.chats),
                tl::enums::messages::Messages::Slice(m) => (m.count as usize, m.users, m.chats),
                tl::enums::messages::Messages::ChannelMessages(m) => {
                    (m.count as usize, m.users, m.chats)
                }
                // hash-addressed requests only; the Python layer never
                // sends one — the count it carries is all there is to say.
                tl::enums::messages::Messages::NotModified(m) => {
                    (m.count as usize, Vec::new(), Vec::new())
                }
            };
            ctx.ingest_wire(users, chats).await;
            Ok(count)
        })
        .await
    }
}
