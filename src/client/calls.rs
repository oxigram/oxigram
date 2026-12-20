//! Request helpers shared by the native methods: `invoke` with the error
//! mapped onto the payload channel, `invoke_updates` that also ingests the
//! reply's peers, and the peer-kind guards Pyrogram applies before a
//! request (a `ValueError` on the Python side).

use grammers_client::peer::Peer;
use grammers_session::types::{PeerKind, PeerRef};
use grammers_tl_types as tl;
use serde_json::Value;

use crate::client::bridge::{CoreResult, err_payload, invocation_payload};
use crate::client::context::Ctx;
use crate::client::peers::updates_peer_lists;
use crate::convert::peer_json;

impl Ctx {
    /// Invoke a request on the home DC; an error becomes its payload.
    pub(crate) async fn invoke<R: tl::RemoteCall>(&self, request: &R) -> CoreResult<R::Return> {
        self.client
            .invoke(request)
            .await
            .map_err(|e| invocation_payload(&e))
    }

    /// Invoke a request on behalf of a business account when `business`
    /// names one of its bot's connections (`invokeWithBusinessConnection`,
    /// which answers as the inner request does), else as is.
    pub(crate) async fn invoke_as<R: tl::RemoteCall>(
        &self,
        business: Option<&str>,
        request: R,
    ) -> CoreResult<R::Return> {
        match business {
            Some(connection_id) => {
                self.invoke(&tl::functions::InvokeWithBusinessConnection {
                    connection_id: connection_id.to_string(),
                    query: request,
                })
                .await
            }
            None => self.invoke(&request).await,
        }
    }

    /// Invoke a request that answers with `Updates` and feed the users and
    /// chats it carries to the peer caches.
    pub(crate) async fn invoke_updates<R>(&self, request: &R) -> CoreResult<tl::enums::Updates>
    where
        R: tl::RemoteCall<Return = tl::enums::Updates>,
    {
        let updates = self.invoke(request).await?;
        self.ingest_updates(&updates).await;
        Ok(updates)
    }

    /// Cache the peers of an `Updates` reply and return its first chat as
    /// schema `chat` (the group or channel a request created or changed).
    pub(crate) async fn updates_chat_json(
        &self,
        updates: &tl::enums::Updates,
    ) -> CoreResult<Value> {
        self.ingest_updates(updates).await;
        let (_, chats) = updates_peer_lists(updates);
        chats
            .into_iter()
            .next()
            .map(|chat| peer_json(&Peer::from_raw(&self.client, chat)))
            .ok_or_else(|| err_payload("other", "the reply carried no chat"))
    }

    /// The ref of a group or channel; a user raises `ValueError`.
    pub(crate) async fn group_ref(&self, chat_id: i64) -> CoreResult<PeerRef> {
        let peer_ref = self.peer_ref(chat_id).await?;
        match peer_ref.id.kind() {
            PeerKind::User => Err(wrong_peer_kind(chat_id, "a user")),
            PeerKind::Chat | PeerKind::Channel => Ok(peer_ref),
        }
    }

    /// The ref of a supergroup or channel; users and basic groups raise
    /// `ValueError`.
    pub(crate) async fn channel_ref(&self, chat_id: i64) -> CoreResult<PeerRef> {
        let peer_ref = self.peer_ref(chat_id).await?;
        match peer_ref.id.kind() {
            PeerKind::Channel => Ok(peer_ref),
            PeerKind::User | PeerKind::Chat => Err(wrong_peer_kind(chat_id, "a user or chat")),
        }
    }
}

/// Pyrogram's `ValueError` for a chat id of the wrong kind.
pub(crate) fn wrong_peer_kind(chat_id: i64, what: &str) -> Value {
    err_payload(
        "value",
        format!("The chat_id \"{chat_id}\" belongs to {what}"),
    )
}
