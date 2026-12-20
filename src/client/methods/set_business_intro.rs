use super::*;

#[pymethods]
impl PyClient {
    /// Set the start page shown in empty chats with the business: a title,
    /// a text and optionally a sticker (a file_id); with none of them the
    /// intro is removed (`account.updateBusinessIntro`).
    #[pyo3(signature = (title = None, message = None, sticker = None))]
    async fn set_business_intro(
        &self,
        title: Option<String>,
        message: Option<String>,
        sticker: Option<String>,
    ) -> PyResult<bool> {
        let sticker = sticker
            .as_deref()
            .map(sticker_document)
            .transpose()
            .map_err(to_py_err)?;
        let intro = (title.is_some() || message.is_some() || sticker.is_some()).then(|| {
            tl::enums::InputBusinessIntro::Intro(tl::types::InputBusinessIntro {
                title: title.unwrap_or_default(),
                description: message.unwrap_or_default(),
                sticker,
            })
        });
        self.run(move |ctx| async move {
            ctx.invoke(&tl::functions::account::UpdateBusinessIntro { intro })
                .await
        })
        .await
    }
}
