use super::*;
use crate::client::widgets::WidgetArg;
use crate::convert::MEDIA_KIND_WIDGET;

#[pymethods]
impl PyClient {
    /// Send an HTML widget: `widget` carries the Bot API's `sendWidget`
    /// fields (`inputMediaWidget`), or a shared widget's `widget_id` and
    /// `chat_data` to send it again (`inputMediaWidgetId`); `caption` and
    /// `entities` are its caption. Returns the sent message.
    #[pyo3(signature = (chat_id, widget: "dict[str, Any]", caption = "", entities: "list[dict[str, Any]] | None" = None, send_options: "dict[str, Any] | None" = None, reply_markup: "dict[str, Any] | None" = None))]
    async fn send_widget(
        &self,
        chat_id: i64,
        widget: Arg<WidgetArg>,
        caption: &str,
        entities: Option<Arg<Vec<Entity>>>,
        send_options: Option<Arg<SendOptionsArg>>,
        reply_markup: Option<Arg<ReplyMarkupArg>>,
    ) -> PyResult<Schema> {
        let options = SendOptions::new(send_options)?;
        let entities = tl_entities(entities)?;
        let reply_markup = tl_reply_markup(reply_markup)?;
        let media = widget.0.into_media();
        let caption = caption.to_string();
        self.run(move |ctx| async move {
            send_media_and_echo(
                &ctx,
                chat_id,
                media,
                MEDIA_KIND_WIDGET,
                Caption {
                    text: caption,
                    entities,
                },
                options,
                reply_markup,
            )
            .await
            .map(Schema)
        })
        .await
    }
}
