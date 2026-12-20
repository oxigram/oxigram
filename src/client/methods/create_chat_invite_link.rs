use super::*;

#[pymethods]
impl PyClient {
    /// Create an additional invite link for a chat; with a
    /// `subscription_period` (seconds) and `subscription_price` (Telegram
    /// Stars), a subscription link. Returns it as `chat_invite_link`.
    #[pyo3(signature = (chat_id, name = None, expire_date = None, member_limit = None, creates_join_request = false, subscription_period = None, subscription_price = None))]
    #[allow(clippy::too_many_arguments)]
    async fn create_chat_invite_link(
        &self,
        chat_id: i64,
        name: Option<String>,
        expire_date: Option<i32>,
        member_limit: Option<i32>,
        creates_join_request: bool,
        subscription_period: Option<i32>,
        subscription_price: Option<i64>,
    ) -> PyResult<Schema> {
        let subscription_pricing =
            subscription_period
                .zip(subscription_price)
                .map(|(period, amount)| {
                    tl::enums::StarsSubscriptionPricing::Pricing(
                        tl::types::StarsSubscriptionPricing { period, amount },
                    )
                });
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;
            let invite = ctx
                .invoke(&tl::functions::messages::ExportChatInvite {
                    legacy_revoke_permanent: false,
                    request_needed: creates_join_request,
                    peer: peer_ref.into(),
                    expire_date,
                    usage_limit: member_limit,
                    title: name,
                    subscription_pricing,
                })
                .await?;
            invite_link_json(&invite, None)
                .map(Schema)
                .ok_or_else(|| err_payload("other", "Telegram answered with no invite link"))
        })
        .await
    }
}
