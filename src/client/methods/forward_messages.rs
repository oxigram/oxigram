use super::*;

#[pymethods]
impl PyClient {
    /// Forward messages from one chat to another. Returns the forwarded
    /// messages as a list of `message`; `message_thread_id` posts
    /// them in a forum topic. `send_options` carries the send options
    /// Pyrogram's forwards lacked (paid sends, a direct messages topic, a
    /// suggested post, an effect); the delivery flags stay the arguments
    /// before it. `video_start_timestamp` changes where a forwarded video
    /// starts playing. `drop_author` sends copies, without the forward
    /// header (`Client.copy_messages`), and `drop_media_captions` copies
    /// media without their captions.
    #[pyo3(signature = (chat_id, from_chat_id, message_ids, disable_notification = false, schedule_date = None, protect_content = false, message_thread_id = None, send_options: "dict[str, Any] | None" = None, video_start_timestamp = None, drop_author = false, drop_media_captions = false))]
    #[allow(clippy::too_many_arguments)]
    async fn forward_messages(
        &self,
        chat_id: i64,
        from_chat_id: i64,
        message_ids: Vec<i32>,
        disable_notification: bool,
        schedule_date: Option<i32>,
        protect_content: bool,
        message_thread_id: Option<i32>,
        send_options: Option<Arg<SendOptionsArg>>,
        video_start_timestamp: Option<i32>,
        drop_author: bool,
        drop_media_captions: bool,
    ) -> PyResult<Schema> {
        let options = SendOptions::new(send_options)?;
        self.run(move |ctx| async move {
            let to_ref = ctx.peer_ref(chat_id).await?;
            let from_ref = ctx.peer_ref(from_chat_id).await?;
            let random_id = message_ids.iter().map(|_| generate_random_id()).collect();
            let updates = ctx
                .invoke_updates(&tl::functions::messages::ForwardMessages {
                    silent: disable_notification,
                    background: false,
                    with_my_score: false,
                    drop_author,
                    drop_media_captions,
                    noforwards: protect_content,
                    allow_paid_floodskip: options.paid_floodskip,
                    from_ephemeral: false,
                    from_peer: from_ref.into(),
                    id: message_ids,
                    random_id,
                    to_peer: to_ref.into(),
                    // the General topic (1) takes none
                    top_msg_id: message_thread_id.filter(|&id| id != 1),
                    // a direct messages topic, when sent to one
                    reply_to: options.input_reply_to(&ctx).await?,
                    schedule_date,
                    schedule_repeat_period: None,
                    send_as: None,
                    quick_reply_shortcut: None,
                    effect: options.effect,
                    video_timestamp: video_start_timestamp,
                    allow_paid_stars: options.paid_stars,
                    suggested_post: options.suggested_post.clone(),
                })
                .await?;
            Ok(Value::from(new_messages_json(&updates)).into())
        })
        .await
    }
}
