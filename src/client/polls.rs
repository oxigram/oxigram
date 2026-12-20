//! Polls past Pyrogram 2.0.106: what `send_poll` takes beyond Pyrogram's
//! arguments.

use grammers_tl_types as tl;
use pyo3::PyResult;
use serde::Deserialize;

use crate::client::bridge::flag;
use crate::client::messaging::Entity;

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
    }
}
