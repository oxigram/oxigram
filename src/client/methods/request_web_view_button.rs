use super::*;
use crate::client::markup::ReplyButtonArg;

#[pymethods]
impl PyClient {
    /// Store a reply keyboard button (a `request_users`, `request_chat` or
    /// `request_managed_bot` one) for the user `user_id` to use from a
    /// Mini App (`bots.requestWebViewButton`). Returns the button's id.
    #[pyo3(signature = (user_id, button: "dict[str, Any]"))]
    async fn request_web_view_button(
        &self,
        user_id: i64,
        button: Arg<ReplyButtonArg>,
    ) -> PyResult<String> {
        let button = button.0.into_tl()?;
        self.run(move |ctx| async move {
            let user = ctx.peer_ref(user_id).await?;
            let tl::enums::bots::RequestedButton::Button(requested) = ctx
                .invoke(&tl::functions::bots::RequestWebViewButton {
                    user_id: user.into(),
                    button,
                })
                .await?;
            Ok(requested.webapp_req_id)
        })
        .await
    }
}
