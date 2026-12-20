use super::*;
use crate::client::media::{AlbumItem, GroupItem, group_item_media};

#[pymethods]
impl PyClient {
    /// Send an album. `items` holds one `(media, thumb, meta)` tuple
    /// per member; `meta` is the `InputMedia*` descriptor (`kind` of
    /// photo/video/audio/document, `has_spoiler`, dimensions/duration,
    /// `supports_streaming`, performer/title, `file_name`, `caption`,
    /// `entities`, `start_timestamp`); `covers`, when given, holds each
    /// member's video cover (or `None`), in order, and `live_videos` each
    /// live photo member's video (`kind` `live_photo`, its still photo the
    /// member's media). Returns the sent messages as a list, in order.
    #[pyo3(signature = (chat_id, items, send_options: "dict[str, Any] | None" = None, covers = None, live_videos = None))]
    async fn send_media_group(
        &self,
        chat_id: i64,
        items: Vec<AlbumItem>,
        send_options: Option<Arg<SendOptionsArg>>,
        covers: Option<Vec<Option<Py<PyAny>>>>,
        live_videos: Option<Vec<Option<Py<PyAny>>>>,
    ) -> PyResult<Schema> {
        let options = SendOptions::new(send_options)?;
        // Animations cannot be album members.
        let group_items =
            GroupItem::parse_all(items, covers, live_videos, "send_media_group", |kind| {
                !matches!(kind, MediaKind::Animation)
            })?;

        self.run(move |ctx| async move {
            let peer: tl::enums::InputPeer = ctx.peer_ref(chat_id).await?.into();

            let mut multi_media = Vec::with_capacity(group_items.len());
            for mut item in group_items {
                let (caption, entities) = (
                    std::mem::take(&mut item.caption),
                    std::mem::take(&mut item.entities),
                );
                let media =
                    group_item_media(&ctx, chat_id, &peer, item, options.business()).await?;
                let entities = resolve_mention_entities(&ctx.session, entities).await;
                multi_media.push(tl::enums::InputSingleMedia::Media(
                    tl::types::InputSingleMedia {
                        media,
                        random_id: generate_random_id(),
                        message: caption,
                        entities,
                    },
                ));
            }

            let request = tl::functions::messages::SendMultiMedia {
                silent: options.silent,
                background: false,
                clear_draft: false,
                noforwards: options.noforwards,
                update_stickersets_order: false,
                invert_media: options.invert_media,
                allow_paid_floodskip: options.paid_floodskip,
                peer,
                reply_to: options.input_reply_to(&ctx).await?,
                multi_media,
                schedule_date: options.schedule_date,
                send_as: None,
                quick_reply_shortcut: None,
                effect: options.effect,
                allow_paid_stars: options.paid_stars,
            };
            let updates = ctx.invoke_as(options.business(), request).await?;

            ctx.ingest_updates(&updates).await;
            let (messages, users, chats): (
                Vec<tl::enums::Message>,
                Vec<tl::enums::User>,
                Vec<tl::enums::Chat>,
            ) = match &updates {
                tl::enums::Updates::Updates(u) => (
                    sent_group_messages(&u.updates),
                    u.users.clone(),
                    u.chats.clone(),
                ),
                tl::enums::Updates::Combined(u) => (
                    sent_group_messages(&u.updates),
                    u.users.clone(),
                    u.chats.clone(),
                ),
                _ => (Vec::new(), Vec::new(), Vec::new()),
            };
            let list: Vec<Value> = messages
                .iter()
                .map(|message| {
                    let mut value = raw_message_json(message, &users, &chats);
                    tag_business(&mut value, options.business());
                    value
                })
                .collect();
            Ok(Value::Array(list).into())
        })
        .await
    }
}

/// The new messages of a send echo, in wire order.
fn sent_group_messages(updates: &[tl::enums::Update]) -> Vec<tl::enums::Message> {
    updates
        .iter()
        .filter_map(|update| match update {
            tl::enums::Update::NewMessage(u) => Some(u.message.clone()),
            tl::enums::Update::NewChannelMessage(u) => Some(u.message.clone()),
            tl::enums::Update::NewScheduledMessage(u) => Some(u.message.clone()),
            // sent through a business connection
            tl::enums::Update::BotNewBusinessMessage(u) => Some(u.message.clone()),
            _ => None,
        })
        .collect()
}
