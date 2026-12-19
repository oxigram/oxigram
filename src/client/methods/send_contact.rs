use super::*;

#[pymethods]
impl PyClient {
    /// Send a phone contact. Returns the sent message JSON.
    #[allow(clippy::too_many_arguments)]
    #[pyo3(signature = (chat_id, phone_number, first_name, last_name = None, vcard = None, disable_notification = false, schedule_date = None, protect_content = false, reply_to = None, reply_markup_json = None))]
    async fn send_contact(
        &self,
        chat_id: i64,
        phone_number: String,
        first_name: String,
        last_name: Option<String>,
        vcard: Option<String>,
        disable_notification: bool,
        schedule_date: Option<i32>,
        protect_content: bool,
        reply_to: Option<String>,
        reply_markup_json: Option<String>,
    ) -> PyResult<String> {
        let reply_to = ReplyTo::from_json(reply_to.as_deref())?;
        let reply_markup = reply_markup_from_json(reply_markup_json.as_deref())?;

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
                SendOptions {
                    silent: disable_notification,
                    schedule_date,
                    noforwards: protect_content,
                    reply_to,
                },
                reply_markup,
            )
            .await
        })
        .await
        .map(|message| message.to_string())
    }
}
