use super::*;
use crate::client::media::{AlbumItem, GroupItem, group_item_media};
use crate::convert::MEDIA_KIND_PAID_MEDIA;

#[pymethods]
impl PyClient {
    /// Send photos and videos that users pay `star_count` Telegram Stars to
    /// see (`inputMediaPaidMedia`). `items` holds one `(media, thumb, meta)`
    /// tuple per photo or video, as `send_media_group` takes them, with the
    /// video covers in `covers` and the live photos' videos in `live_videos`; `caption` and `entities` caption the whole
    /// message, and `payload` comes back with each purchase. Returns the sent
    /// message.
    #[pyo3(signature = (
        chat_id,
        star_count,
        items,
        caption,
        entities: "list[dict[str, Any]] | None" = None,
        payload = None,
        send_options: "dict[str, Any] | None" = None,
        reply_markup: "dict[str, Any] | None" = None,
        covers = None,
        live_videos = None,
    ))]
    #[allow(clippy::too_many_arguments)]
    async fn send_paid_media(
        &self,
        chat_id: i64,
        star_count: i64,
        items: Vec<AlbumItem>,
        caption: String,
        entities: Option<Arg<Vec<Entity>>>,
        payload: Option<String>,
        send_options: Option<Arg<SendOptionsArg>>,
        reply_markup: Option<Arg<ReplyMarkupArg>>,
        covers: Option<Vec<Option<Py<PyAny>>>>,
        live_videos: Option<Vec<Option<Py<PyAny>>>>,
    ) -> PyResult<Schema> {
        let options = SendOptions::new(send_options)?;
        let members =
            GroupItem::parse_all(items, covers, live_videos, "send_paid_media", |kind| {
                matches!(kind, MediaKind::Photo | MediaKind::Video { .. })
            })?;
        let entities = tl_entities(entities)?;
        let reply_markup = tl_reply_markup(reply_markup)?;

        self.run(move |ctx| async move {
            let peer: tl::enums::InputPeer = ctx.peer_ref(chat_id).await?.into();
            let mut extended_media = Vec::with_capacity(members.len());
            for member in members {
                extended_media.push(
                    group_item_media(&ctx, chat_id, &peer, member, options.business()).await?,
                );
            }
            let media = tl::enums::InputMedia::PaidMedia(tl::types::InputMediaPaidMedia {
                stars_amount: star_count,
                extended_media,
                payload: payload.filter(|payload| !payload.is_empty()),
            });
            send_media_and_echo(
                &ctx,
                chat_id,
                media,
                MEDIA_KIND_PAID_MEDIA,
                Caption {
                    text: caption,
                    entities,
                },
                options,
                reply_markup,
            )
            .await
            .map(Schema)
        })
        .await
    }
}
