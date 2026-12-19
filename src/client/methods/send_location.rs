//! `PyClient::send_location` — one file per pymethod (see `mod.rs`).

use super::*;

#[pymethods]
impl PyClient {
    /// Send a point on the map — `messages.sendMedia` with an
    /// `inputMediaGeoPoint`, Pyrogram's exact mapping (a bare
    /// `inputGeoPoint`, no accuracy radius). Returns the sent message JSON
    /// (schema `message`), the location media included.
    ///
    /// Same raw-wire policy as `send_message`: the send itself is a raw
    /// `messages.sendMedia`, so the reply envelope's peer lists are
    /// ingested and the message JSON is built from what the wire echoed.
    #[pyo3(signature = (chat_id, latitude, longitude, disable_notification = false, schedule_date = None, protect_content = false, reply_to_message_id = None, reply_markup_json = None))]
    #[allow(clippy::too_many_arguments)]
    async fn send_location(
        &self,
        chat_id: i64,
        latitude: f64,
        longitude: f64,
        disable_notification: bool,
        schedule_date: Option<i32>,
        protect_content: bool,
        reply_to_message_id: Option<i32>,
        reply_markup_json: Option<String>,
    ) -> PyResult<String> {
        let reply_markup = reply_markup_from_json(reply_markup_json.as_deref())?;

        self.run(move |ctx| async move {
            let media = tl::enums::InputMedia::GeoPoint(tl::types::InputMediaGeoPoint {
                geo_point: tl::enums::InputGeoPoint::Point(tl::types::InputGeoPoint {
                    lat: latitude,
                    long: longitude,
                    accuracy_radius: None,
                }),
            });

            // A location sends an empty message — no caption path; the
            // echo carries the location.
            send_media_and_echo(
                &ctx,
                chat_id,
                media,
                crate::convert::MEDIA_KIND_LOCATION,
                Caption::default(),
                SendOptions {
                    silent: disable_notification,
                    schedule_date,
                    noforwards: protect_content,
                    reply_to_message_id,
                },
                reply_markup,
            )
            .await
        })
        .await
        .map(|message| message.to_string())
    }
}
