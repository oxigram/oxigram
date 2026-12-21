use super::*;

#[pymethods]
impl PyClient {
    /// What an invite link's hash leads to: the chat's marked id when the
    /// account can see the chat (`{"chat_id"}`), else a preview
    /// (`{"preview": {"title", "type", "members_count", "photo",
    /// "members"}}`).
    #[pyo3(signature = (invite_hash))]
    async fn check_chat_invite(&self, invite_hash: String) -> PyResult<Schema> {
        self.run(move |ctx| async move {
            let chat = match ctx
                .invoke(&tl::functions::messages::CheckChatInvite { hash: invite_hash })
                .await?
            {
                tl::enums::ChatInvite::Invite(invite) => {
                    if let Some(users) = &invite.participants {
                        ctx.ingest_wire(users.clone(), Vec::new()).await;
                    }
                    let chat_type = match (invite.channel, invite.broadcast) {
                        (false, _) => "group",
                        (true, true) => "channel",
                        (true, false) => "supergroup",
                    };
                    let photo = match &invite.photo {
                        tl::enums::Photo::Photo(photo) => photo_json_from_photo(photo, None),
                        tl::enums::Photo::Empty(_) => None,
                    };
                    let members: Option<Vec<Value>> = invite
                        .participants
                        .as_ref()
                        .filter(|users| !users.is_empty())
                        .map(|users| users.iter().map(raw_user_json).collect());
                    return Ok(json!({"preview": {
                        "title": invite.title,
                        "type": chat_type,
                        "members_count": invite.participants_count,
                        "photo": photo,
                        "members": members,
                    }})
                    .into());
                }
                tl::enums::ChatInvite::Already(already) => already.chat,
                tl::enums::ChatInvite::Peek(peek) => peek.chat,
            };
            let peers = ctx.ingest_wire(Vec::new(), vec![chat]).await;
            let chat_id = peers
                .first()
                .and_then(|peer| peer.id().bot_api_dialog_id())
                .ok_or_else(|| err_payload("other", "the invite named no chat"))?;
            Ok(json!({"chat_id": chat_id}).into())
        })
        .await
    }
}
