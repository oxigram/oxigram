use super::*;

#[pymethods]
impl PyClient {
    /// Answer an inline query with result descriptors (a JSON array; see
    /// `inline_results`), their texts and entities already parsed by the
    /// Python layer.
    #[pyo3(signature = (
        query_id,
        results_json,
        cache_time = 300,
        is_gallery = false,
        is_personal = false,
        next_offset = None,
        switch_pm_text = None,
        switch_pm_param = None
    ))]
    #[allow(clippy::too_many_arguments)]
    async fn answer_inline_query(
        &self,
        query_id: i64,
        results_json: String,
        cache_time: i32,
        is_gallery: bool,
        is_personal: bool,
        next_offset: Option<String>,
        switch_pm_text: Option<String>,
        switch_pm_param: Option<String>,
    ) -> PyResult<()> {
        let items: Vec<Value> = serde_json::from_str(&results_json)
            .map_err(|e| config_err(format!("invalid inline results: {e}")))?;
        let specs = items
            .into_iter()
            .map(ResultSpec::parse)
            .collect::<PyResult<Vec<_>>>()?;

        self.run(move |ctx| async move {
            let mut results = Vec::with_capacity(specs.len());
            for spec in specs {
                let entities = resolve_mention_entities(&ctx.session, spec.entities).await;
                results.push(inline_result(&spec.item, entities, spec.reply_markup)?);
            }

            let switch_pm = match (switch_pm_text, switch_pm_param) {
                (Some(text), Some(start_param)) => Some(tl::enums::InlineBotSwitchPm::Pm(
                    tl::types::InlineBotSwitchPm { text, start_param },
                )),
                _ => None,
            };

            ctx.invoke(&tl::functions::messages::SetInlineBotResults {
                gallery: is_gallery,
                private: is_personal,
                query_id,
                results,
                cache_time,
                next_offset,
                switch_pm,
                switch_webview: None,
            })
            .await
            .map(|_| ())
        })
        .await
    }
}
