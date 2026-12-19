//! `PyClient::ban_chat_member` — one file per pymethod (see `mod.rs`).

use super::*;

#[pymethods]
impl PyClient {
    /// Ban (and kick) a member. `until_date` is a unix timestamp, if any.
    ///
    /// Raw `channels.editBanned` / `messages.deleteChatUser` via
    /// `edit_banned_raw` — same wire calls as grammers' builder, with the
    /// reply's peers kept.
    #[pyo3(signature = (chat_id, user_id, until_date = None))]
    async fn ban_chat_member(
        &self,
        chat_id: i64,
        user_id: i64,
        until_date: Option<i32>,
    ) -> PyResult<()> {
        self.run(move |ctx| async move {
            let chat_ref = ctx.peer_ref(chat_id).await?;
            let user_ref = ctx.peer_ref(user_id).await?;

            let mut rights = all_allowed_banned_rights();
            rights.view_messages = true;
            rights.send_messages = true;
            rights.send_media = true;
            rights.send_stickers = true;
            rights.send_gifs = true;
            rights.send_games = true;
            rights.send_inline = true;
            rights.embed_links = true;
            rights.send_polls = true;
            rights.until_date = until_date.unwrap_or(0);

            edit_banned_raw(&ctx, chat_ref, user_ref, rights).await
        })
        .await
    }
}
