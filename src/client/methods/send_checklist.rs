use super::*;
use crate::client::checklists::{ChecklistArg, resolve_checklist_mentions};
use crate::convert::MEDIA_KIND_CHECKLIST;

#[pymethods]
impl PyClient {
    /// Send a checklist (`inputMediaTodo`): `checklist` carries the Bot
    /// API's `InputChecklist` fields, its entities already parsed. Returns
    /// the sent message.
    #[pyo3(signature = (chat_id, checklist: "dict[str, Any]", send_options: "dict[str, Any] | None" = None, reply_markup: "dict[str, Any] | None" = None))]
    async fn send_checklist(
        &self,
        chat_id: i64,
        checklist: Arg<ChecklistArg>,
        send_options: Option<Arg<SendOptionsArg>>,
        reply_markup: Option<Arg<ReplyMarkupArg>>,
    ) -> PyResult<Schema> {
        let options = SendOptions::new(send_options)?;
        let reply_markup = tl_reply_markup(reply_markup)?;
        let mut media = checklist.0.into_media()?;
        self.run(move |ctx| async move {
            resolve_checklist_mentions(&ctx.session, &mut media).await;
            send_media_and_echo(
                &ctx,
                chat_id,
                media,
                MEDIA_KIND_CHECKLIST,
                Caption::default(),
                options,
                reply_markup,
            )
            .await
            .map(Schema)
        })
        .await
    }
}
