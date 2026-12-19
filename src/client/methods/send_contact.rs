use super::*;

#[pymethods]
impl PyClient {
    /// Send a phone contact. Returns the sent message.
    #[pyo3(signature = (chat_id, phone_number, first_name, last_name = None, vcard = None, send_options: "dict[str, Any] | None" = None, reply_markup: "dict[str, Any] | None" = None))]
    #[allow(clippy::too_many_arguments)]
    async fn send_contact(
        &self,
        chat_id: i64,
        phone_number: String,
        first_name: String,
        last_name: Option<String>,
        vcard: Option<String>,
        send_options: Option<Arg<SendOptionsArg>>,
        reply_markup: Option<Arg<ReplyMarkupArg>>,
    ) -> PyResult<Schema> {
        let options = SendOptions::new(send_options)?;
        let reply_markup = tl_reply_markup(reply_markup)?;

        self.run(move |ctx| async move {
            let media = tl::enums::InputMedia::Contact(tl::types::InputMediaContact {
                phone_number,
                first_name,
                last_name: last_name.unwrap_or_default(),
                vcard: vcard.unwrap_or_default(),
            });

            send_media_and_echo(
                &ctx,
                chat_id,
                media,
                crate::convert::MEDIA_KIND_CONTACT,
                Caption::default(),
                options,
                reply_markup,
            )
            .await
        })
        .await
        .map(Schema)
    }
}
