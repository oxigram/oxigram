//! Chat folders (`messages.updateDialogFilter`) and their shareable links
//! (`chatlists.*`): the folder argument, and looking up the chats a
//! folder names.

use grammers_tl_types as tl;
use serde::Deserialize;
use serde_json::Value;

use crate::client::bridge::{CoreResult, flag, or_default};
use crate::client::context::Ctx;
use crate::convert::{
    chat_json_stub, find_chat, find_user, marked_channel_id, marked_chat_id, marked_user_id,
    peer_json, raw_chat_json, raw_user_chat_json,
};

/// A folder as `create_folder`/`edit_folder` send it: every field, the
/// Python layer having merged the changes into the current folder. A
/// shareable folder (`is_shareable`) keeps only its title, icon, color and
/// chats.
#[derive(Deserialize, Default)]
pub(crate) struct FolderArg {
    #[serde(default, deserialize_with = "or_default")]
    title: String,
    #[serde(default)]
    emoji: Option<String>,
    #[serde(default)]
    color: Option<i32>,
    #[serde(default = "yes", deserialize_with = "animate")]
    animate_custom_emoji: bool,
    #[serde(default, deserialize_with = "flag")]
    is_shareable: bool,
    #[serde(default, deserialize_with = "or_default")]
    pinned_chats: Vec<i64>,
    #[serde(default, deserialize_with = "or_default")]
    included_chats: Vec<i64>,
    #[serde(default, deserialize_with = "or_default")]
    excluded_chats: Vec<i64>,
    #[serde(default, deserialize_with = "flag")]
    include_contacts: bool,
    #[serde(default, deserialize_with = "flag")]
    include_non_contacts: bool,
    #[serde(default, deserialize_with = "flag")]
    include_groups: bool,
    #[serde(default, deserialize_with = "flag")]
    include_channels: bool,
    #[serde(default, deserialize_with = "flag")]
    include_bots: bool,
    #[serde(default, deserialize_with = "flag")]
    exclude_muted: bool,
    #[serde(default, deserialize_with = "flag")]
    exclude_read: bool,
    #[serde(default, deserialize_with = "flag")]
    exclude_archived: bool,
}

fn yes() -> bool {
    true
}

/// `animate_custom_emoji`, `null` meaning the default (animated).
fn animate<'de, D: serde::Deserializer<'de>>(deserializer: D) -> Result<bool, D::Error> {
    Ok(Option::<bool>::deserialize(deserializer)?.unwrap_or(true))
}

impl FolderArg {
    /// The folder as a `DialogFilter` with id `id`, its chats resolved.
    pub(crate) async fn into_tl(
        self,
        ctx: &Ctx,
        id: i32,
        entities: Vec<tl::enums::MessageEntity>,
    ) -> CoreResult<tl::enums::DialogFilter> {
        let title = tl::enums::TextWithEntities::Entities(tl::types::TextWithEntities {
            text: self.title,
            entities,
        });
        let pinned_peers = ctx.input_peers(&self.pinned_chats).await?;
        let include_peers = ctx.input_peers(&self.included_chats).await?;
        if self.is_shareable {
            return Ok(tl::enums::DialogFilter::Chatlist(
                tl::types::DialogFilterChatlist {
                    has_my_invites: false,
                    title_noanimate: !self.animate_custom_emoji,
                    id,
                    title,
                    emoticon: self.emoji,
                    color: self.color,
                    pinned_peers,
                    include_peers,
                },
            ));
        }
        Ok(tl::enums::DialogFilter::Filter(tl::types::DialogFilter {
            contacts: self.include_contacts,
            non_contacts: self.include_non_contacts,
            groups: self.include_groups,
            broadcasts: self.include_channels,
            bots: self.include_bots,
            exclude_muted: self.exclude_muted,
            exclude_read: self.exclude_read,
            exclude_archived: self.exclude_archived,
            title_noanimate: !self.animate_custom_emoji,
            id,
            title,
            emoticon: self.emoji,
            color: self.color,
            pinned_peers,
            include_peers,
            exclude_peers: ctx.input_peers(&self.excluded_chats).await?,
        }))
    }
}

impl Ctx {
    /// The input peers of marked chat ids, in order.
    pub(crate) async fn input_peers(
        &self,
        chat_ids: &[i64],
    ) -> CoreResult<Vec<tl::enums::InputPeer>> {
        let mut peers = Vec::with_capacity(chat_ids.len());
        for &chat_id in chat_ids {
            peers.push(self.peer_ref(chat_id).await?.into());
        }
        Ok(peers)
    }

    /// The users and chats of `peers`, through `messages.getPeerDialogs`
    /// 100 at a time (and cached). A page Telegram refuses (a chat the
    /// account left, say) is skipped: its chats show as stubs.
    pub(crate) async fn peer_dialog_lists(
        &self,
        peers: Vec<tl::enums::InputPeer>,
    ) -> (Vec<tl::enums::User>, Vec<tl::enums::Chat>) {
        let (mut users, mut chats) = (Vec::new(), Vec::new());
        for page in peers.chunks(100) {
            let request = tl::functions::messages::GetPeerDialogs {
                peers: page
                    .iter()
                    .cloned()
                    .map(|peer| {
                        tl::enums::InputDialogPeer::Peer(tl::types::InputDialogPeer { peer })
                    })
                    .collect(),
            };
            if let Ok(tl::enums::messages::PeerDialogs::Dialogs(reply)) =
                self.invoke(&request).await
            {
                self.ingest_wire(reply.users.clone(), reply.chats.clone())
                    .await;
                users.extend(reply.users);
                chats.extend(reply.chats);
            }
        }
        (users, chats)
    }

    /// A peer as schema `chat`: from a reply's lists, else from the peer
    /// cache, else a stub with its id and type.
    pub(crate) fn chat_json_of(
        &self,
        peer: &tl::enums::Peer,
        users: &[tl::enums::User],
        chats: &[tl::enums::Chat],
    ) -> Value {
        let (listed, marked, kind) = match peer {
            tl::enums::Peer::User(p) => (
                find_user(users, p.user_id).map(raw_user_chat_json),
                marked_user_id(p.user_id),
                "private",
            ),
            tl::enums::Peer::Chat(p) => (
                find_chat(chats, p.chat_id).map(raw_chat_json),
                marked_chat_id(p.chat_id),
                "group",
            ),
            tl::enums::Peer::Channel(p) => (
                find_chat(chats, p.channel_id).map(raw_chat_json),
                marked_channel_id(p.channel_id),
                "channel",
            ),
        };
        listed
            .or_else(|| self.cached_peer(marked).as_ref().map(peer_json))
            .unwrap_or_else(|| chat_json_stub(marked, kind))
    }
}
