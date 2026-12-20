use super::*;

#[pymethods]
impl PyClient {
    /// Add `star_count` Telegram Stars of paid reaction to a channel post
    /// (`messages.sendPaidReaction`). `anonymous` hides the sender from
    /// the post's top reactors (`False` shows it); `None` keeps the
    /// account's last choice.
    #[pyo3(signature = (chat_id, message_id, star_count, anonymous = None))]
    async fn send_paid_reaction(
        &self,
        chat_id: i64,
        message_id: i32,
        star_count: i32,
        anonymous: Option<bool>,
    ) -> PyResult<bool> {
        self.run(move |ctx| async move {
            let peer = ctx.peer_ref(chat_id).await?.into();
            // The server wants the current unix time in the high 32 bits.
            let now = std::time::SystemTime::now()
                .duration_since(std::time::UNIX_EPOCH)
                .map_or(0, |elapsed| elapsed.as_secs() as i64);
            let random_id = (now << 32) | (generate_random_id() & 0xffff_ffff);
            ctx.invoke_updates(&tl::functions::messages::SendPaidReaction {
                peer,
                msg_id: message_id,
                count: star_count,
                random_id,
                private: anonymous.map(|anonymous| {
                    if anonymous {
                        tl::enums::PaidReactionPrivacy::Anonymous
                    } else {
                        tl::enums::PaidReactionPrivacy::Default
                    }
                }),
            })
            .await?;
            Ok(true)
        })
        .await
    }
}
