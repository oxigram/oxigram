use super::*;

#[pymethods]
impl PyClient {
    /// Send a venue. Returns the sent message JSON.
    #[allow(clippy::too_many_arguments)]
    #[pyo3(signature = (chat_id, latitude, longitude, title, address, foursquare_id = "", foursquare_type = "", disable_notification = false, schedule_date = None, protect_content = false, reply_to = None, reply_markup_json = None))]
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
        reply_to: Option<String>,
        reply_markup_json: Option<String>,
    ) -> PyResult<String> {
        let reply_to = ReplyTo::from_json(reply_to.as_deref())?;
        let (foursquare_id, foursquare_type) =
            (foursquare_id.to_string(), foursquare_type.to_string());
        let reply_markup = reply_markup_from_json(reply_markup_json.as_deref())?;

        self.run(move |ctx| async move {
            let media = tl::enums::InputMedia::Venue(tl::types::InputMediaVenue {
                geo_point: tl::enums::InputGeoPoint::Point(tl::types::InputGeoPoint {
                    lat: latitude,
                    long: longitude,
                    accuracy_radius: None,
                }),
                title,
                address,
                provider: String::new(),
                venue_id: foursquare_id,
                venue_type: foursquare_type,
            });

            send_media_and_echo(
                &ctx,
                chat_id,
                media,
                crate::convert::MEDIA_KIND_VENUE,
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
