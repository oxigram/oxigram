use super::*;

/// One album member, its descriptor parsed out of the `InputMedia*`.
struct GroupItem {
    input: MediaInput,
    thumb: Option<MediaInput>,
    kind: MediaKind,
    fields: MediaFields,
    caption: String,
    entities: Vec<tl::enums::MessageEntity>,
}

/// Resolve one album member to the media the group references. Files,
/// bytes and URLs all round-trip through `messages.uploadMedia` (the flow
/// that makes albums); file ids re-send statelessly, with no spoiler, as
/// in Pyrogram.
async fn group_item_media(
    client: &Client,
    peer: &tl::enums::InputPeer,
    kind: MediaKind,
    input: MediaInput,
    thumb: Option<MediaInput>,
    fields: MediaFields,
) -> Result<tl::enums::InputMedia, Value> {
    let spoiler = fields.spoiler;
    let upload = match input {
        MediaInput::FileId(file_id) => return file_id_media(&file_id, kind, false, None),
        MediaInput::Url(url) => external_media(kind, url, spoiler, None),
        MediaInput::Local(payload) => uploaded_media(client, kind, payload, thumb, fields).await?,
    };
    reupload_reference(client, peer, upload, spoiler).await
}

#[pymethods]
impl PyClient {
    /// Send an album (Pyrogram's `send_media_group`) through the raw
    /// `messages.sendMultiMedia`, each member carrying its own caption and
    /// entities.
    ///
    /// `items` holds one `(media, thumb, meta_json)` tuple per member;
    /// `meta_json` is the `InputMedia*` descriptor (`kind` of
    /// photo/video/audio/document, `has_spoiler`, dimensions/duration,
    /// `supports_streaming`, performer/title, `file_name`, and the parsed
    /// `caption` + `entities_json`).
    ///
    /// Returns the sent messages as a JSON list (schema `message`, in send
    /// order). Telegram judges member count and lengths; invalid groups
    /// come back as the mapped RPC errors.
    #[pyo3(signature = (chat_id, items, disable_notification = false, schedule_date = None, protect_content = false, reply_to_message_id = None))]
    async fn send_media_group(
        &self,
        chat_id: i64,
        items: Vec<(Py<PyAny>, Option<Py<PyAny>>, String)>,
        disable_notification: bool,
        schedule_date: Option<i32>,
        protect_content: bool,
        reply_to_message_id: Option<i32>,
    ) -> PyResult<String> {
        let mut group_items = Vec::with_capacity(items.len());
        for (media, thumb, meta_json) in items {
            let meta: Value = serde_json::from_str(&meta_json)
                .map_err(|e| config_err(format!("invalid media descriptor: {e}")))?;
            // An animation is no valid album member in Pyrogram either.
            let kind = MediaKind::from_input_media(&meta)
                .filter(|kind| !matches!(kind, MediaKind::Animation))
                .ok_or_else(|| {
                    let name = meta["kind"].as_str().unwrap_or_default();
                    config_err(format!(
                        "{name:?} is not a supported type for send_media_group"
                    ))
                })?;
            group_items.push(GroupItem {
                input: MediaInput::classify(&media, kind.kind_string())?,
                thumb: MediaInput::classify_opt(thumb, "thumb")?,
                kind,
                fields: MediaFields::from_descriptor(&meta, kind),
                caption: meta["caption"].as_str().unwrap_or_default().to_string(),
                entities: entities_from_json(meta["entities_json"].as_str())?,
            });
        }

        self.run(move |ctx| async move {
            let peer: tl::enums::InputPeer = ctx.peer_ref(chat_id).await?.into();

            let mut multi_media = Vec::with_capacity(group_items.len());
            for item in group_items {
                let media = group_item_media(
                    &ctx.client,
                    &peer,
                    item.kind,
                    item.input,
                    item.thumb,
                    item.fields,
                )
                .await?;
                let entities = resolve_mention_entities(&ctx.session, item.entities).await;
                multi_media.push(tl::enums::InputSingleMedia::Media(
                    tl::types::InputSingleMedia {
                        media,
                        random_id: generate_random_id(),
                        message: item.caption,
                        entities,
                    },
                ));
            }

            let updates = ctx
                .client
                .invoke(&tl::functions::messages::SendMultiMedia {
                    silent: disable_notification,
                    background: false,
                    clear_draft: false,
                    noforwards: protect_content,
                    update_stickersets_order: false,
                    invert_media: false,
                    allow_paid_floodskip: false,
                    peer,
                    reply_to: reply_to_message_id.map(input_reply_to),
                    multi_media,
                    schedule_date,
                    send_as: None,
                    quick_reply_shortcut: None,
                    effect: None,
                    allow_paid_stars: None,
                })
                .await
                .map_err(|e| invocation_payload(&e))?;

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
                .map(|message| raw_message_json(message, &users, &chats))
                .collect();
            Ok(Value::Array(list).to_string())
        })
        .await
    }
}

/// The new messages of a send echo, in the order the wire lists them — the
/// other updates riding along are not album members.
fn sent_group_messages(updates: &[tl::enums::Update]) -> Vec<tl::enums::Message> {
    updates
        .iter()
        .filter_map(|update| match update {
            tl::enums::Update::NewMessage(u) => Some(u.message.clone()),
            tl::enums::Update::NewChannelMessage(u) => Some(u.message.clone()),
            tl::enums::Update::NewScheduledMessage(u) => Some(u.message.clone()),
            _ => None,
        })
        .collect()
}
