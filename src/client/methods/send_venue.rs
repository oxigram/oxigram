use super::*;

#[pymethods]
impl PyClient {
    /// Send a venue. Returns the sent message.
    #[pyo3(signature = (chat_id, latitude, longitude, title, address, foursquare_id = "", foursquare_type = "", send_options: "dict[str, Any] | None" = None, reply_markup: "dict[str, Any] | None" = None))]
    #[allow(clippy::too_many_arguments)]
    async fn send_venue(
        &self,
        chat_id: i64,
        latitude: f64,
        longitude: f64,
        title: String,
        address: String,
        foursquare_id: &str,
        foursquare_type: &str,
        send_options: Option<Arg<SendOptionsArg>>,
        reply_markup: Option<Arg<ReplyMarkupArg>>,
    ) -> PyResult<Schema> {
        let options = SendOptions::new(send_options)?;
        let (foursquare_id, foursquare_type) =
            (foursquare_id.to_string(), foursquare_type.to_string());
        let reply_markup = tl_reply_markup(reply_markup)?;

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
                options,
                reply_markup,
            )
            .await
        })
        .await
        .map(Schema)
    }
}
