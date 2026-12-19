use serde::Deserialize;

use super::*;

#[pymethods]
impl PyClient {
    /// One page of a supergroup's or channel's admin log as a list of
    /// `chat_event`, newest first, below event `offset_id` (0: from the
    /// newest). `filter` is a `ChatEventFilter`'s event kinds, and
    /// `user_ids` the admins whose actions to list.
    #[pyo3(signature = (chat_id, query = String::new(), offset_id = 0, limit = 100, filter: "dict[str, bool] | None" = None, user_ids = None))]
    #[allow(clippy::too_many_arguments)]
    async fn get_chat_event_log(
        &self,
        chat_id: i64,
        query: String,
        offset_id: i64,
        limit: i32,
        filter: Option<Arg<EventFilterArg>>,
        user_ids: Option<Vec<i64>>,
    ) -> PyResult<Schema> {
        let events_filter = filter.map(|Arg(filter)| filter.into_tl());
        self.run(move |ctx| async move {
            let channel = ctx.channel_ref(chat_id).await?;
            let admins = match user_ids {
                Some(user_ids) => {
                    let mut admins = Vec::with_capacity(user_ids.len());
                    for user_id in user_ids {
                        admins.push(ctx.peer_ref(user_id).await?.into());
                    }
                    Some(admins)
                }
                None => None,
            };
            let tl::enums::channels::AdminLogResults::Results(results) = ctx
                .invoke(&tl::functions::channels::GetAdminLog {
                    channel: channel.into(),
                    q: query,
                    events_filter,
                    admins,
                    max_id: offset_id,
                    min_id: 0,
                    limit,
                })
                .await?;
            let events: Vec<Value> = results
                .events
                .iter()
                .map(|event| chat_event_json(event, &results.users, &results.chats))
                .collect();
            ctx.ingest_wire(results.users, results.chats).await;
            Ok(Value::from(events).into())
        })
        .await
    }
}

/// The admin-log event kinds a `ChatEventFilter` selects; a kind missing or
/// null is left out.
#[derive(Deserialize, Default)]
#[serde(default)]
struct EventFilterArg {
    join: Option<bool>,
    leave: Option<bool>,
    invite: Option<bool>,
    ban: Option<bool>,
    unban: Option<bool>,
    kick: Option<bool>,
    unkick: Option<bool>,
    promote: Option<bool>,
    demote: Option<bool>,
    info: Option<bool>,
    settings: Option<bool>,
    pinned: Option<bool>,
    edit: Option<bool>,
    delete: Option<bool>,
    group_call: Option<bool>,
    invites: Option<bool>,
}

impl EventFilterArg {
    fn into_tl(self) -> tl::enums::ChannelAdminLogEventsFilter {
        let on = |kind: Option<bool>| kind.unwrap_or(false);
        tl::enums::ChannelAdminLogEventsFilter::Filter(tl::types::ChannelAdminLogEventsFilter {
            join: on(self.join),
            leave: on(self.leave),
            invite: on(self.invite),
            ban: on(self.ban),
            unban: on(self.unban),
            kick: on(self.kick),
            unkick: on(self.unkick),
            promote: on(self.promote),
            demote: on(self.demote),
            info: on(self.info),
            settings: on(self.settings),
            pinned: on(self.pinned),
            edit: on(self.edit),
            delete: on(self.delete),
            group_call: on(self.group_call),
            invites: on(self.invites),
            send: false,
            forums: false,
            sub_extend: false,
            edit_rank: false,
        })
    }
}
