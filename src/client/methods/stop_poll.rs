use super::*;

#[pymethods]
impl PyClient {
    /// Close a poll (`poll_id` is its id), optionally swapping the
    /// message's inline keyboard. Returns the final poll as `poll`, or
    /// `None` when the reply carries no poll.
    #[pyo3(signature = (chat_id, message_id, poll_id, reply_markup: "dict[str, Any] | None" = None))]
    async fn stop_poll(
        &self,
        chat_id: i64,
        message_id: i32,
        poll_id: i64,
        reply_markup: Option<Arg<ReplyMarkupArg>>,
    ) -> PyResult<Option<Schema>> {
        let reply_markup = tl_reply_markup(reply_markup)?;
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;
            // Only the id and the closed flag matter to Telegram here.
            let poll = tl::types::Poll {
                id: poll_id,
                closed: true,
                public_voters: false,
                multiple_choice: false,
                quiz: false,
                open_answers: false,
                revoting_disabled: false,
                shuffle_answers: false,
                hide_results_until_close: false,
                creator: false,
                subscribers_only: false,
                question: tl::enums::TextWithEntities::Entities(tl::types::TextWithEntities {
                    text: String::new(),
                    entities: Vec::new(),
                }),
                answers: Vec::new(),
                close_period: None,
                close_date: None,
                countries_iso2: None,
                hash: 0,
            };
            let media = tl::enums::InputMedia::Poll(Box::new(tl::types::InputMediaPoll {
                poll: tl::enums::Poll::Poll(poll),
                correct_answers: None,
                attached_media: None,
                solution: None,
                solution_entities: None,
                solution_media: None,
            }));
            let updates = ctx
                .invoke_updates(&tl::functions::messages::EditMessage {
                    no_webpage: false,
                    invert_media: false,
                    peer: peer_ref.into(),
                    id: message_id,
                    message: None,
                    media: Some(media),
                    reply_markup,
                    entities: None,
                    schedule_date: None,
                    schedule_repeat_period: None,
                    quick_reply_shortcut_id: None,
                    rich_message: None,
                })
                .await?;
            Ok(updates_poll_json(&updates).map(Schema))
        })
        .await
    }
}
