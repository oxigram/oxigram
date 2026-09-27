//! `PyClient::send_chat_action` — one file per pymethod (see `mod.rs`).

use super::*;

/// A `ChatAction` name (Pyrogram's `action.name.lower()`) as the wire's
/// `SendMessageAction`, Pyrogram's exact mapping — the upload/history
/// actions carry a progress of 0, every other variant takes no argument.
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
    /// Tell the other party something is happening on our side —
    /// `messages.setTyping` with the `SendMessageAction` a `ChatAction`
    /// names, Pyrogram's exact mapping (upload/history actions carry
    /// `progress=0`). Returns `True` on success, Pyrogram's contract.
    async fn send_chat_action(&self, chat_id: i64, action: String) -> PyResult<bool> {
        let action_name = action.to_lowercase();
        let wire_action = chat_action(&action_name)
            .ok_or_else(|| config_err(format!("invalid chat action {action_name:?}")))?;

        let client = self.client.clone();
        let session = Arc::clone(&self.session);
        let cached = self.cached(chat_id);
        let peers_full = Arc::clone(&self.peers_full);

        let handle = runtime().handle().clone();
        let result: CoreResult<bool> = handle
            .spawn(async move {
                let peer_ref = match cached {
                    Some(peer_ref) => peer_ref,
                    None => {
                        let peer =
                            resolve_peer_obj(&client, &session, &peers_full, chat_id).await?;
                        peer_to_ref(&peer, chat_id).await?
                    }
                };

                let result = client
                    .invoke(&tl::functions::messages::SetTyping {
                        peer: peer_ref.into(),
                        top_msg_id: None,
                        action: wire_action,
                    })
                    .await
                    .map_err(|e| invocation_payload(&e))?;
                Ok(result)
            })
            .await
            .map_err(native_task_panic)?;

        result.map_err(to_py_err)
    }
}
