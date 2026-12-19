//! `PyClient::send_venue` — one file per pymethod (see `mod.rs`).

use super::*;

#[pymethods]
impl PyClient {
    /// Send a venue — `messages.sendMedia` with an `inputMediaVenue`,
    /// Pyrogram's exact mapping (`provider` empty, the foursquare id/type
    /// riding the wire's `venue_id`/`venue_type`). Returns the sent message
    /// JSON (schema `message`), the venue media included.
    ///
    /// Same raw-wire policy as `send_message`: the send itself is a raw
    /// `messages.sendMedia`, so the reply envelope's peer lists are
    /// ingested and the message JSON is built from what the wire echoed.
    #[allow(clippy::too_many_arguments)]
    #[pyo3(signature = (chat_id, latitude, longitude, title, address, foursquare_id = "", foursquare_type = "", disable_notification = false, schedule_date = None, protect_content = false, reply_to_message_id = None, reply_markup_json = None))]
    async fn send_venue(
        &self,
        chat_id: i64,
        latitude: f64,
        longitude: f64,
        title: String,
        address: String,
        foursquare_id: &str,
        foursquare_type: &str,
        disable_notification: bool,
        schedule_date: Option<i32>,
        protect_content: bool,
        reply_to_message_id: Option<i32>,
        reply_markup_json: Option<String>,
    ) -> PyResult<String> {
        let (foursquare_id, foursquare_type) =
            (foursquare_id.to_string(), foursquare_type.to_string());
        let client = self.client.clone();
        let session = Arc::clone(&self.session);
        let cached = self.cached(chat_id);
        let reply_markup = raw_reply_markup_from_json(reply_markup_json.as_deref());
        let peers_full = Arc::clone(&self.peers_full);

        let handle = runtime().handle().clone();
        let result: CoreResult<(Value, PeerRefs)> = handle
            .spawn(async move {
                let media = tl::enums::InputMedia::Venue(tl::types::InputMediaVenue {
                    geo_point: tl::enums::InputGeoPoint::Point(tl::types::InputGeoPoint {
                        lat: latitude,
                        long: longitude,
                        accuracy_radius: None,
                    }),
                    title,
                    address,
                    // Pyrogram's send_venue hardcodes the empty provider.
                    provider: String::new(),
                    venue_id: foursquare_id,
                    venue_type: foursquare_type,
                });

                // A venue sends an empty message — no caption path; the echo
                // carries the venue.
                send_media_and_echo(
                    &client,
                    &session,
                    &peers_full,
                    cached,
                    chat_id,
                    media,
                    "",
                    Vec::new(),
                    SendOptions {
                        silent: disable_notification,
                        schedule_date,
                        noforwards: protect_content,
                    },
                    reply_to_message_id,
                    reply_markup,
                    crate::convert::MEDIA_KIND_VENUE,
                )
                .await
            })
            .await
            .map_err(native_task_panic)?;

        let (message, refs) = result.map_err(to_py_err)?;
        self.cache_extend(refs);
        Ok(message.to_string())
    }
}
