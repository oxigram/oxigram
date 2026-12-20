//! Helpers the story methods share: the story media a descriptor names,
//! and the privacy rules a story's `privacy` asks for.

use grammers_client::Client;
use grammers_tl_types as tl;
use pyo3::prelude::*;
use serde::Deserialize;
use serde_json::Value;

use crate::client::bridge::{Arg, CoreResult, config_err, err_payload, flag, or_default};
use crate::client::context::Ctx;
use crate::client::media::{
    InputMediaArg, MediaFields, MediaInput, MediaKind, file_id_media, uploaded_media,
};
use crate::client::messaging::tl_entities;
use crate::file_id::{FILE_TYPE_AUDIO, unpack_file_id_of_type};

/// A story's media, parsed from an `InputMediaPhoto`/`InputMediaVideo`
/// descriptor while holding the GIL; its caption rides along.
pub(crate) struct StoryMedia {
    input: MediaInput,
    thumb: Option<MediaInput>,
    kind: MediaKind,
    fields: MediaFields,
    pub caption: String,
    pub entities: Vec<tl::enums::MessageEntity>,
}

impl StoryMedia {
    /// Parse `(media, thumb, meta)`; stories take photos and videos.
    pub(crate) fn parse(
        media: Py<PyAny>,
        thumb: Option<Py<PyAny>>,
        meta: InputMediaArg,
    ) -> PyResult<Self> {
        let kind = MediaKind::from_input_media(&meta)
            .filter(|kind| matches!(kind, MediaKind::Photo | MediaKind::Video { .. }))
            .ok_or_else(|| config_err("a story is a photo or a video"))?;
        Ok(Self {
            input: MediaInput::classify(&media, kind.kind_string())?,
            thumb: MediaInput::classify_opt(thumb, "thumb")?,
            kind,
            fields: MediaFields::from_descriptor(&meta, kind),
            caption: meta.caption.unwrap_or_default(),
            entities: tl_entities(meta.entities.map(Arg))?,
        })
    }

    /// The media to post: uploaded, or reused by file id. Stories cannot
    /// be posted from a URL.
    pub(crate) async fn input_media(self, client: &Client) -> CoreResult<tl::enums::InputMedia> {
        match self.input {
            MediaInput::FileId(file_id) => file_id_media(&file_id, self.kind, false, None),
            MediaInput::Local(payload) => {
                uploaded_media(client, self.kind, payload, self.thumb, self.fields).await
            }
            MediaInput::Url(_) => Err(err_payload(
                "value",
                "stories are posted from a file, bytes or a file_id, not a URL",
            )),
        }
    }
}

/// Who may see a story: `kind` and the users allowed or left out.
#[derive(Deserialize)]
pub(crate) struct Privacy {
    #[serde(default, deserialize_with = "or_default")]
    kind: PrivacyKind,
    #[serde(default, deserialize_with = "or_default")]
    allowed_users: Vec<i64>,
    #[serde(default, deserialize_with = "or_default")]
    disallowed_users: Vec<i64>,
}

#[derive(Deserialize, Default, PartialEq, Debug)]
#[serde(rename_all = "snake_case")]
enum PrivacyKind {
    #[default]
    Public,
    Contacts,
    CloseFriends,
    SelectedUsers,
}

impl Privacy {
    /// The wire rules, resolving the users.
    pub(crate) async fn rules(&self, ctx: &Ctx) -> CoreResult<Vec<tl::enums::InputPrivacyRule>> {
        use tl::enums::InputPrivacyRule as R;
        let users = |ids: &[i64]| {
            let ids = ids.to_vec();
            async move {
                let mut users = Vec::with_capacity(ids.len());
                for id in ids {
                    users.push(ctx.peer_ref(id).await?.into());
                }
                Ok::<Vec<tl::enums::InputUser>, Value>(users)
            }
        };
        let mut rules = match self.kind {
            PrivacyKind::Contacts => vec![R::InputPrivacyValueAllowContacts],
            PrivacyKind::CloseFriends => vec![R::InputPrivacyValueAllowCloseFriends],
            PrivacyKind::SelectedUsers => vec![R::InputPrivacyValueAllowUsers(
                tl::types::InputPrivacyValueAllowUsers {
                    users: users(&self.allowed_users).await?,
                },
            )],
            PrivacyKind::Public => vec![R::InputPrivacyValueAllowAll],
        };
        if !self.disallowed_users.is_empty() {
            rules.push(R::InputPrivacyValueDisallowUsers(
                tl::types::InputPrivacyValueDisallowUsers {
                    users: users(&self.disallowed_users).await?,
                },
            ));
        }
        Ok(rules)
    }
}

/// One of a story's clickable areas (schema `story_area`, as `area_json`
/// writes them, plus `query_id` and `result_id` for a venue picked from an
/// inline bot's results).
#[derive(Deserialize)]
pub(crate) struct AreaArg {
    #[serde(default, deserialize_with = "or_default")]
    position: PositionArg,
    #[serde(flatten)]
    kind: AreaKind,
}

