use super::*;

#[pymethods]
impl PyClient {
    /// Set a channel's or supergroup's name color (or with `for_profile`
    /// its profile color) to `color` with the pattern
    /// `background_emoji_id`, or reset it when both are `None`
    /// (`channels.updateColor`).
    #[pyo3(signature = (chat_id, color = None, background_emoji_id = None, for_profile = false))]
    async fn update_chat_color(
        &self,
        chat_id: i64,
        color: Option<i32>,
        background_emoji_id: Option<i64>,
        for_profile: bool,
    ) -> PyResult<()> {
        self.run(move |ctx| async move {
            let channel = ctx.channel_ref(chat_id).await?;
            ctx.invoke_updates(&tl::functions::channels::UpdateColor {
                for_profile,
                channel: channel.into(),
                color,
                background_emoji_id,
            })
            .await?;
            Ok(())
        })
        .await
    }
}
