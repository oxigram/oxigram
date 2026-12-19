use super::*;

#[pymethods]
impl PyClient {
    /// The groups near a location, as a JSON list of `chat` objects with
    /// their `distance` in meters.
    #[pyo3(signature = (latitude, longitude))]
    async fn get_nearby_chats(&self, latitude: f64, longitude: f64) -> PyResult<String> {
        self.run(move |ctx| async move {
            let updates = ctx
                .invoke(&tl::functions::contacts::GetLocated {
                    background: false,
                    geo_point: tl::enums::InputGeoPoint::Point(tl::types::InputGeoPoint {
                        lat: latitude,
                        long: longitude,
                        accuracy_radius: None,
                    }),
                    self_expires: None,
                })
                .await?;
            let tl::enums::Updates::Updates(reply) = updates else {
                return Ok("[]".to_owned());
            };
            let distances: Vec<(PeerId, i32)> = reply
                .updates
                .iter()
                .filter_map(|update| match update {
                    tl::enums::Update::PeerLocated(located) => Some(&located.peers),
                    _ => None,
                })
                .flatten()
                .filter_map(|located| match located {
                    tl::enums::PeerLocated::Located(located) => {
                        Some((PeerId::from(located.peer.clone()), located.distance))
                    }
                    tl::enums::PeerLocated::PeerSelfLocated(_) => None,
                })
                .collect();
            let peers = ctx.ingest_wire(Vec::new(), reply.chats).await;
            let chats: Vec<Value> = peers
                .iter()
                .map(|peer| {
                    let mut chat = peer_json(peer);
                    let distance = distances
                        .iter()
                        .find(|(id, _)| *id == peer.id())
                        .map(|(_, distance)| *distance);
                    chat["distance"] = json!(distance);
                    chat
                })
                .collect();
            Ok(Value::from(chats).to_string())
        })
        .await
    }
}
