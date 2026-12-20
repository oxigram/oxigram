//! The update stream slot and the `StreamGuard` that keeps `next_update`
//! cancellation-safe.

use std::sync::{Arc, Mutex};

use grammers_client::client::UpdateStream;
use grammers_client::peer::{Peer, PeerMap};
use grammers_tl_types as tl;
use pyo3::prelude::*;

use crate::client::PyClient;
use crate::client::bridge::config_err;

/// Holds the update stream while `next_update` runs and puts it back in its
/// slot on drop, so a cancelled call cannot lose it.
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
