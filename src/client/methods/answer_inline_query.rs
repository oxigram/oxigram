use super::*;

#[pymethods]
impl PyClient {
    /// Answer an inline query with result descriptors (see
    /// `inline_results`), their texts and entities already parsed by the
    /// Python layer. The button above the results opens a private chat with
    /// the bot (`switch_pm_text` and `switch_pm_param`) or, past Pyrogram
    /// 2.0.106, a Web App (`switch_webview_text` and `switch_webview_url`).
    #[pyo3(signature = (
        query_id,
        results: "list[dict[str, Any]]",
        cache_time = 300,
        is_gallery = false,
        is_personal = false,
        next_offset = None,
        switch_pm_text = None,
        switch_pm_param = None,
        switch_webview_text = None,
        switch_webview_url = None
    ))]
    #[allow(clippy::too_many_arguments)]
    async fn answer_inline_query(
        &self,
        query_id: i64,
        results: Arg<Vec<InlineResultArg>>,
        cache_time: i32,
        is_gallery: bool,
        is_personal: bool,
        next_offset: Option<String>,
        switch_pm_text: Option<String>,
        switch_pm_param: Option<String>,
        switch_webview_text: Option<String>,
        switch_webview_url: Option<String>,
    ) -> PyResult<()> {
        let Arg(results) = results;
        let specs = results
            .into_iter()
            .map(ResultSpec::new)
            .collect::<PyResult<Vec<_>>>()?;

        self.run(move |ctx| async move {
            let mut results = Vec::with_capacity(specs.len());
            for spec in specs {
                results.push(spec.resolve(&ctx).await?);
            }

            let switch_pm = switch_pm_button(switch_pm_text, switch_pm_param);
            let switch_webview = match (switch_webview_text, switch_webview_url) {
                (Some(text), Some(url)) => Some(tl::enums::InlineBotWebView::View(
                    tl::types::InlineBotWebView { text, url },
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
                switch_webview,
            })
            .await
            .map(|_| ())
        })
        .await
    }
}

/// The "switch to private chat" button: shown whenever it has a text, the
/// start parameter being optional (an empty one opens a plain `/start`).
fn switch_pm_button(
    text: Option<String>,
    start_param: Option<String>,
) -> Option<tl::enums::InlineBotSwitchPm> {
    text.map(|text| {
        tl::enums::InlineBotSwitchPm::Pm(tl::types::InlineBotSwitchPm {
            text,
            start_param: start_param.unwrap_or_default(),
        })
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn switch_pm_button_needs_only_a_text() {
        let Some(tl::enums::InlineBotSwitchPm::Pm(button)) =
            switch_pm_button(Some("Start".into()), None)
        else {
            panic!("no button");
        };
        assert_eq!(
            (button.text.as_str(), button.start_param.as_str()),
            ("Start", "")
        );
        assert!(switch_pm_button(None, Some("ref".into())).is_none());
    }
}
