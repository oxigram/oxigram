//! Invite links, their joiners and the admins who made them, as schema
//! JSON (`chat_invite_link`, `chat_joiner`, `chat_admin_with_invite_links`).

use grammers_tl_types as tl;
use serde_json::{Value, json};

use super::{user_or_stub, versioned};

/// An exported invite as schema `chat_invite_link`, its creator looked up in
/// `users` (left out when the reply carries no users). The public
/// join-requests placeholder is no link: `None`.
pub(crate) fn invite_link_json(
    invite: &tl::enums::ExportedChatInvite,
    users: Option<&[tl::enums::User]>,
) -> Option<Value> {
    let tl::enums::ExportedChatInvite::ChatInviteExported(invite) = invite else {
        return None;
    };
    let pricing = invite
        .subscription_pricing
        .as_ref()
        .map(|tl::enums::StarsSubscriptionPricing::Pricing(p)| p);
    Some(versioned(json!({
        "invite_link": invite.link,
        "date": invite.date,
        "is_primary": invite.permanent,
        "is_revoked": invite.revoked,
        "creator": users.map(|users| user_or_stub(users, invite.admin_id)),
        "name": invite.title,
        "creates_join_request": invite.request_needed,
        "start_date": invite.start_date,
        "expire_date": invite.expire_date,
        "member_limit": invite.usage_limit,
        "member_count": invite.usage,
        "pending_join_request_count": invite.requested,
        "subscription_period": pricing.map(|p| p.period),
        "subscription_price": pricing.map(|p| p.amount),
    })))
}

/// The invite a `messages.ExportedChatInvite` reply carries (the new one,
/// when the edit replaced it) as schema `chat_invite_link`.
pub(crate) fn exported_invite_json(
    reply: &tl::enums::messages::ExportedChatInvite,
) -> Option<Value> {
    match reply {
        tl::enums::messages::ExportedChatInvite::Invite(reply) => {
            invite_link_json(&reply.invite, Some(&reply.users))
        }
        tl::enums::messages::ExportedChatInvite::Replaced(reply) => {
            invite_link_json(&reply.new_invite, Some(&reply.users))
        }
    }
}

/// A user who joined (or asked to join) by a link, as schema `chat_joiner`.
pub(crate) fn chat_joiner_json(
    importer: &tl::enums::ChatInviteImporter,
    users: &[tl::enums::User],
) -> Value {
    let tl::enums::ChatInviteImporter::Importer(importer) = importer;
    versioned(json!({
        "user": user_or_stub(users, importer.user_id),
        "date": importer.date,
        "bio": importer.about,
        "pending": importer.requested,
        "approved_by": importer.approved_by.map(|id| user_or_stub(users, id)),
    }))
}

/// An admin and how many links they made, as schema
/// `chat_admin_with_invite_links`.
pub(crate) fn admin_with_invites_json(
    admin: &tl::enums::ChatAdminWithInvites,
    users: &[tl::enums::User],
) -> Value {
    let tl::enums::ChatAdminWithInvites::Invites(admin) = admin;
    versioned(json!({
        "admin": user_or_stub(users, admin.admin_id),
        "chat_invite_links_count": admin.invites_count,
        "revoked_chat_invite_links_count": admin.revoked_invites_count,
    }))
}

#[cfg(test)]
mod tests {
    use super::*;

    fn user(id: i64, name: &str) -> tl::enums::User {
        let mut user = super::super::tests::raw_user(None);
        if let tl::enums::User::User(u) = &mut user {
            u.id = id;
            u.first_name = Some(name.to_string());
        }
        user
    }

    fn exported(link: &str, admin_id: i64) -> tl::types::ChatInviteExported {
        tl::types::ChatInviteExported {
            revoked: false,
            permanent: true,
            request_needed: false,
            link: link.to_string(),
            admin_id,
            date: 100,
            start_date: None,
            expire_date: Some(200),
            usage_limit: Some(5),
            usage: Some(2),
            requested: None,
            subscription_expired: None,
            title: Some("team".to_string()),
            subscription_pricing: None,
        }
    }

    #[test]
    fn invite_links_carry_pyrogram_fields_and_their_creator() {
        let invite =
            tl::enums::ExportedChatInvite::ChatInviteExported(exported("https://t.me/+x", 7));
        let value = invite_link_json(&invite, Some(&[user(7, "Ann")])).unwrap();
        assert_eq!(value["invite_link"], "https://t.me/+x");
        assert_eq!(value["is_primary"], true);
        assert_eq!(value["name"], "team");
        assert_eq!(value["member_limit"], 5);
        assert_eq!(value["member_count"], 2);
        assert_eq!(value["creator"]["first_name"], "Ann");
        assert!(invite_link_json(&invite, None).unwrap()["creator"].is_null());
        assert!(
            invite_link_json(
                &tl::enums::ExportedChatInvite::ChatInvitePublicJoinRequests,
                None
            )
            .is_none()
        );
    }

    #[test]
    fn subscription_links_carry_their_pricing() {
        let mut link = exported("https://t.me/+s", 7);
        assert!(
            invite_link_json(
                &tl::enums::ExportedChatInvite::ChatInviteExported(link.clone()),
                None
            )
            .unwrap()["subscription_period"]
                .is_null()
        );
        link.subscription_pricing = Some(tl::enums::StarsSubscriptionPricing::Pricing(
            tl::types::StarsSubscriptionPricing {
                period: 2592000,
                amount: 50,
            },
        ));
        let value = invite_link_json(
            &tl::enums::ExportedChatInvite::ChatInviteExported(link),
            None,
        )
        .unwrap();
        assert_eq!(value["subscription_period"], 2592000);
        assert_eq!(value["subscription_price"], 50);
    }

    #[test]
    fn a_replaced_invite_answers_with_the_new_link() {
        let reply = tl::enums::messages::ExportedChatInvite::Replaced(
            tl::types::messages::ExportedChatInviteReplaced {
                invite: tl::enums::ExportedChatInvite::ChatInviteExported(exported("old", 7)),
                new_invite: tl::enums::ExportedChatInvite::ChatInviteExported(exported("new", 7)),
                users: vec![user(7, "Ann")],
            },
        );
        assert_eq!(exported_invite_json(&reply).unwrap()["invite_link"], "new");
    }

    #[test]
    fn joiners_and_admins() {
        let importer = tl::enums::ChatInviteImporter::Importer(tl::types::ChatInviteImporter {
            requested: true,
            via_chatlist: false,
            user_id: 7,
            date: 100,
            about: Some("hi".to_string()),
            approved_by: Some(8),
        });
        let users = [user(7, "Ann"), user(8, "Bob")];
        let joiner = chat_joiner_json(&importer, &users);
        assert_eq!(joiner["user"]["first_name"], "Ann");
        assert_eq!(joiner["pending"], true);
        assert_eq!(joiner["bio"], "hi");
        assert_eq!(joiner["approved_by"]["first_name"], "Bob");

        let admin = tl::enums::ChatAdminWithInvites::Invites(tl::types::ChatAdminWithInvites {
            admin_id: 8,
            invites_count: 3,
            revoked_invites_count: 1,
        });
        let admin = admin_with_invites_json(&admin, &users);
        assert_eq!(admin["admin"]["first_name"], "Bob");
        assert_eq!(admin["chat_invite_links_count"], 3);
        assert_eq!(admin["revoked_chat_invite_links_count"], 1);
    }
}
