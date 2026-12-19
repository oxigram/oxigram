use super::*;

#[pymethods]
impl PyClient {
    /// Post a story as the account or a channel it may post in.
    /// `(media, thumb, meta_json)` is the `InputMediaPhoto`/`InputMediaVideo`
    /// descriptor (with its caption), `privacy_json` who may see it, and
    /// `period` how many seconds it stays up. Returns the story as schema
    /// `story` JSON (`None` if the reply carried none). `areas_json` lists
    /// its clickable areas, `music_file_id` the audio it plays, `album_ids`
    /// the albums it joins; `forward_from_chat_id` and
    /// `forward_from_story_id` make it a repost (`forward_modified` when
    /// its caption or areas changed).
    #[pyo3(signature = (chat_id, media, thumb, meta_json, privacy_json, period = None, pinned = true, protect_content = false, areas_json = None, music_file_id = None, album_ids = None, forward_from_chat_id = None, forward_from_story_id = None, forward_modified = false))]
    #[allow(clippy::too_many_arguments)]
    async fn send_story(
        &self,
        chat_id: i64,
        media: Py<PyAny>,
        thumb: Option<Py<PyAny>>,
        meta_json: String,
        privacy_json: String,
        period: Option<i32>,
        pinned: bool,
        protect_content: bool,
        areas_json: Option<String>,
        music_file_id: Option<String>,
        album_ids: Option<Vec<i32>>,
        forward_from_chat_id: Option<i64>,
        forward_from_story_id: Option<i32>,
        forward_modified: bool,
    ) -> PyResult<Option<String>> {
        let story = StoryMedia::parse(media, thumb, &meta_json)?;
        let privacy = Privacy::parse(&privacy_json)?;
        let areas = Areas::parse(areas_json.as_deref())?;

        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;
            let privacy_rules = privacy.rules(&ctx).await?;
            let caption = story.caption.clone();
            let entities = resolve_mention_entities(&ctx.session, story.entities.clone()).await;
            let media = story.input_media(&ctx.client).await?;
            let media_areas = match &areas {
                Some(areas) => Some(areas.input(&ctx).await?),
                None => None,
            };
            let music = music_file_id
                .as_deref()
                .map(music_from_file_id)
                .transpose()?;
            let fwd_from_id = match forward_from_chat_id {
                Some(chat_id) => Some(ctx.peer_ref(chat_id).await?.into()),
                None => None,
            };
            let updates = ctx
                .invoke_updates(&tl::functions::stories::SendStory {
                    pinned,
                    noforwards: protect_content,
                    fwd_modified: forward_modified,
                    peer: peer_ref.into(),
                    media,
                    media_areas,
                    caption: (!caption.is_empty()).then_some(caption),
                    entities,
                    privacy_rules,
                    random_id: generate_random_id(),
                    period,
                    fwd_from_id,
                    fwd_from_story: forward_from_story_id,
                    albums: album_ids,
                    music,
                })
                .await?;
            Ok(updates_story_json(&updates).map(|story| story.to_string()))
        })
        .await
    }
}