#[derive(Deserialize, Default)]
struct PositionArg {
    #[serde(default, deserialize_with = "or_default")]
    x: f64,
    #[serde(default, deserialize_with = "or_default")]
    y: f64,
    #[serde(default, deserialize_with = "or_default")]
    width: f64,
    #[serde(default, deserialize_with = "or_default")]
    height: f64,
    #[serde(default, deserialize_with = "or_default")]
    rotation: f64,
    #[serde(default)]
    corner_radius: Option<f64>,
}

#[derive(Deserialize)]
struct AddressArg {
    #[serde(default, deserialize_with = "or_default")]
    country_code: String,
    #[serde(default)]
    state: Option<String>,
    #[serde(default)]
    city: Option<String>,
    #[serde(default)]
    street: Option<String>,
}

#[derive(Deserialize)]
#[serde(tag = "type", rename_all = "snake_case")]
enum AreaKind {
    Location {
        #[serde(default, deserialize_with = "or_default")]
        latitude: f64,
        #[serde(default, deserialize_with = "or_default")]
        longitude: f64,
        #[serde(default)]
        address: Option<AddressArg>,
    },
    Venue {
        #[serde(default, deserialize_with = "or_default")]
        latitude: f64,
        #[serde(default, deserialize_with = "or_default")]
        longitude: f64,
        #[serde(default)]
        query_id: Option<i64>,
        #[serde(default)]
        result_id: Option<String>,
        #[serde(default, deserialize_with = "or_default")]
        title: String,
        #[serde(default, deserialize_with = "or_default")]
        address: String,
        #[serde(default, deserialize_with = "or_default")]
        provider: String,
        #[serde(default, deserialize_with = "or_default")]
        venue_id: String,
        #[serde(default, deserialize_with = "or_default")]
        venue_type: String,
    },
    SuggestedReaction {
        reaction: ReactionArg,
        #[serde(default, deserialize_with = "flag")]
        is_dark: bool,
        #[serde(default, deserialize_with = "flag")]
        is_flipped: bool,
    },
    ChannelPost {
        #[serde(default, deserialize_with = "or_default")]
        chat_id: i64,
        #[serde(default, deserialize_with = "or_default")]
        message_id: i32,
    },
    Link {
        #[serde(default, deserialize_with = "or_default")]
        url: String,
    },
    Weather {
        #[serde(default, deserialize_with = "or_default")]
        emoji: String,
        #[serde(default, deserialize_with = "or_default")]
        temperature: f64,
        #[serde(default, deserialize_with = "or_default")]
        color: i32,
    },
    UniqueGift {
        #[serde(default, deserialize_with = "or_default")]
        slug: String,
    },
}

/// A story's clickable areas.
pub(crate) struct Areas(Vec<AreaArg>);

impl Areas {
    pub(crate) fn new(areas: Option<Arg<Vec<AreaArg>>>) -> Option<Self> {
        areas.map(|Arg(areas)| Self(areas))
    }

    /// The wire areas, resolving the channels of channel-post areas.
    pub(crate) async fn input(self, ctx: &Ctx) -> CoreResult<Vec<tl::enums::MediaArea>> {
        use tl::enums::MediaArea as A;
        let mut areas = Vec::with_capacity(self.0.len());
        for AreaArg { position, kind } in self.0 {
            let coordinates =
                tl::enums::MediaAreaCoordinates::Coordinates(tl::types::MediaAreaCoordinates {
                    x: position.x,
                    y: position.y,
                    w: position.width,
                    h: position.height,
                    rotation: position.rotation,
                    radius: position.corner_radius,
                });
            let geo = |latitude: f64, longitude: f64| {
                tl::enums::GeoPoint::Point(tl::types::GeoPoint {
                    long: longitude,
                    lat: latitude,
                    access_hash: 0,
                    accuracy_radius: None,
                })
            };
            areas.push(match kind {
                AreaKind::Location {
                    latitude,
                    longitude,
                    address,
                } => A::GeoPoint(tl::types::MediaAreaGeoPoint {
                    coordinates,
                    geo: geo(latitude, longitude),
                    address: address.map(|address| {
                        tl::enums::GeoPointAddress::Address(tl::types::GeoPointAddress {
                            country_iso2: address.country_code,
                            state: address.state,
                            city: address.city,
                            street: address.street,
                        })
                    }),
                }),
                AreaKind::Venue {
                    query_id: Some(query_id),
                    result_id: Some(result_id),
                    ..
                } => A::InputMediaAreaVenue(tl::types::InputMediaAreaVenue {
                    coordinates,
                    query_id,
                    result_id,
                }),
                AreaKind::Venue {
                    latitude,
                    longitude,
                    title,
                    address,
                    provider,
                    venue_id,
                    venue_type,
                    ..
                } => A::Venue(tl::types::MediaAreaVenue {
                    coordinates,
                    geo: geo(latitude, longitude),
                    title,
                    address,
                    provider,
                    venue_id,
                    venue_type,
                }),
                AreaKind::SuggestedReaction {
                    reaction,
                    is_dark,
                    is_flipped,
                } => A::SuggestedReaction(tl::types::MediaAreaSuggestedReaction {
                    dark: is_dark,
                    flipped: is_flipped,
                    coordinates,
                    reaction: reaction.into_tl(),
                }),
                AreaKind::ChannelPost {
                    chat_id,
                    message_id,
                } => A::InputMediaAreaChannelPost(tl::types::InputMediaAreaChannelPost {
                    coordinates,
                    channel: ctx.channel_ref(chat_id).await?.into(),
                    msg_id: message_id,
                }),
                AreaKind::Link { url } => A::Url(tl::types::MediaAreaUrl { coordinates, url }),
                AreaKind::Weather {
                    emoji,
                    temperature,
                    color,
                } => A::Weather(tl::types::MediaAreaWeather {
                    coordinates,
                    emoji,
                    temperature_c: temperature,
                    color,
                }),
                AreaKind::UniqueGift { slug } => {
                    A::StarGift(tl::types::MediaAreaStarGift { coordinates, slug })
                }
            });
        }
        Ok(areas)
    }
}

