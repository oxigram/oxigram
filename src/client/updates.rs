//! The update stream slot, and the `UpdatePump` that reads the stream into a
//! queue `next_updates` empties, a batch at a time.

use std::future::{Future, poll_fn};
use std::pin::pin;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Mutex};
use std::task::Poll;

use serde_json::Value;
use tokio::sync::{mpsc, oneshot};
use tokio::task::{JoinError, JoinHandle};

use grammers_client::client::UpdateStream;
use grammers_client::peer::{Peer, PeerMap};
use grammers_client::update::Update;
use grammers_session::updates::State;
use grammers_tl_types as tl;
use grammers_tl_types::Serializable as _;
use pyo3::prelude::*;

use crate::client::PyClient;
use crate::client::bridge::{CoreResult, config_err, invocation_payload};
use crate::client::context::Ctx;
use crate::convert::update_json;
use crate::runtime::runtime;

/// How many updates the pump reads ahead of Python, and so the most one
/// `next_updates` returns.
const MAX_BATCH: usize = 64;

/// How many updates the pump holds back while more are ready. Waking Python
/// costs about as much as handling an update, so the pump wakes it for
/// several at once; the limit keeps the first one from waiting long.
const MAX_HELD: usize = 16;

/// Holds the update stream while the pump reads from it and puts it back in
/// its slot when the pump ends: with an error, a `stop()` or a panic.
struct StreamGuard {
    slot: Arc<Mutex<Option<UpdateStream>>>,
    stream: Option<UpdateStream>,
}

impl Drop for StreamGuard {
    fn drop(&mut self) {
        if let Some(stream) = self.stream.take() {
            *self.slot.lock().unwrap() = Some(stream);
        }
    }
}

/// An update's envelope and, when asked for, its raw TL (update, users,
/// chats).
pub(crate) type FetchedUpdate = (Value, Option<RawUpdate>);
pub(crate) type RawUpdate = (Vec<u8>, Vec<Vec<u8>>, Vec<Vec<u8>>);

/// What the pump reads updates from.
trait Source {
    type Raw;
    type Item;

    /// Wait for the next update.
    fn read(&mut self) -> impl Future<Output = CoreResult<Self::Raw>> + Send;

    /// Turn an update into what the queue carries.
    fn convert(&mut self, raw: Self::Raw) -> impl Future<Output = Self::Item> + Send;
}

/// The client's update stream.
struct StreamSource {
    guard: StreamGuard,
    ctx: Ctx,
    with_raw: Arc<AtomicBool>,
}

impl Source for StreamSource {
    type Raw = (tl::enums::Update, State, PeerMap);
    type Item = FetchedUpdate;

    async fn read(&mut self) -> CoreResult<Self::Raw> {
        // Borrow, never move, the stream so the guard keeps owning it.
        let stream = self.guard.stream.as_mut();
        let stream = stream.expect("the guard carries the stream");
        stream.next_raw().await.map_err(|e| invocation_payload(&e))
    }

    async fn convert(&mut self, (raw, state, peers): Self::Raw) -> FetchedUpdate {
        let with_raw = self.with_raw.load(Ordering::Relaxed);
        fetched_update(&self.ctx, raw, state, peers, with_raw).await
    }
}

