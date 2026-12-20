use super::*;
use crate::client::bridge::CoreResult;
use crate::client::context::Ctx;

/// One album member as the Python layer passes it: the media, its thumb,
/// and its `InputMedia*` descriptor.
type AlbumItem = (Py<PyAny>, Option<Py<PyAny>>, Arg<InputMediaArg>);

/// One album member, its descriptor parsed out of the `InputMedia*`.
struct GroupItem {
    input: MediaInput,
    video_start: VideoStart,
    thumb: Option<MediaInput>,
    kind: MediaKind,
    fields: MediaFields,
    caption: String,
    entities: Vec<tl::enums::MessageEntity>,
}

/// Resolve one album member to sendable media. Albums need server-side
/// media, so files, bytes and URLs go through `messages.uploadMedia` first;
/// file ids are sent as-is, without a spoiler. A video's cover and start
/// go on the media sent.
async fn group_item_media(
    ctx: &Ctx,
    chat_id: i64,
    peer: &tl::enums::InputPeer,
    item: GroupItem,
    business: Option<&str>,
) -> CoreResult<tl::enums::InputMedia> {
    let GroupItem {
        input,
        video_start,
        thumb,
        kind,
        fields,
        ..
    } = item;
    let client = &ctx.client;
    let spoiler = fields.spoiler;
    let mut media = match input {
        MediaInput::FileId(file_id) => file_id_media(&file_id, kind, false, None)?,
        MediaInput::Url(url) => {
            let external = external_media(kind, url, spoiler, None);
            reupload_reference(client, peer, external, spoiler, business).await?
        }
        MediaInput::Local(payload) => {
            let upload = uploaded_media(client, kind, payload, thumb, fields).await?;
            reupload_reference(client, peer, upload, spoiler, business).await?
        }
    };
    video_start
        .apply(ctx, chat_id, &mut media, business)
        .await?;
    Ok(media)
}

#[pymethods]
impl PyClient {
    /// Send an album. `items` holds one `(media, thumb, meta)` tuple
    /// per member; `meta` is the `InputMedia*` descriptor (`kind` of
    /// photo/video/audio/document, `has_spoiler`, dimensions/duration,
    /// `supports_streaming`, performer/title, `file_name`, `caption`,
    /// `entities`, `start_timestamp`); `covers`, when given, holds each
    /// member's video cover (or `None`), in order. Returns the sent messages
    /// as a list, in order.
    #[pyo3(signature = (chat_id, items, send_options: "dict[str, Any] | None" = None, covers = None))]
    async fn send_media_group(
        &self,
        chat_id: i64,
        items: Vec<AlbumItem>,
        send_options: Option<Arg<SendOptionsArg>>,
        covers: Option<Vec<Option<Py<PyAny>>>>,
    ) -> PyResult<Schema> {
        let options = SendOptions::new(send_options)?;
        let mut covers = covers.unwrap_or_default().into_iter();
        let mut group_items = Vec::with_capacity(items.len());
        for (media, thumb, Arg(meta)) in items {
            let video_start = VideoStart {
                cover: MediaInput::classify_opt(covers.next().flatten(), "cover")?,
                timestamp: meta.start_timestamp,
            };
            // Animations cannot be album members.
            let kind = MediaKind::from_input_media(&meta)
                .filter(|kind| !matches!(kind, MediaKind::Animation))
                .ok_or_else(|| {
                    config_err(format!(
                        "{:?} is not a supported type for send_media_group",
                        meta.kind
                    ))
                })?;
            group_items.push(GroupItem {
                input: MediaInput::classify(&media, kind.kind_string())?,
                video_start,
                thumb: MediaInput::classify_opt(thumb, "thumb")?,
                kind,
                fields: MediaFields::from_descriptor(&meta, kind),
                caption: meta.caption.unwrap_or_default(),
                entities: tl_entities(meta.entities.map(Arg))?,
            });
        }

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
