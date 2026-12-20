use super::*;

#[pymethods]
impl PyClient {
    /// A page of the unique gifts upgraded from the regular gift `gift_id`
    /// that are for sale, as schema `gifts_for_resale`
    /// (`payments.getResaleStarGifts`); newest listings first unless sorted
    /// by price or by number.
    #[pyo3(signature = (gift_id, offset = String::new(), limit = 100, sort_by_price = false, sort_by_number = false))]
    async fn get_resale_gifts(
        &self,
        gift_id: i64,
        offset: String,
        limit: i32,
        sort_by_price: bool,
        sort_by_number: bool,
    ) -> PyResult<Schema> {
        self.run(move |ctx| async move {
            let page = ctx
                .invoke(&tl::functions::payments::GetResaleStarGifts {
                    sort_by_price,
                    sort_by_num: sort_by_number,
                    for_craft: false,
                    stars_only: false,
                    ton_only: false,
                    fragment_only: false,
                    attributes_hash: None,
                    gift_id,
                    attributes: None,
                    offset,
                    limit,
                })
                .await?;
            let tl::enums::payments::ResaleStarGifts::Gifts(reply) = &page;
            ctx.ingest_wire(reply.users.clone(), reply.chats.clone())
                .await;
            Ok(resale_gifts_json(&page).into())
        })
        .await
    }
}
