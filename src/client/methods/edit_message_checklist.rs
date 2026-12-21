use super::*;
use crate::client::checklists::{ChecklistArg, resolve_checklist_mentions};

#[pymethods]
impl PyClient {
    /// Replace the checklist of a checklist message (`messages.editMessage`
    /// with `inputMediaTodo`); returns the edited message.
    /// `business_connection_id` edits a business account's message.
    #[pyo3(signature = (chat_id, message_id, checklist: "dict[str, Any]", reply_markup: "dict[str, Any] | None" = None, business_connection_id = None))]
    async fn edit_message_checklist(
        &self,
        chat_id: i64,
        message_id: i32,
        checklist: Arg<ChecklistArg>,
        reply_markup: Option<Arg<ReplyMarkupArg>>,
        business_connection_id: Option<String>,
    ) -> PyResult<Schema> {
        let mut media = checklist.0.into_media()?;
        let reply_markup = tl_reply_markup(reply_markup)?;
        self.run(move |ctx| async move {
            resolve_checklist_mentions(&ctx.session, &mut media).await;
            let business = business_connection_id.as_deref();
            let peer: tl::enums::InputPeer = ctx.peer_ref(chat_id).await?.into();
            let request = tl::functions::messages::EditMessage {
                no_webpage: false,
                invert_media: false,
                peer,
                id: message_id,
                message: None,
                media: Some(media),
                reply_markup,
                entities: None,
                schedule_date: None,
                schedule_repeat_period: None,
                quick_reply_shortcut_id: None,
                rich_message: None,
            };
            let updates = ctx.invoke_as(business, request).await?;
            ctx.ingest_updates(&updates).await;
            let mut edited = edited_message_json(&updates, chat_id, message_id, "");
            tag_business(&mut edited, business);
            Ok(edited.into())
        })
        .await
    }
}
