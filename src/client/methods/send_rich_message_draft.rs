use super::*;
use crate::client::media::AlbumItem;
use crate::client::rich_messages::{InputRichMessageArg, RichSend};

#[pymethods]
impl PyClient {
    /// Stream a partial rich message to a private chat while it is being
    /// generated (`messages.setTyping` with an
    /// `inputSendMessageRichMessageDraftAction` whose `random_id` is
    /// `draft_id`); `rich_message` and `media` are as in
    /// `send_rich_message`. `can_stop` shows the user a button to stop the
    /// drafts, `keep_on_stop` keeps the draft when it is pressed. Returns
    /// `True` on success.
    #[pyo3(signature = (chat_id, draft_id, rich_message: "dict[str, Any]", media = None, message_thread_id = None, can_stop = false, keep_on_stop = false))]
    #[allow(clippy::too_many_arguments)]
    async fn send_rich_message_draft(
        &self,
        chat_id: i64,
        draft_id: i64,
        rich_message: Arg<InputRichMessageArg>,
        media: Option<Vec<AlbumItem>>,
        message_thread_id: Option<i32>,
        can_stop: bool,
        keep_on_stop: bool,
    ) -> PyResult<bool> {
        let rich = RichSend::new(rich_message, media)?;
        self.run(move |ctx| async move {
            let rich_message = rich.input(&ctx, Some(chat_id), None).await?;
            let peer = ctx.peer_ref(chat_id).await?.into();
            let action = tl::enums::SendMessageAction::InputSendMessageRichMessageDraftAction(
                tl::types::InputSendMessageRichMessageDraftAction {
                    can_stop,
                    keep_on_stop,
                    random_id: draft_id,
                    rich_message,
                },
            );
            ctx.invoke(&tl::functions::messages::SetTyping {
                peer,
                top_msg_id: message_thread_id,
                action,
            })
            .await
        })
        .await
    }
}
