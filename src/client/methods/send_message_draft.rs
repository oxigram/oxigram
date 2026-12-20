use super::*;

#[pymethods]
impl PyClient {
    /// Stream a partial message to a private chat while it is being
    /// generated (`messages.setTyping` with a `sendMessageTextDraftAction`
    /// whose `random_id` is `draft_id`). `can_stop` shows the user a button
    /// to stop the drafts, `keep_on_stop` keeps the draft when it is
    /// pressed. Returns `True` on success.
    #[pyo3(signature = (chat_id, draft_id, text, entities: "list[dict[str, Any]] | None" = None, message_thread_id = None, can_stop = false, keep_on_stop = false))]
    #[allow(clippy::too_many_arguments)]
    async fn send_message_draft(
        &self,
        chat_id: i64,
        draft_id: i64,
        text: String,
        entities: Option<Arg<Vec<Entity>>>,
        message_thread_id: Option<i32>,
        can_stop: bool,
        keep_on_stop: bool,
    ) -> PyResult<bool> {
        let entities = tl_entities(entities)?;
        self.run(move |ctx| async move {
            let peer = ctx.peer_ref(chat_id).await?.into();
            let entities = resolve_mention_entities(&ctx.session, entities)
                .await
                .unwrap_or_default();
            let action = tl::enums::SendMessageAction::SendMessageTextDraftAction(
                tl::types::SendMessageTextDraftAction {
                    can_stop,
                    keep_on_stop,
                    random_id: draft_id,
                    text: tl::enums::TextWithEntities::Entities(tl::types::TextWithEntities {
                        text,
                        entities,
                    }),
                },
            );
            ctx.invoke(&tl::functions::messages::SetTyping {
                peer,
                top_msg_id: message_thread_id,
                action,
            })
            .await
        })
        .await
    }
}
