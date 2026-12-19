//! The update stream slot and the `StreamGuard` that keeps `next_update`
//! cancellation-safe.

use std::sync::{Arc, Mutex};

use grammers_client::client::UpdateStream;
use pyo3::prelude::*;

use crate::client::bridge::config_err;
use crate::client::PyClient;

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
