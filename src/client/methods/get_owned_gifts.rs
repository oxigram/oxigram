use super::*;

#[pymethods]
impl PyClient {
    /// A page of the gifts a user or chat owns (`payments.getSavedStarGifts`),
    /// as schema `owned_gifts`; `filters` has the Bot API's `exclude_*` and
    /// `sort_by_price` flags. With `business_connection_id` the page is the
    /// business account's, read through the connection, and its gifts carry
    /// their `owned_gift_id` (`chat_id` is then ignored); so do they with
    /// `with_ids` (a user account's own gifts, or a chat's it manages).
    #[pyo3(signature = (chat_id, filters: "dict[str, Any]", offset, limit, business_connection_id = None, with_ids = false))]
    async fn get_owned_gifts(
        &self,
        chat_id: Option<i64>,
        filters: Arg<GiftFilters>,
        offset: String,
        limit: i32,
        business_connection_id: Option<String>,
        with_ids: bool,
    ) -> PyResult<Schema> {
        let Arg(filters) = filters;
        self.run(move |ctx| async move {
            let business = business_connection_id.as_deref();
            let peer_ref = match (business, chat_id) {
                (Some(connection_id), _) => ctx.business_owner(connection_id).await?,
                (None, Some(chat_id)) => ctx.peer_ref(chat_id).await?,
                (None, None) => return Err(err_payload("value", "no chat to read the gifts of")),
            };
            let owner_chat = match peer_ref.id.kind() {
                PeerKind::User => None,
                PeerKind::Chat | PeerKind::Channel => peer_ref.id.bot_api_dialog_id(),
            };
            let page = ctx
                .invoke_as(business, filters.request(peer_ref.into(), offset, limit))
                .await?;
            let tl::enums::payments::SavedStarGifts::Gifts(reply) = &page;
            ctx.ingest_wire(reply.users.clone(), reply.chats.clone())
                .await;
            Ok(owned_gifts_json(&page, owner_chat, business.is_some() || with_ids).into())
        })
        .await
    }
}
