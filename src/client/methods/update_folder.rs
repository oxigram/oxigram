use super::*;

#[pymethods]
impl PyClient {
    /// Create or replace the folder `folder_id` with `folder` (its title's
    /// `entities` apart), or delete it when `folder` is `None`
    /// (`messages.updateDialogFilter`).
    #[pyo3(signature = (folder_id, folder: "dict[str, Any] | None" = None, entities: "list[dict[str, Any]] | None" = None))]
    async fn update_folder(
        &self,
        folder_id: i32,
        folder: Option<Arg<FolderArg>>,
        entities: Option<Arg<Vec<Entity>>>,
    ) -> PyResult<bool> {
        let entities = tl_entities(entities)?;
        self.run(move |ctx| async move {
            let filter = match folder {
                Some(Arg(folder)) => {
                    let entities = resolve_mention_entities(&ctx.session, entities)
                        .await
                        .unwrap_or_default();
                    Some(folder.into_tl(&ctx, folder_id, entities).await?)
                }
                None => None,
            };
            ctx.invoke(&tl::functions::messages::UpdateDialogFilter {
                id: folder_id,
                filter,
            })
            .await
        })
        .await
    }
}