/// Move updates from `source` to `queue` until `cancelled` or an error.
///
/// An update is read only once the queue has room for it, so every update
/// read is delivered, and `stop()` never waits for Python. A read is never
/// dropped halfway, except by `stop()`: it may be filling a gap.
async fn pump<S: Source>(
    mut source: S,
    queue: mpsc::Sender<S::Item>,
    mut cancelled: oneshot::Receiver<()>,
) -> CoreResult<()> {
    let mut held: Vec<(mpsc::Permit<'_, S::Item>, S::Item)> = Vec::new();
    let deliver = |held: &mut Vec<(mpsc::Permit<'_, S::Item>, S::Item)>| {
        for (room, item) in held.drain(..) {
            room.send(item);
        }
    };
    loop {
        if held.len() >= MAX_HELD {
            deliver(&mut held);
        }
        // Sent, or the client is gone.
        if !matches!(
            cancelled.try_recv(),
            Err(oneshot::error::TryRecvError::Empty)
        ) {
            deliver(&mut held);
            return Ok(());
        }
        let room = match queue.try_reserve() {
            Ok(room) => room,
            Err(_) => {
                // The held updates take up room too.
                deliver(&mut held);
                tokio::select! {
                    _ = &mut cancelled => return Ok(()),
                    room = queue.reserve() => match room {
                        Ok(room) => room,
                        Err(_) => return Ok(()),
                    },
                }
            }
        };
        let read = {
            let mut read = pin!(source.read());
            let ready = poll_fn(|cx| match read.as_mut().poll(cx) {
                Poll::Ready(read) => Poll::Ready(Some(read)),
                Poll::Pending => Poll::Ready(None),
            });
            match ready.await {
                Some(read) => read,
                None => {
                    // None ready: hand over what there is, and wait on.
                    deliver(&mut held);
                    tokio::select! {
                        _ = &mut cancelled => return Ok(()),
                        read = read => read,
                    }
                }
            }
        };
        match read {
            Ok(raw) => held.push((room, source.convert(raw).await)),
            Err(error) => {
                deliver(&mut held);
                return Err(error);
            }
        }
    }
}

/// The task reading the update stream, and the queue it fills. The task
/// closes the queue when it ends, so everything read before a `stop()` or an
/// error is delivered first.
pub(crate) struct UpdatePump<T> {
    queue: mpsc::Receiver<T>,
    task: JoinHandle<CoreResult<()>>,
}

impl<T> UpdatePump<T> {
    /// Wait for an item, and return it with all the others that are ready.
    /// `None` once the task has ended and the queue is empty. Cancelling the
    /// wait loses nothing: items leave the queue only when it returns them.
    pub(crate) async fn next_batch(&mut self) -> Option<Vec<T>> {
        let mut batch = Vec::new();
        let received = self.queue.recv_many(&mut batch, MAX_BATCH).await;
        (received > 0).then_some(batch)
    }

    /// How the task ended. Call it once `next_batch` has returned `None`.
    pub(crate) async fn outcome(&mut self) -> Result<CoreResult<()>, JoinError> {
        (&mut self.task).await
    }
}

impl PyClient {
    /// Spawn the task that reads the update stream, until `stop()` or an
    /// error. `None` when the client has stopped.
    pub(crate) fn start_pump(&self) -> PyResult<Option<UpdatePump<FetchedUpdate>>> {
        // `stop()` consumes the stream: later calls just report the end.
        if self.stopped.load(Ordering::SeqCst) {
            return Ok(None);
        }
        let stream = self.take_stream("start_updates() must be called before next_updates()")?;
        let (cancel, cancelled) = oneshot::channel();
        {
            let mut slot = self.cancel_slot.lock().unwrap();
            if self.stopped.load(Ordering::SeqCst) {
                self.put_stream(stream);
                return Ok(None);
            }
            *slot = Some(cancel);
        }

        let source = StreamSource {
            guard: StreamGuard {
                slot: Arc::clone(&self.stream),
                stream: Some(stream),
            },
            ctx: self.ctx(),
            with_raw: Arc::clone(&self.with_raw),
        };
        let (sender, queue) = mpsc::channel(MAX_BATCH);
        let task = runtime().handle().spawn(pump(source, sender, cancelled));
        Ok(Some(UpdatePump { queue, task }))
    }

    fn take_stream(&self, context: &str) -> PyResult<UpdateStream> {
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

/// An update off the stream as `next_updates` returns it, its peers cached
/// and recorded in the session.
async fn fetched_update(
    ctx: &Ctx,
    raw: tl::enums::Update,
    state: State,
    peers: PeerMap,
    with_raw: bool,
) -> FetchedUpdate {
    // Cache the peers this update came with.
    let seen: Vec<Peer> = peers.iter().map(|(_, peer)| peer.clone()).collect();
    ctx.remember_peers(&seen).await;
    let (users, chats) = peer_map_lists(&peers);
    ctx.session.record_peers(&users, &chats, &[]);
    let raw_update = with_raw.then(|| {
        (
            raw.to_bytes(),
            users.iter().map(|user| user.to_bytes()).collect(),
            chats.iter().map(|chat| chat.to_bytes()).collect(),
        )
    });
    let update = Update::from_raw(&ctx.client, raw, state, peers);
    if let Update::NewMessage(message) | Update::MessageEdited(message) = &update {
        // Short updates arrive with no peers: cache the chat and sender the
        // message resolved.
        ctx.remember_message_peers(message).await;
    }
    (update_json(&update, &users, &chats), raw_update)
}

/// The raw users and chats an update arrived with, as Pyrogram hands them to
/// raw handlers.
fn peer_map_lists(peers: &PeerMap) -> (Vec<tl::enums::User>, Vec<tl::enums::Chat>) {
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

#[cfg(test)]
mod tests {
    use std::time::Duration;

    use serde_json::json;

    use super::*;

    /// Counts up to `count` without ever waiting, then ends with `error`,
    /// or waits forever.
    struct Counter {
        next: usize,
        count: usize,
        error: Option<Value>,
    }

    impl Source for Counter {
        type Raw = usize;
        type Item = usize;

        async fn read(&mut self) -> CoreResult<usize> {
            if self.next == self.count {
                match self.error.take() {
                    Some(error) => return Err(error),
                    None => std::future::pending().await,
                }
            }
            self.next += 1;
            Ok(self.next - 1)
        }

        async fn convert(&mut self, raw: usize) -> usize {
            raw
        }
    }

    fn start(count: usize, error: Option<Value>) -> (UpdatePump<usize>, oneshot::Sender<()>) {
        let (sender, queue) = mpsc::channel(MAX_BATCH);
        let (cancel, cancelled) = oneshot::channel();
        let source = Counter {
            next: 0,
            count,
            error,
        };
        let task = tokio::spawn(pump(source, sender, cancelled));
        (UpdatePump { queue, task }, cancel)
    }

    async fn drain(pump: &mut UpdatePump<usize>) -> Vec<usize> {
        let mut seen = Vec::new();
        while let Some(batch) = pump.next_batch().await {
            assert!((1..=MAX_BATCH).contains(&batch.len()));
            seen.extend(batch);
        }
        seen
    }

    #[tokio::test]
    async fn updates_read_before_an_error_are_delivered_before_it() {
        let error = json!({"kind": "io", "message": "drop"});
        let count = 3 * MAX_BATCH + 1;
        let (mut pump, _cancel) = start(count, Some(error.clone()));
        assert_eq!(drain(&mut pump).await, (0..count).collect::<Vec<_>>());
        assert_eq!(pump.outcome().await.unwrap(), Err(error));
    }

    #[tokio::test]
    async fn updates_ready_together_arrive_together() {
        let (mut pump, _cancel) = start(5, None);
        assert_eq!(pump.next_batch().await, Some(vec![0, 1, 2, 3, 4]));
    }

    /// A stop ends the pump even while the queue is full, and what was read
    /// still arrives.
    #[tokio::test]
    async fn a_stop_does_not_wait_for_the_queue_to_empty() {
        let (mut pump, cancel) = start(usize::MAX, None);
        while pump.queue.len() < MAX_BATCH {
            tokio::task::yield_now().await;
        }
        cancel.send(()).unwrap();
        let outcome = tokio::time::timeout(Duration::from_secs(5), pump.outcome()).await;
        assert_eq!(outcome.unwrap().unwrap(), Ok(()));
        assert_eq!(drain(&mut pump).await, (0..MAX_BATCH).collect::<Vec<_>>());
    }

    #[tokio::test]
    async fn a_cancelled_wait_loses_no_update() {
        let (sender, queue) = mpsc::channel(MAX_BATCH);
        let task = tokio::spawn(async { Ok(()) });
        let mut pump = UpdatePump { queue, task };
        let wait = tokio::time::timeout(Duration::from_millis(5), pump.next_batch());
        assert!(wait.await.is_err());
        sender.send(1).await.unwrap();
        sender.send(2).await.unwrap();
        assert_eq!(pump.next_batch().await, Some(vec![1, 2]));
    }
}
