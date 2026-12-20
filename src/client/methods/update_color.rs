use super::*;

#[pymethods]
impl PyClient {
    /// Set the account's name color (or with `for_profile` its profile
    /// color) to `color` with the pattern `background_emoji_id`, or reset
    /// it when both are `None` (`account.updateColor`).
    #[pyo3(signature = (color = None, background_emoji_id = None, for_profile = false))]
    async fn update_color(
        &self,
        color: Option<i32>,
        background_emoji_id: Option<i64>,
        for_profile: bool,
    ) -> PyResult<bool> {
        self.run(move |ctx| async move {
            let color = (color.is_some() || background_emoji_id.is_some()).then_some(
                tl::enums::PeerColor::Color(tl::types::PeerColor {
                    color,
                    background_emoji_id,
                }),
            );
            ctx.invoke(&tl::functions::account::UpdateColor { for_profile, color })
                .await
        })
        .await
    }
}
