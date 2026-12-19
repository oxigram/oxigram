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

/// A reaction as the `reaction` JSON names it: `{"emoji"}`,
/// `{"custom_emoji_id"}`, or `None` for none (which removes one).
pub(crate) fn reaction_from_json(text: Option<&str>) -> PyResult<tl::enums::Reaction> {
    let Some(text) = text else {
        return Ok(tl::enums::Reaction::Empty);
    };
    let value: Value =
        serde_json::from_str(text).map_err(|e| config_err(format!("invalid reaction: {e}")))?;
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
    Err(config_err("a reaction is an emoji or a custom emoji id"))
}

#[cfg(test)]
mod tests {
    use super::*;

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
}