/// The audio a story plays, from its `file_id`.
pub(crate) fn music_from_file_id(file_id: &str) -> CoreResult<tl::enums::InputDocument> {
    let (id, access_hash, file_reference) = unpack_file_id_of_type(file_id, FILE_TYPE_AUDIO)?;
    Ok(tl::enums::InputDocument::Document(
        tl::types::InputDocument {
            id,
            access_hash,
            file_reference,
        },
    ))
}

/// A reaction: an emoji, or a custom emoji's id.
#[derive(Deserialize)]
#[serde(untagged)]
pub(crate) enum ReactionArg {
    Emoji { emoji: String },
    CustomEmoji { custom_emoji_id: i64 },
}

impl ReactionArg {
    pub(crate) fn into_tl(self) -> tl::enums::Reaction {
        match self {
            Self::Emoji { emoji } => {
                tl::enums::Reaction::Emoji(tl::types::ReactionEmoji { emoticon: emoji })
            }
            Self::CustomEmoji { custom_emoji_id } => {
                tl::enums::Reaction::CustomEmoji(tl::types::ReactionCustomEmoji {
                    document_id: custom_emoji_id,
                })
            }
        }
    }
}

/// A reaction list; none is an empty list.
pub(crate) fn tl_reactions(reactions: Option<Arg<Vec<ReactionArg>>>) -> Vec<tl::enums::Reaction> {
    reactions
        .map(|Arg(reactions)| reactions.into_iter().map(ReactionArg::into_tl).collect())
        .unwrap_or_default()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn reaction_lists_parse() {
        assert!(tl_reactions(None).is_empty());
        let list = serde_json::json!([{"emoji": "👍"}, {"custom_emoji_id": 5}]);
        let reactions = tl_reactions(Some(Arg(serde_json::from_value(list).unwrap())));
        assert!(matches!(&reactions[0], tl::enums::Reaction::Emoji(r) if r.emoticon == "👍"));
        assert!(matches!(&reactions[1], tl::enums::Reaction::CustomEmoji(r) if r.document_id == 5));
        assert!(serde_json::from_value::<Vec<ReactionArg>>(serde_json::json!([{}])).is_err());
    }

    #[test]
    fn privacy_parses_kinds_and_users() {
        let privacy: Privacy = serde_json::from_str(
            r#"{"kind": "selected_users", "allowed_users": [1, 2], "disallowed_users": []}"#,
        )
        .unwrap();
        assert_eq!(privacy.kind, PrivacyKind::SelectedUsers);
        assert_eq!(privacy.allowed_users, vec![1, 2]);
        assert!(privacy.disallowed_users.is_empty());
        let public: Privacy = serde_json::from_str("{}").unwrap();
        assert_eq!(public.kind, PrivacyKind::Public);
        assert!(serde_json::from_str::<Privacy>(r#"{"kind": "everyone"}"#).is_err());
    }

    #[test]
    fn areas_and_music_parse() {
        assert!(Areas::new(None).is_none());
        let area = serde_json::json!([{"type": "weather", "emoji": "☀", "temperature": 21.5,
            "color": null, "position": {"x": 1, "y": 2, "width": 3, "height": 4}}]);
        assert_eq!(
            serde_json::from_value::<Vec<AreaArg>>(area).unwrap().len(),
            1
        );
        let unknown = serde_json::json!([{"type": "sticker", "position": {}}]);
        assert!(serde_json::from_value::<Vec<AreaArg>>(unknown).is_err());
        assert!(music_from_file_id("not a file id").is_err());
        assert!(serde_json::from_value::<ReactionArg>(serde_json::json!({"emoji": "👍"})).is_ok());
    }
}
