use super::*;

#[pymethods]
impl PyClient {
    /// `text` with `entities` translated to `to_language_code`, in the
    /// style `tone` when given, as schema `translated_text`
    /// (`messages.translateText`).
    #[pyo3(signature = (text, to_language_code, entities: "list[dict[str, Any]] | None" = None, tone = None))]
    async fn translate_text(
        &self,
        text: String,
        to_language_code: String,
        entities: Option<Arg<Vec<Entity>>>,
        tone: Option<String>,
    ) -> PyResult<Schema> {
        let entities = tl_entities(entities)?;
        self.run(move |ctx| async move {
            let entities = resolve_mention_entities(&ctx.session, entities)
                .await
                .unwrap_or_default();
            let result = ctx
                .invoke(&tl::functions::messages::TranslateText {
                    peer: None,
                    id: None,
                    text: Some(vec![tl::enums::TextWithEntities::Entities(
                        tl::types::TextWithEntities { text, entities },
                    )]),
                    to_lang: to_language_code,
                    tone,
                })
                .await?;
            let texts = translated_texts_json(&result);
            Ok(texts.get(0).cloned().unwrap_or(Value::Null).into())
        })
        .await
    }
}
