use super::*;

#[pymethods]
impl PyClient {
    /// Block a user (or, with `blocked` false, unblock them).
    #[pyo3(signature = (user_id, blocked = true))]
    async fn block_user(&self, user_id: i64, blocked: bool) -> PyResult<bool> {
        self.run(move |ctx| async move {
            let id = ctx.peer_ref(user_id).await?.into();
            if blocked {
                ctx.invoke(&tl::functions::contacts::Block {
                    my_stories_from: false,
                    id,
                })
                .await
            } else {
                ctx.invoke(&tl::functions::contacts::Unblock {
                    my_stories_from: false,
                    id,
                })
                .await
            }
        })
        .await
    }
}
