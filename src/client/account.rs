//! A user account's own settings past Pyrogram 2.0.106: the business
//! recipients, greeting and away messages and opening hours it sets, the
//! rights it gives a connected bot, and its privacy rules.

use grammers_session::types::PeerId;
use grammers_tl_types as tl;
use serde::Deserialize;

use crate::client::bridge::{CoreResult, err_payload, flag, or_default};
use crate::client::context::Ctx;
use crate::client::gifts::AcceptedGiftTypesArg;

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

/// A privacy setting, by the name of its `PrivacyKey` member.
pub(crate) fn input_privacy_key(key: &str) -> CoreResult<tl::enums::InputPrivacyKey> {
    use tl::enums::InputPrivacyKey as K;
    Ok(match key {
        "status_timestamp" => K::StatusTimestamp,
        "chat_invite" => K::ChatInvite,
        "phone_call" => K::PhoneCall,
        "phone_p2p" => K::PhoneP2P,
        "forwards" => K::Forwards,
        "profile_photo" => K::ProfilePhoto,
        "phone_number" => K::PhoneNumber,
        "added_by_phone" => K::AddedByPhone,
        "voice_messages" => K::VoiceMessages,
        "about" => K::About,
        "birthday" => K::Birthday,
        "star_gifts_auto_save" => K::StarGiftsAutoSave,
        "no_paid_messages" => K::NoPaidMessages,
        "saved_music" => K::SavedMusic,
        _ => {
            return Err(err_payload(
                "value",
                format!("{key:?} is not a privacy key"),
            ));
        }
    })
}

/// One privacy rule, by its `PrivacyRule.type`.
#[derive(Deserialize)]
#[serde(tag = "type", rename_all = "snake_case")]
pub(crate) enum PrivacyRuleArg {
    AllowAll,
    AllowContacts,
    AllowCloseFriends,
    AllowPremium,
    AllowBots,
    AllowUsers { user_ids: Vec<i64> },
    AllowChats { chat_ids: Vec<i64> },
    DisallowAll,
    DisallowContacts,
    DisallowBots,
    DisallowUsers { user_ids: Vec<i64> },
    DisallowChats { chat_ids: Vec<i64> },
}

/// The bare ids of basic groups and channels, which the chat rules take.
fn bare_chat_ids(chat_ids: &[i64]) -> CoreResult<Vec<i64>> {
    chat_ids
        .iter()
        .map(|&chat_id| {
            PeerId::from_bot_api_dialog_id(chat_id)
                .filter(|_| chat_id < 0)
                .and_then(PeerId::bare_id)
                .ok_or_else(|| err_payload("value", format!("{chat_id} is not a group's id")))
        })
        .collect()
}

impl PrivacyRuleArg {
    pub(crate) async fn input(&self, ctx: &Ctx) -> CoreResult<tl::enums::InputPrivacyRule> {
        use tl::enums::InputPrivacyRule as R;
        Ok(match self {
            Self::AllowAll => R::InputPrivacyValueAllowAll,
            Self::AllowContacts => R::InputPrivacyValueAllowContacts,
            Self::AllowCloseFriends => R::InputPrivacyValueAllowCloseFriends,
            Self::AllowPremium => R::InputPrivacyValueAllowPremium,
            Self::AllowBots => R::InputPrivacyValueAllowBots,
            Self::DisallowAll => R::InputPrivacyValueDisallowAll,
            Self::DisallowContacts => R::InputPrivacyValueDisallowContacts,
            Self::DisallowBots => R::InputPrivacyValueDisallowBots,
            Self::AllowUsers { user_ids } => {
                R::InputPrivacyValueAllowUsers(tl::types::InputPrivacyValueAllowUsers {
                    users: ctx.input_users(user_ids).await?.unwrap_or_default(),
                })
            }
            Self::DisallowUsers { user_ids } => {
                R::InputPrivacyValueDisallowUsers(tl::types::InputPrivacyValueDisallowUsers {
                    users: ctx.input_users(user_ids).await?.unwrap_or_default(),
                })
            }
            Self::AllowChats { chat_ids } => R::InputPrivacyValueAllowChatParticipants(
                tl::types::InputPrivacyValueAllowChatParticipants {
                    chats: bare_chat_ids(chat_ids)?,
                },
            ),
            Self::DisallowChats { chat_ids } => R::InputPrivacyValueDisallowChatParticipants(
                tl::types::InputPrivacyValueDisallowChatParticipants {
                    chats: bare_chat_ids(chat_ids)?,
                },
            ),
        })
    }
}

