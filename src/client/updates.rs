//! The update stream slot, the `StreamGuard` that hands the stream back
//! when a `next_update` task ends, and the `PendingUpdate` that keeps a
//! cancelled `next_update` from losing its update.

use std::sync::{Arc, Mutex};

use serde_json::Value;
use tokio::task::{JoinError, JoinHandle};

use grammers_client::client::UpdateStream;
use grammers_client::peer::{Peer, PeerMap};
use grammers_tl_types as tl;
use pyo3::prelude::*;

use crate::client::PyClient;
use crate::client::bridge::{CoreResult, config_err};

/// Holds the update stream while a `next_update` task reads from it and puts
/// it back in its slot when the task ends: with an update, an error, a
/// `stop()` or a panic. Cancelling the Python await does not end the task;
/// [`PendingUpdate`] covers that case.
pub(crate) struct StreamGuard {
    pub(crate) slot: Arc<Mutex<Option<UpdateStream>>>,
    pub(crate) stream: Option<UpdateStream>,
}

impl StreamGuard {
    pub(crate) fn new(slot: Arc<Mutex<Option<UpdateStream>>>, stream: UpdateStream) -> Self {
        Self {
            slot,
            stream: Some(stream),
        }
    }
}

impl Drop for StreamGuard {
    fn drop(&mut self) {
        if let Some(stream) = self.stream.take() {
            *self.slot.lock().unwrap() = Some(stream);
        }
    }
}

/// What a `next_update` task yields: `None` once stopped, else the update
/// envelope and, when asked for, its raw TL (update, users, chats).
pub(crate) type FetchedUpdate = Option<(Value, Option<RawUpdate>)>;
pub(crate) type RawUpdate = (Vec<u8>, Vec<Vec<u8>>, Vec<Vec<u8>>);
pub(crate) type UpdateTask = JoinHandle<CoreResult<FetchedUpdate>>;
/// Where a cancelled `next_update` parks its still-running task.
pub(crate) type PendingSlot = Arc<Mutex<Option<UpdateTask>>>;

/// A `next_update` task being awaited. When Python cancels the await, the
/// task keeps running (it owns the stream through its [`StreamGuard`] and
/// may already hold an update), so dropping this parks it in the client's
/// slot: the next `next_update` awaits that task instead of reading the
/// stream again, and its update is delivered rather than lost.
pub(crate) struct PendingUpdate {
    slot: PendingSlot,
    task: Option<UpdateTask>,
}

impl PendingUpdate {
    pub(crate) fn new(slot: PendingSlot, task: UpdateTask) -> Self {
        Self {
            slot,
            task: Some(task),
        }
    }

    /// Await the task to completion; only then is it no longer parked on drop.
    pub(crate) async fn wait(&mut self) -> Result<CoreResult<FetchedUpdate>, JoinError> {
        let task = self.task.as_mut().expect("awaited once");
        let outcome = task.await;
        self.task = None;
        outcome
    }
}

impl Drop for PendingUpdate {
    fn drop(&mut self) {
        if let Some(task) = self.task.take() {
            *self.slot.lock().unwrap() = Some(task);
        }
    }
}

impl PyClient {
    pub(crate) fn take_stream(&self, context: &str) -> PyResult<UpdateStream> {
        self.stream
            .lock()
            .unwrap()
            .take()
            .ok_or_else(|| config_err(context))
    }

    pub(crate) fn put_stream(&self, stream: UpdateStream) {
        *self.stream.lock().unwrap() = Some(stream);
    }
}

/// The raw users and chats an update arrived with, as Pyrogram hands them to
/// raw handlers.
pub(crate) fn peer_map_lists(peers: &PeerMap) -> (Vec<tl::enums::User>, Vec<tl::enums::Chat>) {
    let mut users = Vec::new();
    let mut chats = Vec::new();
    for (_, peer) in peers.iter() {
        match peer {
            Peer::User(user) => users.push(user.raw.clone()),
            Peer::Group(group) => chats.push(group.raw.clone()),
            Peer::Channel(channel) => chats.push(tl::enums::Chat::Channel(channel.raw.clone())),
            Peer::Community(community) => {
                chats.push(tl::enums::Chat::Community(community.raw.clone()))
            }
        }
    }
    (users, chats)
}
