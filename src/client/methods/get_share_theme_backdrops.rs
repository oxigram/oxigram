use super::*;

#[pymethods]
impl PyClient {
    /// The backdrops a share theme may use as its background
    /// (`messages.getShareThemeBackdrops`), as schema
    /// `{backdrops: [{id, name, colors}]}`.
    async fn get_share_theme_backdrops(&self) -> PyResult<Schema> {
        self.run(move |ctx| async move {
            let reply = ctx
                .invoke(&tl::functions::messages::GetShareThemeBackdrops { hash: 0 })
                .await?;
            Ok(Schema(share_theme_backdrops_json(&reply)))
        })
        .await
    }
}
