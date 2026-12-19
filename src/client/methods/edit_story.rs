use super::*;

#[pymethods]
impl PyClient {
    /// Edit a story: its media (`(media, thumb, meta_json)` as in
    /// `send_story`), its caption (`caption` with `entities_json`; an
    /// empty one removes it) or who may see it (`privacy_json`). What is
    /// left `None` stays; `areas_json` replaces the clickable areas and
    /// `music_file_id` the audio. Returns the story as schema `story` JSON.
    #[pyo3(signature = (chat_id, story_id, media = None, thumb = None, meta_json = None, caption = None, entities_json = None, privacy_json = None, areas_json = None, music_file_id = None))]
    #[allow(clippy::too_many_arguments)]
    async fn edit_story(
        &self,
        chat_id: i64,
        story_id: i32,
        media: Option<Py<PyAny>>,
        thumb: Option<Py<PyAny>>,
        meta_json: Option<String>,
        caption: Option<String>,
        entities_json: Option<String>,
        privacy_json: Option<String>,
        areas_json: Option<String>,
        music_file_id: Option<String>,
    ) -> PyResult<Option<String>> {
        let areas = Areas::parse(areas_json.as_deref())?;
        let story = match (media, meta_json) {
            (Some(media), Some(meta)) => Some(StoryMedia::parse(media, thumb, &meta)?),
            _ => None,
        };
        let entities = entities_from_json(entities_json.as_deref())?;
        let privacy = privacy_json.as_deref().map(Privacy::parse).transpose()?;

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
            let media_areas = match &areas {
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
            Ok(updates_story_json(&updates).map(|story| story.to_string()))
        })
        .await
    }
}