/// The global privacy settings to change (the rest are kept, since the
/// server takes the whole object).
#[derive(Deserialize, Default)]
pub(crate) struct GlobalPrivacyArg {
    archive_and_mute_new_chats_from_unknown_users: Option<bool>,
    keep_unmuted_chats_archived: Option<bool>,
    keep_chats_from_folders_archived: Option<bool>,
    hide_read_marks: Option<bool>,
    new_chats_require_premium: Option<bool>,
    incoming_paid_message_star_count: Option<i64>,
    show_gift_button: Option<bool>,
    accepted_gift_types: Option<AcceptedGiftTypesArg>,
}

impl GlobalPrivacyArg {
    /// `current` with the given settings changed.
    pub(crate) fn apply(
        &self,
        current: tl::enums::GlobalPrivacySettings,
    ) -> tl::enums::GlobalPrivacySettings {
        let current = match &self.accepted_gift_types {
            Some(accepted) => {
                let tl::enums::GlobalPrivacySettings::Settings(s) = &current;
                let button = s.display_gifts_button;
                accepted.privacy_settings(current, button)
            }
            None => current,
        };
        let tl::enums::GlobalPrivacySettings::Settings(mut s) = current;
        let set = |field: &mut bool, value: Option<bool>| {
            if let Some(value) = value {
                *field = value;
            }
        };
        set(
            &mut s.archive_and_mute_new_noncontact_peers,
            self.archive_and_mute_new_chats_from_unknown_users,
        );
        set(
            &mut s.keep_archived_unmuted,
            self.keep_unmuted_chats_archived,
        );
        set(
            &mut s.keep_archived_folders,
            self.keep_chats_from_folders_archived,
        );
        set(&mut s.hide_read_marks, self.hide_read_marks);
        set(
            &mut s.new_noncontact_peers_require_premium,
            self.new_chats_require_premium,
        );
        set(&mut s.display_gifts_button, self.show_gift_button);
        if let Some(stars) = self.incoming_paid_message_star_count {
            s.noncontact_peers_paid_stars = (stars > 0).then_some(stars);
        }
        tl::enums::GlobalPrivacySettings::Settings(s)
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

    #[test]
    fn privacy_keys_and_chat_rules() {
        assert!(matches!(
            input_privacy_key("phone_p2p"),
            Ok(tl::enums::InputPrivacyKey::PhoneP2P)
        ));
        assert!(input_privacy_key("nope").is_err());
        assert_eq!(
            bare_chat_ids(&[-1_000_000_000_009, -12]).unwrap(),
            vec![9, 12]
        );
        assert!(bare_chat_ids(&[5]).is_err());
        let rule: PrivacyRuleArg =
            serde_json::from_value(serde_json::json!({"type": "disallow_chats", "chat_ids": [-5]}))
                .unwrap();
        assert!(matches!(rule, PrivacyRuleArg::DisallowChats { .. }));
    }

    #[test]
    fn global_privacy_changes_only_what_is_given() {
        let current =
            tl::enums::GlobalPrivacySettings::Settings(tl::types::GlobalPrivacySettings {
                archive_and_mute_new_noncontact_peers: true,
                keep_archived_unmuted: true,
                keep_archived_folders: false,
                hide_read_marks: false,
                new_noncontact_peers_require_premium: false,
                display_gifts_button: true,
                noncontact_peers_paid_stars: Some(10),
                disallowed_gifts: None,
            });
        let arg: GlobalPrivacyArg = serde_json::from_value(serde_json::json!({
            "hide_read_marks": true,
            "incoming_paid_message_star_count": 0,
            "accepted_gift_types": {"unlimited_gifts": true},
        }))
        .unwrap();
        let tl::enums::GlobalPrivacySettings::Settings(s) = arg.apply(current);
        assert!(s.hide_read_marks && s.archive_and_mute_new_noncontact_peers);
        assert!(s.keep_archived_unmuted && s.display_gifts_button);
        assert_eq!(s.noncontact_peers_paid_stars, None);
        let Some(tl::enums::DisallowedGiftsSettings::Settings(gifts)) = s.disallowed_gifts else {
            panic!("no gift settings");
        };
        assert!(!gifts.disallow_unlimited_stargifts && gifts.disallow_unique_stargifts);
    }
}
