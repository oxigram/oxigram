use super::*;

#[pymethods]
impl PyClient {
    /// Tell a user that some of the Telegram Passport data they shared is
    /// wrong (`users.setSecureValueErrors`); they can't share it again until
    /// it is fixed.
    #[pyo3(signature = (user_id, errors: "list[dict[str, Any]]"))]
    async fn set_passport_data_errors(
        &self,
        user_id: i64,
        errors: Arg<Vec<PassportErrorArg>>,
    ) -> PyResult<()> {
        let errors = errors
            .0
            .into_iter()
            .map(PassportErrorArg::into_tl)
            .collect::<PyResult<Vec<_>>>()?;
        self.run(move |ctx| async move {
            let id = ctx.peer_ref(user_id).await?.into();
            ctx.invoke(&tl::functions::users::SetSecureValueErrors { id, errors })
                .await?;
            Ok(())
        })
        .await
    }
}
