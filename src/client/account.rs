//! A user account's own settings past Pyrogram 2.0.106: the business
//! recipients, greeting and away messages and opening hours it sets, the
//! rights it gives a connected bot, and its privacy rules.

use grammers_tl_types as tl;
use serde::Deserialize;

use crate::client::bridge::{CoreResult, flag, or_default};
use crate::client::context::Ctx;

/// Which private chats a business feature applies to (TDLib's
/// `businessRecipients`).
#[derive(Deserialize, Default)]
pub(crate) struct BusinessRecipientsArg {
    #[serde(default, deserialize_with = "or_default")]
    chat_ids: Vec<i64>,
    #[serde(default, deserialize_with = "or_default")]
    excluded_chat_ids: Vec<i64>,
    #[serde(default, deserialize_with = "flag")]
    select_existing_chats: bool,
    #[serde(default, deserialize_with = "flag")]
    select_new_chats: bool,
    #[serde(default, deserialize_with = "flag")]
    select_contacts: bool,
    #[serde(default, deserialize_with = "flag")]
    select_non_contacts: bool,
    #[serde(default, deserialize_with = "flag")]
    exclude_selected_chats: bool,
}

impl Ctx {
    /// The users behind marked chat ids, `None` when there are none.
    async fn input_users(&self, chat_ids: &[i64]) -> CoreResult<Option<Vec<tl::enums::InputUser>>> {
        if chat_ids.is_empty() {
            return Ok(None);
        }
        let mut users = Vec::with_capacity(chat_ids.len());
        for &chat_id in chat_ids {
            users.push(self.peer_ref(chat_id).await?.into());
        }
        Ok(Some(users))
    }
}

impl BusinessRecipientsArg {
    /// The recipients of a greeting or away message.
    pub(crate) async fn input(&self, ctx: &Ctx) -> CoreResult<tl::enums::InputBusinessRecipients> {
        Ok(tl::enums::InputBusinessRecipients::Recipients(
            tl::types::InputBusinessRecipients {
                existing_chats: self.select_existing_chats,
                new_chats: self.select_new_chats,
                contacts: self.select_contacts,
                non_contacts: self.select_non_contacts,
                exclude_selected: self.exclude_selected_chats,
                users: ctx.input_users(&self.chat_ids).await?,
            },
        ))
    }

    /// The chats a connected bot manages, which may also leave some out.
    pub(crate) async fn bot_input(
        &self,
        ctx: &Ctx,
    ) -> CoreResult<tl::enums::InputBusinessBotRecipients> {
        Ok(tl::enums::InputBusinessBotRecipients::Recipients(
            tl::types::InputBusinessBotRecipients {
                existing_chats: self.select_existing_chats,
                new_chats: self.select_new_chats,
                contacts: self.select_contacts,
                non_contacts: self.select_non_contacts,
                exclude_selected: self.exclude_selected_chats,
                users: ctx.input_users(&self.chat_ids).await?,
                exclude_users: ctx.input_users(&self.excluded_chat_ids).await?,
            },
        ))
    }
}

/// A greeting message's settings (TDLib's
/// `businessGreetingMessageSettings`).
#[derive(Deserialize)]
pub(crate) struct GreetingMessageArg {
    shortcut_id: i32,
    #[serde(default, deserialize_with = "or_default")]
    recipients: BusinessRecipientsArg,
    inactivity_days: i32,
}

impl GreetingMessageArg {
    pub(crate) async fn input(
        &self,
        ctx: &Ctx,
    ) -> CoreResult<tl::enums::InputBusinessGreetingMessage> {
        Ok(tl::enums::InputBusinessGreetingMessage::Message(
            tl::types::InputBusinessGreetingMessage {
                shortcut_id: self.shortcut_id,
                recipients: self.recipients.input(ctx).await?,
                no_activity_days: self.inactivity_days,
            },
        ))
    }
}

/// When an away message is sent (TDLib's `BusinessAwayMessageSchedule`).
#[derive(Deserialize)]
#[serde(tag = "type", rename_all = "snake_case")]
pub(crate) enum AwayScheduleArg {
    Always,
    OutsideOfOpeningHours,
    Custom { start_date: i32, end_date: i32 },
}

/// An away message's settings (TDLib's `businessAwayMessageSettings`).
#[derive(Deserialize)]
pub(crate) struct AwayMessageArg {
    shortcut_id: i32,
    #[serde(default, deserialize_with = "or_default")]
    recipients: BusinessRecipientsArg,
    schedule: AwayScheduleArg,
    #[serde(default, deserialize_with = "flag")]
    offline_only: bool,
}

impl AwayMessageArg {
    pub(crate) async fn input(&self, ctx: &Ctx) -> CoreResult<tl::enums::InputBusinessAwayMessage> {
        let schedule = match self.schedule {
            AwayScheduleArg::Always => tl::enums::BusinessAwayMessageSchedule::Always,
            AwayScheduleArg::OutsideOfOpeningHours => {
                tl::enums::BusinessAwayMessageSchedule::OutsideWorkHours
            }
            AwayScheduleArg::Custom {
                start_date,
                end_date,
            } => tl::enums::BusinessAwayMessageSchedule::Custom(
                tl::types::BusinessAwayMessageScheduleCustom {
                    start_date,
                    end_date,
                },
            ),
        };
        Ok(tl::enums::InputBusinessAwayMessage::Message(
            tl::types::InputBusinessAwayMessage {
                offline_only: self.offline_only,
                shortcut_id: self.shortcut_id,
                schedule,
                recipients: self.recipients.input(ctx).await?,
            },
        ))
    }
}

