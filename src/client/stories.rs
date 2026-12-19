//! Helpers the story methods share: the story media a descriptor names,
//! and the privacy rules a `privacy` JSON asks for.

use grammers_client::Client;
use grammers_tl_types as tl;
use pyo3::prelude::*;
use serde_json::Value;

use crate::client::bridge::{config_err, err_payload, CoreResult};
use crate::client::context::Ctx;
use crate::client::media::{file_id_media, uploaded_media, MediaFields, MediaInput, MediaKind};
use crate::client::messaging::entities_from_json;
use crate::file_id::{unpack_file_id_of_type, FILE_TYPE_AUDIO};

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
    /// Parse `(media, thumb, meta_json)`; stories take photos and videos.
    pub(crate) fn parse(
        media: Py<PyAny>,
        thumb: Option<Py<PyAny>>,
        meta_json: &str,
    ) -> PyResult<Self> {
        let meta: Value = serde_json::from_str(meta_json)
            .map_err(|e| config_err(format!("invalid media descriptor: {e}")))?;
        let kind = MediaKind::from_input_media(&meta)
            .filter(|kind| matches!(kind, MediaKind::Photo | MediaKind::Video { .. }))
            .ok_or_else(|| config_err("a story is a photo or a video"))?;
        Ok(Self {
            input: MediaInput::classify(&media, kind.kind_string())?,
            thumb: MediaInput::classify_opt(thumb, "thumb")?,
            kind,
            fields: MediaFields::from_descriptor(&meta, kind),
            caption: meta["caption"].as_str().unwrap_or_default().to_string(),
            entities: entities_from_json(meta["entities_json"].as_str())?,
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

/// Who may see a story, as the `privacy` JSON describes it: `kind` (public,
/// contacts, close_friends or selected_users) and the users allowed or
/// left out.
pub(crate) struct Privacy {
    kind: String,
    allowed_users: Vec<i64>,
    disallowed_users: Vec<i64>,
}

impl Privacy {
    pub(crate) fn parse(text: &str) -> PyResult<Self> {
        let value: Value =
            serde_json::from_str(text).map_err(|e| config_err(format!("invalid privacy: {e}")))?;
        let ids = |key: &str| -> Vec<i64> {
            value[key]
                .as_array()
                .map(|list| list.iter().filter_map(Value::as_i64).collect())
                .unwrap_or_default()
        };
        let kind = value["kind"].as_str().unwrap_or("public").to_string();
        if !matches!(
            kind.as_str(),
            "public" | "contacts" | "close_friends" | "selected_users"
        ) {
            return Err(config_err(format!("unknown story privacy {kind:?}")));
        }
        Ok(Self {
            kind,
            allowed_users: ids("allowed_users"),
            disallowed_users: ids("disallowed_users"),
        })
    }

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
        let mut rules = match self.kind.as_str() {
            "contacts" => vec![R::InputPrivacyValueAllowContacts],
            "close_friends" => vec![R::InputPrivacyValueAllowCloseFriends],
            "selected_users" => vec![R::InputPrivacyValueAllowUsers(
                tl::types::InputPrivacyValueAllowUsers {
                    users: users(&self.allowed_users).await?,
                },
            )],
            _ => vec![R::InputPrivacyValueAllowAll],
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

/// A story's clickable areas, as the `areas` JSON lists them (schema
/// `story_area` objects, as `area_json` writes them, plus `query_id` and
/// `result_id` for a venue picked from an inline bot's results).
pub(crate) struct Areas(Vec<Value>);

impl Areas {
    pub(crate) fn parse(text: Option<&str>) -> PyResult<Option<Self>> {
        let Some(text) = text else {
            return Ok(None);
        };
        match serde_json::from_str(text) {
            Ok(Value::Array(list)) => Ok(Some(Self(list))),
            Ok(_) => Err(config_err("areas is a list")),
            Err(e) => Err(config_err(format!("invalid areas: {e}"))),
        }
    }

    /// The wire areas, resolving the channels of channel-post areas.
    pub(crate) async fn input(&self, ctx: &Ctx) -> CoreResult<Vec<tl::enums::MediaArea>> {
        use tl::enums::MediaArea as A;
        let mut areas = Vec::with_capacity(self.0.len());
        for area in &self.0 {
            let float = |key: &str| area[key].as_f64().unwrap_or_default();
            let text = |key: &str| area[key].as_str().unwrap_or_default().to_string();
            let position = &area["position"];
            let coordinates =
                tl::enums::MediaAreaCoordinates::Coordinates(tl::types::MediaAreaCoordinates {
                    x: position["x"].as_f64().unwrap_or_default(),
                    y: position["y"].as_f64().unwrap_or_default(),
                    w: position["width"].as_f64().unwrap_or_default(),
                    h: position["height"].as_f64().unwrap_or_default(),
                    rotation: position["rotation"].as_f64().unwrap_or_default(),
                    radius: position["corner_radius"].as_f64(),
                });
            let geo = || {
                tl::enums::GeoPoint::Point(tl::types::GeoPoint {
                    long: float("longitude"),
                    lat: float("latitude"),
                    access_hash: 0,
                    accuracy_radius: None,
                })
            };
            areas.push(match area["type"].as_str().unwrap_or_default() {
                "location" => A::GeoPoint(tl::types::MediaAreaGeoPoint {
                    coordinates,
                    geo: geo(),
                    address: area["address"].as_object().map(|address| {
                        let field = |key: &str| {
                            address.get(key).and_then(Value::as_str).map(str::to_string)
                        };
                        tl::enums::GeoPointAddress::Address(tl::types::GeoPointAddress {
                            country_iso2: field("country_code").unwrap_or_default(),
                            state: field("state"),
                            city: field("city"),
                            street: field("street"),
                        })
                    }),
                }),
                "venue" => match (area["query_id"].as_i64(), area["result_id"].as_str()) {
                    (Some(query_id), Some(result_id)) => {
                        A::InputMediaAreaVenue(tl::types::InputMediaAreaVenue {
                            coordinates,
                            query_id,
                            result_id: result_id.to_string(),
                        })
                    }
                    _ => A::Venue(tl::types::MediaAreaVenue {
                        coordinates,
                        geo: geo(),
                        title: text("title"),
                        address: text("address"),
                        provider: text("provider"),
                        venue_id: text("venue_id"),
                        venue_type: text("venue_type"),
                    }),
                },
                "suggested_reaction" => {
                    A::SuggestedReaction(tl::types::MediaAreaSuggestedReaction {
                        dark: area["is_dark"].as_bool().unwrap_or_default(),
                        flipped: area["is_flipped"].as_bool().unwrap_or_default(),
                        coordinates,
                        reaction: reaction_from_value(&area["reaction"])
                            .map_err(|e| err_payload("value", e))?,
                    })
                }
                "channel_post" => {
                    let chat_id = area["chat_id"].as_i64().unwrap_or_default();
                    A::InputMediaAreaChannelPost(tl::types::InputMediaAreaChannelPost {
                        coordinates,
                        channel: ctx.channel_ref(chat_id).await?.into(),
                        msg_id: area["message_id"].as_i64().unwrap_or_default() as i32,
                    })
                }
                "link" => A::Url(tl::types::MediaAreaUrl {
                    coordinates,
                    url: text("url"),
                }),
                "weather" => A::Weather(tl::types::MediaAreaWeather {
                    coordinates,
                    emoji: text("emoji"),
                    temperature_c: float("temperature"),
                    color: area["color"].as_i64().unwrap_or_default() as i32,
                }),
                "unique_gift" => A::StarGift(tl::types::MediaAreaStarGift {
                    coordinates,
                    slug: text("slug"),
                }),
                other => {
                    return Err(err_payload(
                        "value",
                        format!("unknown story area type {other:?}"),
                    ))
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

/// A reaction object (`{"emoji"}` / `{"custom_emoji_id"}`) as the wire's.
fn reaction_from_value(value: &Value) -> Result<tl::enums::Reaction, String> {
    if let Some(emoji) = value["emoji"].as_str() {
        return Ok(tl::enums::Reaction::Emoji(tl::types::ReactionEmoji {
            emoticon: emoji.to_string(),
        }));
    }
    if let Some(document_id) = value["custom_emoji_id"].as_i64() {
        return Ok(tl::enums::Reaction::CustomEmoji(
            tl::types::ReactionCustomEmoji { document_id },
        ));
    }
    Err("a reaction is an emoji or a custom emoji id".into())
}

/// A reaction as the `reaction` JSON names it: `{"emoji"}`,
/// `{"custom_emoji_id"}`, or `None` for none (which removes one).
pub(crate) fn reaction_from_json(text: Option<&str>) -> PyResult<tl::enums::Reaction> {
    let Some(text) = text else {
        return Ok(tl::enums::Reaction::Empty);
    };
    let value: Value =
        serde_json::from_str(text).map_err(|e| config_err(format!("invalid reaction: {e}")))?;
    reaction_from_value(&value).map_err(config_err)
}

/// A reaction list as the `reactions` JSON names it (each as in
/// [`reaction_from_json`]); none is an empty list.
pub(crate) fn reactions_from_json(text: Option<&str>) -> PyResult<Vec<tl::enums::Reaction>> {
    let Some(text) = text else {
        return Ok(Vec::new());
    };
    let values: Vec<Value> =
        serde_json::from_str(text).map_err(|e| config_err(format!("invalid reactions: {e}")))?;
    values
        .iter()
        .map(|value| reaction_from_value(value).map_err(config_err))
        .collect()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn reaction_lists_parse() {
        assert!(reactions_from_json(None).unwrap().is_empty());
        let reactions =
            reactions_from_json(Some(r#"[{"emoji": "👍"}, {"custom_emoji_id": 5}]"#)).unwrap();
        assert!(matches!(&reactions[0], tl::enums::Reaction::Emoji(r) if r.emoticon == "👍"));
        assert!(matches!(&reactions[1], tl::enums::Reaction::CustomEmoji(r) if r.document_id == 5));
        assert!(reactions_from_json(Some("[{}]")).is_err());
    }

    #[test]
    fn privacy_parses_kinds_and_users() {
        let privacy = Privacy::parse(
            r#"{"kind": "selected_users", "allowed_users": [1, 2], "disallowed_users": []}"#,
        )
        .unwrap();
        assert_eq!(privacy.kind, "selected_users");
        assert_eq!(privacy.allowed_users, vec![1, 2]);
        assert!(privacy.disallowed_users.is_empty());
        assert_eq!(Privacy::parse("{}").unwrap().kind, "public");
        assert!(Privacy::parse(r#"{"kind": "everyone"}"#).is_err());
    }

    #[test]
    fn areas_and_music_parse() {
        assert!(Areas::parse(None).unwrap().is_none());
        assert_eq!(Areas::parse(Some("[]")).unwrap().unwrap().0.len(), 0);
        assert!(Areas::parse(Some("{}")).is_err());
        assert!(music_from_file_id("not a file id").is_err());
        assert!(reaction_from_json(Some(r#"{"emoji": "👍"}"#)).is_ok());
        assert!(matches!(
            reaction_from_json(None).unwrap(),
            tl::enums::Reaction::Empty
        ));
    }
}
