use super::*;
use crate::client::checklists::{ChecklistTaskArg, resolve_task_mentions};

#[pymethods]
impl PyClient {
    /// Add tasks (the Bot API's `InputChecklistTask` fields, their entities
    /// already parsed) to a checklist (`messages.appendTodoList`).
    #[pyo3(signature = (chat_id, message_id, tasks: "list[dict[str, Any]]"))]
    async fn append_todo_list(
        &self,
        chat_id: i64,
        message_id: i32,
        tasks: Arg<Vec<ChecklistTaskArg>>,
    ) -> PyResult<bool> {
        let mut list = tasks
            .0
            .into_iter()
            .map(ChecklistTaskArg::into_tl)
            .collect::<PyResult<Vec<_>>>()?;
        self.run(move |ctx| async move {
            resolve_task_mentions(&ctx.session, &mut list).await;
            let peer = ctx.peer_ref(chat_id).await?;
            ctx.invoke_updates(&tl::functions::messages::AppendTodoList {
                peer: peer.into(),
                msg_id: message_id,
                list,
            })
            .await?;
            Ok(true)
        })
        .await
    }
}
