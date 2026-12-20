use super::*;
use crate::client::media::AlbumItem;
use crate::client::rich_messages::{InputRichMessageArg, RichSend};

#[pymethods]
impl PyClient {
    /// Edit a message sent through inline mode, on the DC its id names:
    /// its text (or caption) with `entities`, its media (as in
    /// `edit_message_media`), and its inline keyboard; `invert_media` shows
    /// a caption above the media (or the link preview above the text), and
    /// `web_page` picks a text's link preview (see [`web_page_media`]).
    /// `rich_message` (with the `media` it names, as in
    /// `send_rich_message`) replaces the text with a rich message.
    /// Returns whether Telegram applied the edit.
    #[pyo3(signature = (inline_message_id, text = None, entities: "list[dict[str, Any]] | None" = None, link_preview = true, media = None, media_meta: "dict[str, Any] | None" = None, thumb = None, reply_markup: "dict[str, Any] | None" = None, invert_media = false, web_page: "dict[str, Any] | None" = None, rich_message: "dict[str, Any] | None" = None, rich_media = None))]
    #[allow(clippy::too_many_arguments)]
    async fn edit_inline_message(
        &self,
        inline_message_id: String,
        text: Option<String>,
        entities: Option<Arg<Vec<Entity>>>,
        link_preview: bool,
        media: Option<Py<PyAny>>,
        media_meta: Option<Arg<InputMediaArg>>,
        thumb: Option<Py<PyAny>>,
        reply_markup: Option<Arg<ReplyMarkupArg>>,
        mut invert_media: bool,
        web_page: Option<Arg<WebPageArg>>,
        rich_message: Option<Arg<InputRichMessageArg>>,
        rich_media: Option<Vec<AlbumItem>>,
    ) -> PyResult<bool> {
        let rich = rich_message
            .map(|rich_message| RichSend::new(rich_message, rich_media))
            .transpose()?;
        let id = unpack_inline_message_id(&inline_message_id).ok_or_else(|| {
            config_err(format!("invalid inline_message_id {inline_message_id:?}"))
        })?;
        let entities = tl_entities(entities)?;
        let reply_markup = tl_reply_markup(reply_markup)?;
        let web_page = web_page_media(web_page);
        let media = match (media, media_meta) {
            (Some(media), Some(Arg(meta))) => {
                let kind = MediaKind::from_input_media(&meta).ok_or_else(|| {
                    config_err(format!("unknown InputMedia kind {:?}", meta.kind))
                })?;
                let fields = MediaFields::from_descriptor(&meta, kind);
                invert_media |= meta.show_caption_above_media;
                let input = MediaInput::classify(&media, kind.kind_string())?;
                Some((
                    kind,
                    fields,
                    input,
                    MediaInput::classify_opt(thumb, "thumb")?,
                ))
            }
            _ => None,
        };
        let dc_id = match &id {
            tl::enums::InputBotInlineMessageId::Id(id) => id.dc_id,
            tl::enums::InputBotInlineMessageId::Id64(id) => id.dc_id,
        };

        self.run(move |ctx| async move {
            let rich_message = match rich {
                Some(rich) => Some(rich.input(&ctx, None, None).await?),
                None => None,
            };
            let media = match media {
                Some((kind, fields, input, thumb)) => {
                    let spoiler = fields.spoiler;
                    Some(match input {
                        // Uploads land on the home DC; the edit needs the
                        // stored media they become.
                        MediaInput::Local(payload) => {
                            let upload =
                                uploaded_media(&ctx.client, kind, payload, thumb, fields).await?;
                            let peer = tl::enums::InputPeer::PeerSelf;
                            reupload_reference(&ctx.client, &peer, upload, spoiler, None).await?
                        }
                        MediaInput::Url(url) => external_media(kind, url, spoiler, None),
                        MediaInput::FileId(file_id) => file_id_media(&file_id, kind, false, None)?,
                    })
                }
                None => web_page,
            };
            let entities = match text {
                Some(_) => resolve_mention_entities(&ctx.session, entities).await,
                None => None,
            };
            ctx.client
                .invoke_in_dc(
                    dc_id,
                    &tl::functions::messages::EditInlineBotMessage {
                        no_webpage: !link_preview,
                        invert_media,
                        id,
                        // a rich message replaces the text
                        message: if rich_message.is_some() { None } else { text },
                        media,
                        reply_markup,
                        entities,
                        rich_message,
                    },
                )
                .await
                .map_err(|e| invocation_payload(&e))
        })
        .await
    }
}
