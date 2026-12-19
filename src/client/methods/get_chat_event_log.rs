use super::*;

#[pymethods]
impl PyClient {
    /// One page of a supergroup's or channel's admin log as a JSON array of
    /// `chat_event`, newest first, below event `offset_id` (0: from the
    /// newest). `filter_json` is a `ChatEventFilter`'s event kinds, and
    /// `user_ids` the admins whose actions to list.
    #[pyo3(signature = (chat_id, query = String::new(), offset_id = 0, limit = 100, filter_json = None, user_ids = None))]
    #[allow(clippy::too_many_arguments)]
    async fn get_chat_event_log(
        &self,
        chat_id: i64,
        query: String,
        offset_id: i64,
        limit: i32,
        filter_json: Option<String>,
        user_ids: Option<Vec<i64>>,
    ) -> PyResult<String> {
        let events_filter = match filter_json {
            Some(text) => {
                let kinds: Value = serde_json::from_str(&text)
                    .map_err(|e| config_err(format!("invalid event filter: {e}")))?;
                let on = |key: &str| kinds[key].as_bool().unwrap_or(false);
                Some(tl::enums::ChannelAdminLogEventsFilter::Filter(
                    tl::types::ChannelAdminLogEventsFilter {
                        join: on("join"),
                        leave: on("leave"),
                        invite: on("invite"),
                        ban: on("ban"),
                        unban: on("unban"),
                        kick: on("kick"),
                        unkick: on("unkick"),
                        promote: on("promote"),
                        demote: on("demote"),
                        info: on("info"),
                        settings: on("settings"),
                        pinned: on("pinned"),
                        edit: on("edit"),
                        delete: on("delete"),
                        group_call: on("group_call"),
                        invites: on("invites"),
                        send: false,
                        forums: false,
                        sub_extend: false,
                        edit_rank: false,
                    },
                ))
            }
            None => None,
        };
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
            Ok(Value::from(events).to_string())
        })
        .await
    }
}
