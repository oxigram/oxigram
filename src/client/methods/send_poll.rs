use super::*;

#[pymethods]
impl PyClient {
    /// Send a poll. `options_json` is the JSON list of answer texts;
    /// `correct_option_id` is a 0-based option index; `solution` and
    /// `solution_entities_json` are the quiz explanation; `close_date` is a
    /// unix timestamp. Option counts and lengths are left to Telegram to
    /// validate. Returns the sent message JSON.
    #[pyo3(signature = (chat_id, question, options_json, is_anonymous = true, quiz = false, allows_multiple_answers = false, correct_option_id = None, solution = None, solution_entities_json = None, open_period = None, close_date = None, is_closed = false, disable_notification = false, schedule_date = None, protect_content = false, reply_to = None, reply_markup_json = None))]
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
        reply_to: Option<String>,
        reply_markup_json: Option<String>,
    ) -> PyResult<String> {
        let reply_to = ReplyTo::from_json(reply_to.as_deref())?;
        let options: Vec<String> = serde_json::from_str(&options_json)
            .map_err(|e| config_err(format!("invalid poll options: {e}")))?;
        let solution_entities = entities_from_json(solution_entities_json.as_deref())?;
        // The wire ties the entities to the solution's flag.
        let solution_entities = solution.as_ref().map(|_| solution_entities);

        let reply_markup = reply_markup_from_json(reply_markup_json.as_deref())?;
        let question = question.to_string();
        let solution = solution.clone();

        self.run(move |ctx| async move {
            // Answers are numbered `bytes([i])`, as Pyrogram does.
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

            send_media_and_echo(
                &ctx,
                chat_id,
                media,
                crate::convert::MEDIA_KIND_POLL,
                Caption::default(),
                SendOptions {
                    silent: disable_notification,
                    schedule_date,
                    noforwards: protect_content,
                    reply_to,
                },
                reply_markup,
            )
            .await
        })
        .await
        .map(|message| message.to_string())
    }
}
