use super::*;

#[pymethods]
impl PyClient {
    /// The rules of the privacy setting `key` (a `PrivacyKey` value) as a
    /// list of schema `privacy_rule` (`account.getPrivacy`).
    async fn get_privacy(&self, key: String) -> PyResult<Schema> {
        let key = input_privacy_key(&key).map_err(to_py_err)?;
        self.run(move |ctx| async move {
            let rules = ctx
                .invoke(&tl::functions::account::GetPrivacy { key })
                .await?;
            let tl::enums::account::PrivacyRules::Rules(reply) = &rules;
            ctx.ingest_wire(reply.users.clone(), reply.chats.clone())
                .await;
            Ok(privacy_rules_json(&rules).into())
        })
        .await
    }
}
