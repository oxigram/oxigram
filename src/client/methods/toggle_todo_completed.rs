use super::*;

#[pymethods]
impl PyClient {
    /// Mark tasks of a checklist as done (`completed`) or not done
    /// (`incompleted`), by their ids (`messages.toggleTodoCompleted`).
    #[pyo3(signature = (chat_id, message_id, completed, incompleted))]
    async fn toggle_todo_completed(
        &self,
        chat_id: i64,
        message_id: i32,
        completed: Vec<i32>,
        incompleted: Vec<i32>,
    ) -> PyResult<bool> {
        self.run(move |ctx| async move {
            let peer = ctx.peer_ref(chat_id).await?;
            ctx.invoke_updates(&tl::functions::messages::ToggleTodoCompleted {
                peer: peer.into(),
                msg_id: message_id,
                completed,
                incompleted,
            })
            .await?;
            Ok(true)
        })
        .await
    }
}
