//! Checklists past Pyrogram 2.0.106: the checklist a checklist message
//! carries (`inputMediaTodo`) and the tasks added to one, with the Bot
//! API's field names (`InputChecklist`, `InputChecklistTask`).

use grammers_tl_types as tl;
use pyo3::PyResult;
use serde::Deserialize;

use crate::client::bridge::flag;
use crate::client::messaging::Entity;

/// One task as the Python layer passes it (`InputChecklistTask`).
#[derive(Deserialize)]
pub(crate) struct ChecklistTaskArg {
    id: i32,
    text: String,
    #[serde(default)]
    text_entities: Option<Vec<Entity>>,
}

impl ChecklistTaskArg {
    pub(crate) fn into_tl(self) -> PyResult<tl::enums::TodoItem> {
        Ok(tl::enums::TodoItem::Item(tl::types::TodoItem {
            id: self.id,
            title: text_with_entities(self.text, self.text_entities)?,
        }))
    }
}

/// A checklist as the Python layer passes it (`InputChecklist`).
#[derive(Deserialize)]
pub(crate) struct ChecklistArg {
    title: String,
    #[serde(default)]
    title_entities: Option<Vec<Entity>>,
    #[serde(default)]
    tasks: Vec<ChecklistTaskArg>,
    #[serde(default, deserialize_with = "flag")]
    others_can_add_tasks: bool,
    #[serde(default, deserialize_with = "flag")]
    others_can_mark_tasks_as_done: bool,
}

impl ChecklistArg {
    /// The checklist as the media of a message.
    pub(crate) fn into_media(self) -> PyResult<tl::enums::InputMedia> {
        let list = self
            .tasks
            .into_iter()
            .map(ChecklistTaskArg::into_tl)
            .collect::<PyResult<_>>()?;
        Ok(tl::enums::InputMedia::Todo(tl::types::InputMediaTodo {
            todo: tl::enums::TodoList::List(tl::types::TodoList {
                others_can_append: self.others_can_add_tasks,
                others_can_complete: self.others_can_mark_tasks_as_done,
                title: text_with_entities(self.title, self.title_entities)?,
                list,
            }),
        }))
    }
}

fn text_with_entities(
    text: String,
    entities: Option<Vec<Entity>>,
) -> PyResult<tl::enums::TextWithEntities> {
    let entities = entities
        .unwrap_or_default()
        .into_iter()
        .map(Entity::into_tl)
        .collect::<PyResult<_>>()?;
    Ok(tl::enums::TextWithEntities::Entities(
        tl::types::TextWithEntities { text, entities },
    ))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn checklist_becomes_input_media_todo() {
        let arg: ChecklistArg = serde_json::from_value(serde_json::json!({
            "title": "Trip",
            "title_entities": [{"type": "bold", "offset": 0, "length": 4}],
            "tasks": [{"id": 1, "text": "Pack"}, {"id": 2, "text": "Go", "text_entities": null}],
            "others_can_add_tasks": true,
        }))
        .unwrap();
        let tl::enums::InputMedia::Todo(media) = arg.into_media().unwrap() else {
            panic!("not a todo");
        };
        let tl::enums::TodoList::List(list) = media.todo;
        assert!(list.others_can_append && !list.others_can_complete);
        let tl::enums::TextWithEntities::Entities(title) = list.title;
        assert_eq!((title.text.as_str(), title.entities.len()), ("Trip", 1));
        let ids: Vec<i32> = list
            .list
            .iter()
            .map(|tl::enums::TodoItem::Item(item)| item.id)
            .collect();
        assert_eq!(ids, [1, 2]);
    }
}
