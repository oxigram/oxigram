use super::*;

#[pymethods]
impl PyClient {
    /// Replace the rules of the privacy setting `key` (a `PrivacyKey`
    /// value) and return the new ones as a list of schema `privacy_rule`
    /// (`account.setPrivacy`).
    #[pyo3(signature = (key, rules: "list[dict[str, Any]]"))]
    async fn set_privacy(&self, key: String, rules: Arg<Vec<PrivacyRuleArg>>) -> PyResult<Schema> {
        let key = input_privacy_key(&key).map_err(to_py_err)?;
        let Arg(rules) = rules;
        self.run(move |ctx| async move {
            let mut input = Vec::with_capacity(rules.len());
            for rule in &rules {
                input.push(rule.input(&ctx).await?);
            }
            let rules = ctx
                .invoke(&tl::functions::account::SetPrivacy { key, rules: input })
                .await?;
            let tl::enums::account::PrivacyRules::Rules(reply) = &rules;
            ctx.ingest_wire(reply.users.clone(), reply.chats.clone())
                .await;
            Ok(privacy_rules_json(&rules).into())
        })
        .await
    }
}
