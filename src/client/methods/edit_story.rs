use super::*;

#[pymethods]
impl PyClient {
    /// Edit a story: its media (`(media, thumb, meta)` as in
    /// `send_story`), its caption (`caption` with `entities`; an
    /// empty one removes it) or who may see it (`privacy`). What is
    /// left `None` stays; `areas` replaces the clickable areas and
    /// `music_file_id` the audio. Returns the story as schema `story`.
    #[pyo3(signature = (chat_id, story_id, media = None, thumb = None, meta: "dict[str, Any] | None" = None, caption = None, entities: "list[dict[str, Any]] | None" = None, privacy: "dict[str, Any] | None" = None, areas: "list[dict[str, Any]] | None" = None, music_file_id = None))]
    #[allow(clippy::too_many_arguments)]
    async fn edit_story(
        &self,
        chat_id: i64,
        story_id: i32,
        media: Option<Py<PyAny>>,
        thumb: Option<Py<PyAny>>,
        meta: Option<Arg<InputMediaArg>>,
        caption: Option<String>,
        entities: Option<Arg<Vec<Entity>>>,
        privacy: Option<Arg<Privacy>>,
        areas: Option<Arg<Vec<AreaArg>>>,
        music_file_id: Option<String>,
    ) -> PyResult<Option<Schema>> {
        let areas = Areas::new(areas);
        let story = match (media, meta) {
            (Some(media), Some(Arg(meta))) => Some(StoryMedia::parse(media, thumb, meta)?),
            _ => None,
        };
        let entities = tl_entities(entities)?;
        let privacy = privacy.map(|Arg(privacy)| privacy);

        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;
            let privacy_rules = match &privacy {
                Some(privacy) => Some(privacy.rules(&ctx).await?),
                None => None,
            };
            let media = match story {
                Some(story) => Some(story.input_media(&ctx.client).await?),
                None => None,
            };
            let media_areas = match areas {
                Some(areas) => Some(areas.input(&ctx).await?),
                None => None,
            };
            let music = music_file_id
                .as_deref()
                .map(music_from_file_id)
                .transpose()?;
            // an empty entity list clears the caption's formatting too
            let entities = match &caption {
                Some(_) => Some(
                    resolve_mention_entities(&ctx.session, entities)
                        .await
                        .unwrap_or_default(),
                ),
                None => None,
            };
            let updates = ctx
                .invoke_updates(&tl::functions::stories::EditStory {
                    peer: peer_ref.into(),
                    id: story_id,
                    media,
                    media_areas,
                    caption,
                    entities,
                    privacy_rules,
                    music,
                })
                .await?;
            Ok(updates_story_json(&updates).map(Schema))
        })
        .await
    }
}
