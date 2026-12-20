use serde::Deserialize;

use super::*;

/// The bot settings to change, named as the Bot API's `setMySettings`
/// parameters; the ones left out stay as they are.
#[derive(Deserialize, Default)]
#[serde(deny_unknown_fields)]
struct BotSettingsArg {
    supports_inline_queries: Option<bool>,
    inline_query_placeholder: Option<String>,
    needs_inline_query_location: Option<bool>,
    inline_feedback_share_denominator: Option<i32>,
    can_join_groups: Option<bool>,
    can_read_all_group_messages: Option<bool>,
    can_connect_to_business: Option<bool>,
    can_manage_bots: Option<bool>,
    supports_guest_queries: Option<bool>,
    supports_join_request_queries: Option<bool>,
    has_topics_enabled: Option<bool>,
    allows_users_to_create_topics: Option<bool>,
    has_topic_sidebar: Option<bool>,
    can_communicate_with_bots: Option<bool>,
    callback_query_mode: Option<String>,
}

impl BotSettingsArg {
    /// The `bots.setBotSettings` call; `None` when nothing changes. The
    /// callback query mode is `default`, `auto` or `inline` (Telegram
    /// spells the default as an empty string).
    fn into_tl(self) -> Result<Option<tl::functions::bots::SetBotSettings>, PyErr> {
        let callback_mode = match self.callback_query_mode.as_deref() {
            None => None,
            Some("default") => Some(String::new()),
            Some(mode @ ("auto" | "inline")) => Some(mode.to_owned()),
            Some(other) => {
                return Err(config_err(format!(
                    "unsupported callback query mode {other:?}: use \"default\", \"auto\" or \"inline\""
                )));
            }
        };
        let call = tl::functions::bots::SetBotSettings {
            bot: None,
            inline_mode: self.supports_inline_queries,
            inline_placeholder: self.inline_query_placeholder,
            inline_geo: self.needs_inline_query_location,
            inline_feedback: self.inline_feedback_share_denominator,
            // Telegram stores the opposite: whether the bot is kept out of groups
            nochats: self.can_join_groups.map(|can| !can),
            chat_history: self.can_read_all_group_messages,
            business: self.can_connect_to_business,
            can_manage_bots: self.can_manage_bots,
            guestchat: self.supports_guest_queries,
            guard: self.supports_join_request_queries,
            forum_view: self.has_topics_enabled,
            forum_can_manage_topics: self.allows_users_to_create_topics,
            forum_sidebar: self.has_topic_sidebar,
            bot_to_bot_communication_mode: self.can_communicate_with_bots,
            callback_mode,
        };
        let unchanged = call.inline_mode.is_none()
            && call.inline_placeholder.is_none()
            && call.inline_geo.is_none()
            && call.inline_feedback.is_none()
            && call.nochats.is_none()
            && call.chat_history.is_none()
            && call.business.is_none()
            && call.can_manage_bots.is_none()
            && call.guestchat.is_none()
            && call.guard.is_none()
            && call.forum_view.is_none()
            && call.forum_can_manage_topics.is_none()
            && call.forum_sidebar.is_none()
            && call.bot_to_bot_communication_mode.is_none()
            && call.callback_mode.is_none();
        Ok((!unchanged).then_some(call))
    }
}

#[pymethods]
impl PyClient {
    /// Change the bot's own settings (`bots.setBotSettings`): the keys of
    /// `settings` are the Bot API's `setMySettings` parameters, and the
    /// ones left out stay as they are. Nothing is sent when none is given.
    #[pyo3(signature = (settings: "dict[str, Any]"))]
    async fn set_bot_settings(&self, settings: Arg<BotSettingsArg>) -> PyResult<bool> {
        let Some(call) = settings.0.into_tl()? else {
            return Ok(true);
        };
        self.run(move |ctx| async move {
            let user = ctx.invoke(&call).await?;
            ctx.ingest_wire(vec![user], Vec::new()).await;
            Ok(true)
        })
        .await
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn settings_map_onto_the_raw_call() {
        let call = BotSettingsArg {
            can_join_groups: Some(false),
            inline_query_placeholder: Some("Search…".into()),
            has_topic_sidebar: Some(true),
            callback_query_mode: Some("default".into()),
            ..Default::default()
        }
        .into_tl()
        .unwrap()
        .unwrap();
        assert_eq!(call.nochats, Some(true));
        assert_eq!(call.inline_placeholder.as_deref(), Some("Search…"));
        assert_eq!(call.forum_sidebar, Some(true));
        assert_eq!(call.callback_mode.as_deref(), Some(""));
        assert_eq!(call.inline_mode, None);

        let call = BotSettingsArg {
            callback_query_mode: Some("inline".into()),
            ..Default::default()
        }
        .into_tl()
        .unwrap()
        .unwrap();
        assert_eq!(call.callback_mode.as_deref(), Some("inline"));
    }

    #[test]
    fn no_settings_means_no_call() {
        assert!(BotSettingsArg::default().into_tl().unwrap().is_none());
    }
}
