use super::*;

#[pymethods]
impl PyClient {
    /// Post a story as the account or a channel it may post in.
    /// `(media, thumb, meta_json)` is the `InputMediaPhoto`/`InputMediaVideo`
    /// descriptor (with its caption), `privacy_json` who may see it, and
    /// `period` how many seconds it stays up. Returns the story as schema
    /// `story` JSON (`None` if the reply carried none).
    #[pyo3(signature = (chat_id, media, thumb, meta_json, privacy_json, period = None, pinned = true, protect_content = false))]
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
    ) -> PyResult<Option<String>> {
        let story = StoryMedia::parse(media, thumb, &meta_json)?;
        let privacy = Privacy::parse(&privacy_json)?;

        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;
            let privacy_rules = privacy.rules(&ctx).await?;
            let caption = story.caption.clone();
            let entities = resolve_mention_entities(&ctx.session, story.entities.clone()).await;
            let media = story.input_media(&ctx.client).await?;
            let updates = ctx
                .invoke_updates(&tl::functions::stories::SendStory {
                    pinned,
                    noforwards: protect_content,
                    fwd_modified: false,
                    peer: peer_ref.into(),
                    media,
                    media_areas: None,
                    caption: (!caption.is_empty()).then_some(caption),
                    entities,
                    privacy_rules,
                    random_id: generate_random_id(),
                    period,
                    fwd_from_id: None,
                    fwd_from_story: None,
                    albums: None,
                    music: None,
                })
                .await?;
            Ok(updates_story_json(&updates).map(|story| story.to_string()))
        })
        .await
    }
}
