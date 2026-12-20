//! Checklists (past Pyrogram 2.0.106): checklist media, and the
//! tasks-done and tasks-added service messages.

use grammers_tl_types as tl;
use serde_json::{Value, json};

use super::*;

pub(crate) const MEDIA_KIND_CHECKLIST: &str = "checklist";

/// A `TextWithEntities` as its text and schema entity list (`null` when it
/// has no entities).
pub(crate) fn text_with_entities(text: &tl::enums::TextWithEntities) -> (String, Value) {
    let tl::enums::TextWithEntities::Entities(text) = text;
    let entities = if text.entities.is_empty() {
        Value::Null
    } else {
        entities_value(Some(&text.entities))
    };
    (text.text.clone(), entities)
}

/// A peer that did something, as `(user, chat)`: a user as schema `user`
/// (an id-only stub when the reply didn't carry it), any other peer as
/// schema `chat`.
pub(crate) fn peer_user_or_chat(
    peer: &tl::enums::Peer,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> (Value, Value) {
    match peer {
        tl::enums::Peer::User(p) => (user_or_stub(users, p.user_id), Value::Null),
        peer => (Value::Null, raw_peer_chat_json(peer, users, chats)),
    }
}

/// A `todoItem` as schema `checklist_task`, with its completion, if any.
fn task_json(
    item: &tl::enums::TodoItem,
    completion: Option<&tl::types::TodoCompletion>,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Value {
    let tl::enums::TodoItem::Item(item) = item;
    let (text, text_entities) = text_with_entities(&item.title);
    let (user, chat) = completion.map_or((Value::Null, Value::Null), |c| {
        peer_user_or_chat(&c.completed_by, users, chats)
    });
    json!({
        "id": item.id,
        "text": text,
        "text_entities": text_entities,
        "completed_by_user": user,
        "completed_by_chat": chat,
        "completion_date": completion.map(|c| c.date),
    })
}

/// A `messageMediaToDo` as schema `checklist`.
pub(crate) fn checklist_json(
    media: &tl::types::MessageMediaToDo,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Value {
    let tl::enums::TodoList::List(list) = &media.todo;
    let (title, title_entities) = text_with_entities(&list.title);
    let completion = |id: i32| {
        media.completions.iter().flatten().find_map(|c| {
            let tl::enums::TodoCompletion::Completion(c) = c;
            (c.id == id).then_some(c)
        })
    };
    let tasks: Vec<Value> = list
        .list
        .iter()
        .map(|item| {
            let tl::enums::TodoItem::Item(raw) = item;
            task_json(item, completion(raw.id), users, chats)
        })
        .collect();
    versioned(json!({
        "title": title,
        "title_entities": title_entities,
        "tasks": tasks,
        "others_can_add_tasks": list.others_can_append,
        "others_can_mark_tasks_as_done": list.others_can_complete,
    }))
}

/// The `(service kind, value)` of a checklist action.
pub(crate) fn action_fields(
    action: &tl::enums::MessageAction,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Option<(&'static str, Value)> {
    use tl::enums::MessageAction as A;
    Some(match action {
        A::TodoCompletions(a) => (
            "checklist_tasks_done",
            json!({
                "marked_as_done_task_ids": a.completed,
                "marked_as_not_done_task_ids": a.incompleted,
            }),
        ),
        A::TodoAppendTasks(a) => (
            "checklist_tasks_added",
            json!({
                "tasks": a
                    .list
                    .iter()
                    .map(|item| task_json(item, None, users, chats))
                    .collect::<Vec<_>>(),
            }),
        ),
        _ => return None,
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    fn text(text: &str, bold: bool) -> tl::enums::TextWithEntities {
        let entities = if bold {
            vec![tl::enums::MessageEntity::Bold(
                tl::types::MessageEntityBold {
                    offset: 0,
                    length: 2,
                },
            )]
        } else {
            vec![]
        };
        tl::enums::TextWithEntities::Entities(tl::types::TextWithEntities {
            text: text.into(),
            entities,
        })
    }

    fn item(id: i32, title: &str) -> tl::enums::TodoItem {
        tl::enums::TodoItem::Item(tl::types::TodoItem {
            id,
            title: text(title, false),
        })
    }

    #[test]
    fn checklist() {
        let media = tl::types::MessageMediaToDo {
            todo: tl::enums::TodoList::List(tl::types::TodoList {
                others_can_append: true,
                others_can_complete: false,
                title: text("Groceries", true),
                list: vec![item(1, "milk"), item(2, "eggs"), item(3, "bread")],
            }),
            completions: Some(vec![
                tl::enums::TodoCompletion::Completion(tl::types::TodoCompletion {
                    id: 2,
                    completed_by: tl::enums::Peer::User(tl::types::PeerUser { user_id: 7 }),
                    date: 100,
                }),
                tl::enums::TodoCompletion::Completion(tl::types::TodoCompletion {
                    id: 3,
                    completed_by: tl::enums::Peer::Channel(tl::types::PeerChannel {
                        channel_id: 9,
                    }),
                    date: 200,
                }),
            ]),
        };
        let value = checklist_json(&media, &[], &[]);
        assert_eq!(value["title"], "Groceries");
        assert_eq!(value["title_entities"][0]["type"], "bold");
        assert_eq!(value["others_can_add_tasks"], true);
        assert_eq!(value["others_can_mark_tasks_as_done"], false);
        let tasks = value["tasks"].as_array().unwrap();
        assert_eq!(tasks.len(), 3);
        assert_eq!(tasks[0]["completion_date"], Value::Null);
        assert_eq!(tasks[0]["text_entities"], Value::Null);
        assert_eq!(tasks[1]["completed_by_user"]["id"], 7);
        assert_eq!(tasks[1]["completion_date"], 100);
        assert_eq!(tasks[2]["completed_by_chat"]["id"], -1_000_000_000_009_i64);
        assert_eq!(tasks[2]["completed_by_user"], Value::Null);
    }

    #[test]
    fn checklist_services() {
        let (kind, value) = action_fields(
            &tl::enums::MessageAction::TodoCompletions(tl::types::MessageActionTodoCompletions {
                completed: vec![1, 2],
                incompleted: vec![3],
            }),
            &[],
            &[],
        )
        .unwrap();
        assert_eq!(kind, "checklist_tasks_done");
        assert_eq!(value["marked_as_done_task_ids"], json!([1, 2]));
        assert_eq!(value["marked_as_not_done_task_ids"], json!([3]));
        let (kind, value) = action_fields(
            &tl::enums::MessageAction::TodoAppendTasks(tl::types::MessageActionTodoAppendTasks {
                list: vec![item(4, "jam")],
            }),
            &[],
            &[],
        )
        .unwrap();
        assert_eq!(kind, "checklist_tasks_added");
        assert_eq!(value["tasks"][0]["id"], 4);
        assert_eq!(value["tasks"][0]["text"], "jam");
    }
}
