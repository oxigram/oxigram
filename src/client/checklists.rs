//! Checklists past Pyrogram 2.0.106: the checklist a checklist message
//! carries (`inputMediaTodo`) and the tasks added to one, with the Bot
//! API's field names (`InputChecklist`, `InputChecklistTask`).

use grammers_tl_types as tl;
use pyo3::PyResult;
use serde::Deserialize;

use crate::client::bridge::flag;
use crate::client::messaging::{Entity, resolve_text_mentions};
use crate::session::PyrogramSession;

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

/// Bind access hashes to the mentions in checklist tasks.
pub(crate) async fn resolve_task_mentions(
    session: &PyrogramSession,
    tasks: &mut [tl::enums::TodoItem],
) {
    for tl::enums::TodoItem::Item(task) in tasks {
        resolve_text_mentions(session, &mut task.title).await;
    }
}

/// Bind access hashes to the mentions in a checklist's title and tasks;
/// other media is left as is.
pub(crate) async fn resolve_checklist_mentions(
    session: &PyrogramSession,
    media: &mut tl::enums::InputMedia,
) {
    if let tl::enums::InputMedia::Todo(todo) = media {
        let tl::enums::TodoList::List(list) = &mut todo.todo;
        resolve_text_mentions(session, &mut list.title).await;
        resolve_task_mentions(session, &mut list.list).await;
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

    #[test]
    fn checklist_mentions_carry_an_access_hash() {
        let arg: ChecklistArg = serde_json::from_value(serde_json::json!({
            "title": "Ask Bob",
            "title_entities": [{"type": "text_mention", "offset": 4, "length": 3, "user_id": 42}],
            "tasks": [{"id": 1, "text": "Bob", "text_entities": [
                {"type": "text_mention", "offset": 0, "length": 3, "user_id": 42}
            ]}],
        }))
        .unwrap();
        let mut media = arg.into_media().unwrap();
        let session = PyrogramSession::open(None, 12345, false, None).unwrap();
        crate::runtime::runtime().block_on(resolve_checklist_mentions(&session, &mut media));
        let tl::enums::InputMedia::Todo(media) = media else {
            panic!("not a todo");
        };
        let tl::enums::TodoList::List(list) = media.todo;
        let tl::enums::TextWithEntities::Entities(title) = list.title;
        let tl::enums::TodoItem::Item(task) = &list.list[0];
        let tl::enums::TextWithEntities::Entities(task) = &task.title;
        for entities in [&title.entities, &task.entities] {
            assert!(matches!(
                entities[..],
                [tl::enums::MessageEntity::InputMessageEntityMentionName(_)]
            ));
        }
    }
}
