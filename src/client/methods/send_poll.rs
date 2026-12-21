use super::*;
use crate::client::bridge::CoreResult;
use crate::client::media::{AlbumItem, GroupItem};
use crate::client::polls::{PollExtrasArg, PollMediaArg, entity_list};

/// The `option` bytes of the `i`-th answer: an ASCII digit (b"0", b"1", …),
/// as TDLib numbers them. Telegram refuses a quiz whose answers are numbered
/// `bytes([i])`, as Pyrogram did.
fn answer_option(i: usize) -> Vec<u8> {
    vec![b'0' + i as u8]
}

#[pymethods]
impl PyClient {
    /// Send a poll. `options` are the answer texts;
    /// `correct_option_id` is a 0-based option index; `solution` and
    /// `solution_entities` are the quiz explanation; `close_date` is a
    /// unix timestamp. Option counts and lengths are left to Telegram to
    /// validate. `extras` holds what polls carry past Pyrogram 2.0.106:
    /// entities of the question and options, every correct option, the
    /// newer poll settings, a description sent as the message's text, and
    /// the media of the poll, its explanation and its options, whose files
    /// are the `media` items (as `send_media_group` takes them, with
    /// `live_videos` for live photos). Returns the sent message.
    #[pyo3(signature = (chat_id, question, options, is_anonymous = true, quiz = false, allows_multiple_answers = false, correct_option_id = None, solution = None, solution_entities: "list[dict[str, Any]] | None" = None, open_period = None, close_date = None, is_closed = false, send_options: "dict[str, Any] | None" = None, reply_markup: "dict[str, Any] | None" = None, extras: "dict[str, Any] | None" = None, media: "list[tuple[Any, Any | None, dict[str, Any]]] | None" = None, live_videos = None))]
    #[allow(clippy::too_many_arguments)]
    async fn send_poll(
        &self,
        chat_id: i64,
        question: String,
        options: Vec<String>,
        is_anonymous: bool,
        quiz: bool,
        allows_multiple_answers: bool,
        correct_option_id: Option<i32>,
        solution: Option<String>,
        solution_entities: Option<Arg<Vec<Entity>>>,
        open_period: Option<i32>,
        close_date: Option<i32>,
        is_closed: bool,
        send_options: Option<Arg<SendOptionsArg>>,
        reply_markup: Option<Arg<ReplyMarkupArg>>,
        extras: Option<Arg<PollExtrasArg>>,
        media: Option<Vec<AlbumItem>>,
        live_videos: Option<Vec<Option<Py<PyAny>>>>,
    ) -> PyResult<Schema> {
        let mut extras = extras.map(|Arg(extras)| extras).unwrap_or_default();
        let mut files: Vec<_> = GroupItem::parse_all(
            media.unwrap_or_default(),
            None,
            live_videos,
            "send_poll",
            |kind| !matches!(kind, MediaKind::Voice | MediaKind::VideoNote),
        )?
        .into_iter()
        .map(Some)
        .collect();
        let poll_media = extras.media.take();
        let explanation_media = extras.explanation_media.take();
        let option_media = extras.option_media.take().unwrap_or_default();
        let mut question_entities = entity_list(extras.question_entities)?;
        let mut option_entities = extras
            .option_entities
            .unwrap_or_default()
            .into_iter()
            .map(entity_list)
            .collect::<PyResult<Vec<_>>>()?
            .into_iter();
        let mut answers: Vec<_> = options
            .into_iter()
            .map(|text| (text, option_entities.next().unwrap_or_default()))
            .collect();
        let correct_answers = extras
            .correct_option_ids
            .or(correct_option_id.map(|id| vec![id]));
        let caption = Caption {
            entities: entity_list(extras.description_entities)?,
            text: extras.description.unwrap_or_default(),
        };
        let options = SendOptions::new(send_options)?;
        let solution_entities = tl_entities(solution_entities)?;
        // The wire ties the entities to the solution's flag.
        let mut solution_entities = solution.as_ref().map(|_| solution_entities);

        let reply_markup = tl_reply_markup(reply_markup)?;
        let question = question.to_string();
        let solution = solution.clone();

        self.run(move |ctx| async move {
            // Mentions go out with the session's access hashes, as in
            // every other text.
            let session = &ctx.session;
            question_entities = resolve_mentions(session, question_entities).await;
            for (_, entities) in &mut answers {
                *entities = resolve_mentions(session, std::mem::take(entities)).await;
            }
            if let Some(entities) = solution_entities.take() {
                solution_entities = Some(resolve_mentions(session, entities).await);
            }
            let has_media = poll_media.is_some()
                || explanation_media.is_some()
                || option_media.iter().any(Option::is_some);
            let peer: Option<tl::enums::InputPeer> = if has_media {
                Some(ctx.peer_ref(chat_id).await?.into())
            } else {
                None
            };
            let business = options.business().map(str::to_string);
            let mut resolve = async |arg: Option<PollMediaArg>| -> CoreResult<_> {
                match (arg, &peer) {
                    (Some(arg), Some(peer)) => arg
                        .resolve(&ctx, chat_id, peer, &mut files, business.as_deref())
                        .await
                        .map(Some),
                    _ => Ok(None),
                }
            };
            let attached_media = resolve(poll_media).await?;
            let solution_media = resolve(explanation_media).await?;
            let mut answer_media = Vec::with_capacity(answers.len());
            let mut option_media = option_media.into_iter();
            for _ in &answers {
                answer_media.push(resolve(option_media.next().flatten()).await?);
            }
            let with_option_media = answer_media.iter().any(Option::is_some);
            let poll =
                tl::types::Poll {
                    id: generate_random_id(),
                    closed: is_closed,
                    public_voters: !is_anonymous,
                    multiple_choice: allows_multiple_answers,
                    quiz,
                    open_answers: extras.allow_adding_options,
                    revoting_disabled: extras.allows_revoting == Some(false),
                    shuffle_answers: extras.shuffle_options,
                    hide_results_until_close: extras.hide_results_until_closes,
                    creator: false,
                    subscribers_only: extras.members_only,
                    question: tl::enums::TextWithEntities::Entities(tl::types::TextWithEntities {
                        text: question,
                        entities: question_entities,
                    }),
                    answers: answers
                        .into_iter()
                        .zip(answer_media)
                        .enumerate()
                        .map(|(i, ((text, entities), media))| {
                            let text = tl::enums::TextWithEntities::Entities(
                                tl::types::TextWithEntities { text, entities },
                            );
                            if with_option_media {
                                // as TDLib sends options once any has media:
                                // Telegram numbers them
                                tl::enums::PollAnswer::InputPollAnswer(tl::types::InputPollAnswer {
                                    text,
                                    media,
                                })
                            } else {
                                tl::enums::PollAnswer::Answer(tl::types::PollAnswer {
                                    text,
                                    option: answer_option(i),
                                    media: None,
                                    added_by: None,
                                    date: None,
                                })
                            }
                        })
                        .collect(),
                    close_period: open_period,
                    close_date,
                    countries_iso2: extras.country_codes.filter(|codes| !codes.is_empty()),
                    hash: 0,
                };

            let media = tl::enums::InputMedia::Poll(Box::new(tl::types::InputMediaPoll {
                poll: tl::enums::Poll::Poll(poll),
                correct_answers,
                attached_media,
                solution,
                solution_entities,
                solution_media,
            }));

            send_media_and_echo(
                &ctx,
                chat_id,
                media,
                crate::convert::MEDIA_KIND_POLL,
                caption,
                options,
                reply_markup,
            )
            .await
        })
        .await
        .map(Schema)
    }
}

#[cfg(test)]
mod tests {
    use super::answer_option;

    #[test]
    fn answers_are_numbered_with_ascii_digits() {
        assert_eq!(answer_option(0), b"0");
        assert_eq!(answer_option(1), b"1");
        assert_eq!(answer_option(9), b"9");
    }
}
