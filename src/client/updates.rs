//! The update stream machinery (DESIGN.md §1): the `StreamGuard` that
//! keeps `next_update` cancellation-safe and the stream-slot helpers.

use std::sync::{Arc, Mutex};

use grammers_client::client::UpdateStream;
use pyo3::prelude::*;

use crate::client::bridge::config_err;
use crate::client::PyClient;

/// Holds the update stream while a `next_update` future runs, and returns
/// it to its slot on *every* exit — normal completion, `stop()`'s cancel
/// oneshot, or the spawned task being dropped (a Python-side cancellation
/// of the await; the stream must never be lost with it).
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
