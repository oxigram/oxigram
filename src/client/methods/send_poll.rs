//! `PyClient::send_poll` — one file per pymethod (see `mod.rs`).

use super::*;

#[pymethods]
impl PyClient {
    /// Send a native poll — `messages.sendMedia` with an `inputMediaPoll`,
    /// the Pyrogram-compatible argument mapping (Pyrogram's senders pass
    /// the flags verbatim; Telegram itself rejects bad option counts and
    /// lengths, which surfaces as the mapped RPC error).
    ///
    /// - `options_json` is the JSON list of answer texts (`["Yes", "No"]`),
    ///   the wire's `Vector<PollAnswer>` (each text a layer-227
    ///   `TextWithEntities`, plain strings in Pyrogram's layer).
    /// - `is_anonymous` inverts into `public_voters`, exactly Pyrogram's
    ///   `public_voters=not is_anonymous`.
    /// - `correct_option_id` is the 0-based option index — layer 227 takes
    ///   it as `Vector<int>` (Pyrogram's layer sent the option bytes).
    /// - `solution`/`solution_entities_json` carry the quiz explanation,
    ///   `open_period` maps to the wire's `close_period`, and a `close_date`
    ///   is a unix timestamp.
    ///
    /// Returns the sent message JSON (schema `message`), poll media
    /// included — via the shared media send core, so the echo's peer lists
    /// are ingested and the message is built from what the wire echoed.
    #[pyo3(signature = (chat_id, question, options_json, is_anonymous = true, quiz = false, allows_multiple_answers = false, correct_option_id = None, solution = None, solution_entities_json = None, open_period = None, close_date = None, is_closed = false, disable_notification = false, schedule_date = None, protect_content = false, reply_to_message_id = None, reply_markup_json = None))]
    #[allow(clippy::too_many_arguments)]
    async fn send_poll(
        &self,
        chat_id: i64,
        question: String,
        options_json: String,
        is_anonymous: bool,
        quiz: bool,
        allows_multiple_answers: bool,
        correct_option_id: Option<i32>,
        solution: Option<String>,
        solution_entities_json: Option<String>,
        open_period: Option<i32>,
        close_date: Option<i32>,
        is_closed: bool,
        disable_notification: bool,
        schedule_date: Option<i32>,
        protect_content: bool,
        reply_to_message_id: Option<i32>,
        reply_markup_json: Option<String>,
    ) -> PyResult<String> {
        // The answer texts, classified while the GIL is held. No client-side
        // count/length checks — Pyrogram passes the options through and
        // Telegram rejects the invalid ones (`POLL_OPTIONS_INVALID` and
        // friends), which surface through the mapped error hierarchy.
        let options: Vec<String> = serde_json::from_str(&options_json)
            .map_err(|e| config_err(format!("invalid poll options: {e}")))?;
        // The explanation's entity list, when the Python layer's parser
        // produced one (the `explanation` argument's parse).
        let solution_entities = entities_from_json(solution_entities_json.as_deref())?;
        // No entities without a solution — the wire ties both to one flag.
        let solution_entities = solution.as_ref().map(|_| solution_entities);

        let client = self.client.clone();
        let session = Arc::clone(&self.session);
        let cached = self.cached(chat_id);
        let reply_markup = raw_reply_markup_from_json(reply_markup_json.as_deref());
        let peers_full = Arc::clone(&self.peers_full);
        let question = question.to_string();
        let solution = solution.clone();

        let handle = runtime().handle().clone();
        let result: CoreResult<(Value, PeerRefs)> = handle
            .spawn(async move {
                // The poll itself, Pyrogram's exact field mapping — the id
                // a random i64 like Pyrogram's `rnd_id()`, the answers
                // numbered `bytes([i])`, the anonymous flag inverted into
                // `public_voters`, the new layer-227 flags all off.
                let poll = tl::types::Poll {
                    id: generate_random_id(),
                    closed: is_closed,
                    public_voters: !is_anonymous,
                    multiple_choice: allows_multiple_answers,
                    quiz,
                    open_answers: false,
                    revoting_disabled: false,
                    shuffle_answers: false,
                    hide_results_until_close: false,
                    creator: false,
                    subscribers_only: false,
                    question: tl::enums::TextWithEntities::Entities(tl::types::TextWithEntities {
                        text: question,
                        entities: Vec::new(),
                    }),
                    answers: options
                        .iter()
                        .enumerate()
                        .map(|(i, text)| {
                            tl::enums::PollAnswer::Answer(tl::types::PollAnswer {
                                text: tl::enums::TextWithEntities::Entities(
                                    tl::types::TextWithEntities {
                                        text: text.clone(),
                                        entities: Vec::new(),
                                    },
                                ),
                                option: vec![i as u8],
                                media: None,
                                added_by: None,
                                date: None,
                            })
                        })
                        .collect(),
                    close_period: open_period,
                    close_date,
                    countries_iso2: None,
                    hash: 0,
                };

                let media = tl::enums::InputMedia::Poll(Box::new(tl::types::InputMediaPoll {
                    poll: tl::enums::Poll::Poll(poll),
                    correct_answers: correct_option_id.map(|id| vec![id]),
                    attached_media: None,
                    solution,
                    solution_entities,
                    solution_media: None,
                }));

                // A poll sends an empty message — no caption path, no
                // entities; the echo carries the poll.
                send_media_and_echo(
                    &client,
                    &session,
                    &peers_full,
                    cached,
                    chat_id,
                    media,
                    "",
                    Vec::new(),
                    SendOptions {
                        silent: disable_notification,
                        schedule_date,
                        noforwards: protect_content,
                    },
                    reply_to_message_id,
                    reply_markup,
                    crate::convert::MEDIA_KIND_POLL,
                )
                .await
            })
            .await
            .map_err(native_task_panic)?;

        let (message, refs) = result.map_err(to_py_err)?;
        self.cache_extend(refs);
        Ok(message.to_string())
    }
}
