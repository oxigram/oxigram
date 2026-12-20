use super::*;

#[pymethods]
impl PyClient {
    /// The contacts with a birthday today or in the next days, as a list of
    /// schema `close_birthday_user` (`contacts.getBirthdays`).
    async fn get_birthdays(&self) -> PyResult<Schema> {
        self.run(move |ctx| async move {
            let reply = ctx
                .invoke(&tl::functions::contacts::GetBirthdays {})
                .await?;
            let tl::enums::contacts::ContactBirthdays::Birthdays(birthdays) = &reply;
            ctx.ingest_wire(birthdays.users.clone(), Vec::new()).await;
            Ok(contact_birthdays_json(&reply).into())
        })
        .await
    }
}
