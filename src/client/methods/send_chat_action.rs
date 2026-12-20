use super::*;

/// A lowercased `ChatAction` name as the wire's `SendMessageAction`.
fn chat_action(name: &str) -> Option<tl::enums::SendMessageAction> {
    use tl::enums::SendMessageAction as Action;
    use tl::types as ty;

    Some(match name {
        "typing" => Action::SendMessageTypingAction,
        "upload_photo" => {
            Action::SendMessageUploadPhotoAction(ty::SendMessageUploadPhotoAction { progress: 0 })
        }
        "record_video" => Action::SendMessageRecordVideoAction,
        "upload_video" => {
            Action::SendMessageUploadVideoAction(ty::SendMessageUploadVideoAction { progress: 0 })
        }
        "record_audio" => Action::SendMessageRecordAudioAction,
        "upload_audio" => {
            Action::SendMessageUploadAudioAction(ty::SendMessageUploadAudioAction { progress: 0 })
        }
        "upload_document" => {
            Action::SendMessageUploadDocumentAction(ty::SendMessageUploadDocumentAction {
                progress: 0,
            })
        }
        "find_location" => Action::SendMessageGeoLocationAction,
        "record_video_note" => Action::SendMessageRecordRoundAction,
        "upload_video_note" => {
            Action::SendMessageUploadRoundAction(ty::SendMessageUploadRoundAction { progress: 0 })
        }
        "playing" => Action::SendMessageGamePlayAction,
        "choose_contact" => Action::SendMessageChooseContactAction,
        "speaking" => Action::SpeakingInGroupCallAction,
        "import_history" => {
            Action::SendMessageHistoryImportAction(ty::SendMessageHistoryImportAction {
                progress: 0,
            })
        }
        "choose_sticker" => Action::SendMessageChooseStickerAction,
        "cancel" => Action::SendMessageCancelAction,
        _ => return None,
    })
}

#[pymethods]
impl PyClient {
    /// Broadcast a chat action ("typing", "upload_photo", ...) named by a
    /// `ChatAction`. Returns `True` on success. `business_connection_id`
    /// shows it on behalf of a business account.
    #[pyo3(signature = (chat_id, action, business_connection_id = None))]
    async fn send_chat_action(
        &self,
        chat_id: i64,
        action: String,
        business_connection_id: Option<String>,
    ) -> PyResult<bool> {
        let action_name = action.to_lowercase();
        let wire_action = chat_action(&action_name)
            .ok_or_else(|| config_err(format!("invalid chat action {action_name:?}")))?;

        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;

            let request = tl::functions::messages::SetTyping {
                peer: peer_ref.into(),
                top_msg_id: None,
                action: wire_action,
            };
            ctx.invoke_as(business_connection_id.as_deref(), request)
                .await
        })
        .await
    }
}