/// A span of the week a business is open, in minutes from Monday 00:00.
#[derive(Deserialize)]
struct OpeningIntervalArg {
    opening_minute: i32,
    closing_minute: i32,
}

/// When a business is open (the Bot API's `BusinessOpeningHours`).
#[derive(Deserialize)]
pub(crate) struct OpeningHoursArg {
    time_zone_name: String,
    opening_hours: Vec<OpeningIntervalArg>,
}

impl OpeningHoursArg {
    pub(crate) fn work_hours(self) -> tl::enums::BusinessWorkHours {
        tl::enums::BusinessWorkHours::Hours(tl::types::BusinessWorkHours {
            open_now: false,
            timezone_id: self.time_zone_name,
            weekly_open: self
                .opening_hours
                .into_iter()
                .map(|interval| {
                    tl::enums::BusinessWeeklyOpen::Open(tl::types::BusinessWeeklyOpen {
                        start_minute: interval.opening_minute,
                        end_minute: interval.closing_minute,
                    })
                })
                .collect(),
        })
    }
}

/// What a business account lets a connected bot do (the Bot API's
/// `BusinessBotRights`).
#[derive(Deserialize, Default)]
pub(crate) struct BusinessBotRightsArg {
    #[serde(default, deserialize_with = "flag")]
    can_reply: bool,
    #[serde(default, deserialize_with = "flag")]
    can_read_messages: bool,
    #[serde(default, deserialize_with = "flag")]
    can_delete_sent_messages: bool,
    #[serde(default, deserialize_with = "flag")]
    can_delete_all_messages: bool,
    #[serde(default, deserialize_with = "flag")]
    can_edit_name: bool,
    #[serde(default, deserialize_with = "flag")]
    can_edit_bio: bool,
    #[serde(default, deserialize_with = "flag")]
    can_edit_profile_photo: bool,
    #[serde(default, deserialize_with = "flag")]
    can_edit_username: bool,
    #[serde(default, deserialize_with = "flag")]
    can_change_gift_settings: bool,
    #[serde(default, deserialize_with = "flag")]
    can_view_gifts_and_stars: bool,
    #[serde(default, deserialize_with = "flag")]
    can_convert_gifts_to_stars: bool,
    #[serde(default, deserialize_with = "flag")]
    can_transfer_and_upgrade_gifts: bool,
    #[serde(default, deserialize_with = "flag")]
    can_transfer_stars: bool,
    #[serde(default, deserialize_with = "flag")]
    can_manage_stories: bool,
}

impl BusinessBotRightsArg {
    pub(crate) fn rights(&self) -> tl::enums::BusinessBotRights {
        tl::enums::BusinessBotRights::Rights(tl::types::BusinessBotRights {
            reply: self.can_reply,
            read_messages: self.can_read_messages,
            delete_sent_messages: self.can_delete_sent_messages,
            delete_received_messages: self.can_delete_all_messages,
            edit_name: self.can_edit_name,
            edit_bio: self.can_edit_bio,
            edit_profile_photo: self.can_edit_profile_photo,
            edit_username: self.can_edit_username,
            view_gifts: self.can_view_gifts_and_stars,
            sell_gifts: self.can_convert_gifts_to_stars,
            change_gift_settings: self.can_change_gift_settings,
            transfer_and_upgrade_gifts: self.can_transfer_and_upgrade_gifts,
            transfer_stars: self.can_transfer_stars,
            manage_stories: self.can_manage_stories,
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn away_schedules_map_onto_tdlib_names() {
        let arg: AwayScheduleArg =
            serde_json::from_value(serde_json::json!({"type": "outside_of_opening_hours"}))
                .unwrap();
        assert!(matches!(arg, AwayScheduleArg::OutsideOfOpeningHours));
        let arg: AwayScheduleArg = serde_json::from_value(
            serde_json::json!({"type": "custom", "start_date": 10, "end_date": 20}),
        )
        .unwrap();
        assert!(matches!(
            arg,
            AwayScheduleArg::Custom {
                start_date: 10,
                end_date: 20
            }
        ));
    }

    #[test]
    fn opening_hours_become_weekly_spans() {
        let arg: OpeningHoursArg = serde_json::from_value(serde_json::json!({
            "time_zone_name": "Europe/Rome",
            "opening_hours": [{"opening_minute": 540, "closing_minute": 1080}],
        }))
        .unwrap();
        let tl::enums::BusinessWorkHours::Hours(hours) = arg.work_hours();
        assert_eq!(hours.timezone_id, "Europe/Rome");
        let tl::enums::BusinessWeeklyOpen::Open(open) = &hours.weekly_open[0];
        assert_eq!((open.start_minute, open.end_minute), (540, 1080));
    }

    #[test]
    fn bot_rights_map_onto_tl_flags() {
        let arg: BusinessBotRightsArg = serde_json::from_value(serde_json::json!({
            "can_reply": true,
            "can_delete_all_messages": true,
            "can_convert_gifts_to_stars": null,
        }))
        .unwrap();
        let tl::enums::BusinessBotRights::Rights(rights) = arg.rights();
        assert!(rights.reply && rights.delete_received_messages);
        assert!(!rights.sell_gifts && !rights.read_messages);
    }
}
