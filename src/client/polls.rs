//! Polls past Pyrogram 2.0.106: what `send_poll` takes beyond Pyrogram's
//! arguments, media included.

use grammers_tl_types as tl;
use pyo3::PyResult;
use serde::Deserialize;

use crate::client::bridge::{CoreResult, err_payload, flag};
use crate::client::context::Ctx;
use crate::client::media::{GroupItem, group_item_media};
use crate::client::messaging::{Entity, input_geo_point};

/// Media attached to a poll, its quiz explanation or an option (the Bot
/// API's `InputPollMedia`, `InputPollOptionMedia`): a file, by its index in
/// the files sent beside the poll, or a location, venue or link.
#[derive(Deserialize)]
#[serde(tag = "kind", rename_all = "snake_case")]
pub(crate) enum PollMediaArg {
    File {
        index: usize,
    },
    Location {
        latitude: f64,
        longitude: f64,
        #[serde(default)]
        horizontal_accuracy: Option<f64>,
    },
    Venue {
        latitude: f64,
        longitude: f64,
        #[serde(default)]
        title: String,
        #[serde(default)]
        address: String,
        #[serde(default)]
        provider: String,
        #[serde(default)]
        venue_id: String,
        #[serde(default)]
        venue_type: String,
    },
    Link {
        url: String,
    },
}

impl PollMediaArg {
    /// The media on the wire. Files (taken out of `files`, each used once)
    /// go through `messages.uploadMedia` to `peer` first, as album members
    /// do.
    pub(crate) async fn resolve(
        self,
        ctx: &Ctx,
        chat_id: i64,
        peer: &tl::enums::InputPeer,
        files: &mut [Option<GroupItem>],
        business: Option<&str>,
    ) -> CoreResult<tl::enums::InputMedia> {
        Ok(match self {
            Self::File { index } => {
                let item = files
                    .get_mut(index)
                    .and_then(Option::take)
                    .ok_or_else(|| err_payload("config", format!("no poll media file {index}")))?;
                group_item_media(ctx, chat_id, peer, item, business).await?
            }
            Self::Location {
                latitude,
                longitude,
                horizontal_accuracy,
            } => tl::enums::InputMedia::GeoPoint(tl::types::InputMediaGeoPoint {
                geo_point: input_geo_point(latitude, longitude, horizontal_accuracy),
            }),
            Self::Venue {
                latitude,
                longitude,
                title,
                address,
                provider,
                venue_id,
                venue_type,
            } => tl::enums::InputMedia::Venue(tl::types::InputMediaVenue {
                geo_point: input_geo_point(latitude, longitude, None),
                title,
                address,
                provider,
                venue_id,
                venue_type,
            }),
            // optional: the link is the option's media, not a preview of
            // its text
            Self::Link { url } => tl::enums::InputMedia::WebPage(tl::types::InputMediaWebPage {
                force_large_media: false,
                force_small_media: false,
                optional: true,
                url,
            }),
        })
    }
}

/// What a poll carries past Pyrogram 2.0.106 (Bot API 7.3 to 10.0), in one
/// argument so that Pyrogram-style sends leave it out.
#[derive(Deserialize, Default)]
pub(crate) struct PollExtrasArg {
    #[serde(default)]
    pub(crate) question_entities: Option<Vec<Entity>>,
    /// Per option, in order: its entities, if any.
    #[serde(default)]
    pub(crate) option_entities: Option<Vec<Option<Vec<Entity>>>>,
    /// Every correct option of a quiz, 0-based; overrides
    /// `correct_option_id`.
    #[serde(default)]
    pub(crate) correct_option_ids: Option<Vec<i32>>,
    #[serde(default)]
    pub(crate) allows_revoting: Option<bool>,
    #[serde(default, deserialize_with = "flag")]
    pub(crate) shuffle_options: bool,
    #[serde(default, deserialize_with = "flag")]
    pub(crate) allow_adding_options: bool,
    #[serde(default, deserialize_with = "flag")]
    pub(crate) hide_results_until_closes: bool,
    #[serde(default, deserialize_with = "flag")]
    pub(crate) members_only: bool,
    #[serde(default)]
    pub(crate) country_codes: Option<Vec<String>>,
    /// The poll message's text, shown with the poll.
    #[serde(default)]
    pub(crate) description: Option<String>,
    #[serde(default)]
    pub(crate) description_entities: Option<Vec<Entity>>,
    /// The media of the poll's description.
    #[serde(default)]
    pub(crate) media: Option<PollMediaArg>,
    /// The media of a quiz's explanation.
    #[serde(default)]
    pub(crate) explanation_media: Option<PollMediaArg>,
    /// Per option, in order: its media, if any.
    #[serde(default)]
    pub(crate) option_media: Option<Vec<Option<PollMediaArg>>>,
}

pub(crate) fn entity_list(
    entities: Option<Vec<Entity>>,
) -> PyResult<Vec<tl::enums::MessageEntity>> {
    entities
        .unwrap_or_default()
        .into_iter()
        .map(Entity::into_tl)
        .collect()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn extras_default_to_a_pyrogram_poll() {
        let extras: PollExtrasArg = serde_json::from_value(serde_json::json!({
            "option_entities": [null, [{"type": "bold", "offset": 0, "length": 1}]],
            "allows_revoting": false,
            "members_only": true,
        }))
        .unwrap();
        assert!(extras.members_only && !extras.shuffle_options);
        assert_eq!(extras.allows_revoting, Some(false));
        let mut options = extras.option_entities.unwrap().into_iter();
        assert!(options.next().unwrap().is_none());
        assert_eq!(entity_list(options.next().unwrap()).unwrap().len(), 1);
        assert!(entity_list(None).unwrap().is_empty());
        assert!(extras.media.is_none() && extras.option_media.is_none());
    }

    #[test]
    fn poll_media_kinds() {
        let extras: PollExtrasArg = serde_json::from_value(serde_json::json!({
            "media": {"kind": "file", "index": 0},
            "explanation_media": {"kind": "location", "latitude": 1.0, "longitude": 2.0},
            "option_media": [
                null,
                {"kind": "link", "url": "https://example.com"},
                {"kind": "venue", "latitude": 1.0, "longitude": 2.0, "title": "T",
                 "address": "A", "provider": "gplaces", "venue_id": "g1", "venue_type": ""},
            ],
        }))
        .unwrap();
        assert!(matches!(
            extras.media,
            Some(PollMediaArg::File { index: 0 })
        ));
        assert!(matches!(
            extras.explanation_media,
            Some(PollMediaArg::Location {
                horizontal_accuracy: None,
                ..
            })
        ));
        let options = extras.option_media.unwrap();
        assert!(options[0].is_none());
        assert!(
            matches!(&options[1], Some(PollMediaArg::Link { url }) if url == "https://example.com")
        );
        assert!(
            matches!(&options[2], Some(PollMediaArg::Venue { provider, .. }) if provider == "gplaces")
        );
    }
}
