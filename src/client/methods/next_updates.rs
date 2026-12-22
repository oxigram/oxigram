use super::*;

#[pymethods]
impl PyClient {
    /// Wait for updates and return the envelopes of all that are ready (at
    /// least one), oldest first, as dicts (built directly, not via JSON; the
    /// null fields of a message and of its peers are left out), or
    /// `None` once `stop()` has been called and the updates read before it
    /// have been returned.
    ///
    /// With `with_raw`, an envelope also carries its update as raw TL for
    /// raw handlers: `raw` (the serialized update) and `users`/`chats` (the
    /// serialized peers it arrived with). Without it those keys are absent
    /// and nothing is re-serialized. Updates are read ahead, so a change
    /// applies to the ones read after it.
    #[pyo3(signature = (with_raw = true))]
    async fn next_updates(&self, with_raw: bool) -> PyResult<Option<Vec<Py<PyAny>>>> {
        self.with_raw.store(with_raw, Ordering::Relaxed);
        let mut slot = self.pump.lock().await;
        let pump = match &mut *slot {
            Some(pump) => pump,
            None => match self.start_pump()? {
                Some(pump) => slot.insert(pump),
                None => return Ok(None),
            },
        };
        let Some(batch) = pump.next_batch().await else {
            // The pump ended: after an error, the next call starts another.
            let outcome = pump.outcome().await;
            *slot = None;
            outcome.map_err(native_task_panic)?.map_err(to_py_err)?;
            return Ok(None);
        };
        Python::attach(|py| {
            batch
                .iter()
                .map(|update| envelope_dict(py, update))
                .collect::<PyResult<_>>()
                .map(Some)
        })
    }
}

/// An update's envelope as a dict, with its raw TL when it was asked for.
fn envelope_dict(py: Python<'_>, (envelope, raw): &FetchedUpdate) -> PyResult<Py<PyAny>> {
    let dict = envelope_to_pyobject(py, envelope)?;
    if let Some((raw, users, chats)) = raw {
        dict.set_item("raw", PyBytes::new(py, raw))?;
        let users: Vec<_> = users.iter().map(|u| PyBytes::new(py, u)).collect();
        let chats: Vec<_> = chats.iter().map(|c| PyBytes::new(py, c)).collect();
        dict.set_item("users", users)?;
        dict.set_item("chats", chats)?;
    }
    Ok(dict.into_any().unbind())
}
