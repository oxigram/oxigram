//! Ephemeral messages (past Pyrogram 2.0.106): sending one in place of an
//! ordinary send (`ephemeral.sendMessage`), and editing one
//! (`ephemeral.editMessage`).

use grammers_tl_types as tl;
use serde_json::{Value, json};

use crate::client::bridge::{CoreResult, err_payload};
use crate::client::context::Ctx;
use crate::client::messaging::{
    Caption, EphemeralArg, SendOptions, generate_random_id, resolve_mention_entities,
};
use crate::convert::{chat_json_stub, sent_ephemeral_message_json, versioned};

/// The chat and the receiver of an ephemeral message: both resolved when a
/// receiver is named, neither when the message answers a callback query
/// alone (it then goes to the query's chat and user).
async fn ephemeral_target(
    ctx: &Ctx,
    chat_id: i64,
    receiver_user_id: Option<i64>,
) -> CoreResult<(Option<tl::enums::InputPeer>, tl::enums::InputUser)> {
    match receiver_user_id {
        Some(user_id) => Ok((
            Some(ctx.peer_ref(chat_id).await?.into()),
            ctx.peer_ref(user_id).await?.into(),
        )),
        None => Ok((None, tl::enums::InputUser::Empty)),
    }
}

/// Send a message as an ephemeral one that only its receiver (or the user
/// whose callback query it answers) sees, instead of an ordinary send:
/// the text or caption (or the rich message), the media if any, and the
/// markup, reply target and delivery flags of `options` that apply.
/// Returns the sent message.
#[allow(clippy::too_many_arguments)]
pub(crate) async fn send_ephemeral(
    ctx: &Ctx,
    chat_id: i64,
    ephemeral: &EphemeralArg,
    caption: Caption,
    media: Option<tl::enums::InputMedia>,
    reply_markup: Option<tl::enums::ReplyMarkup>,
    rich_message: Option<tl::enums::InputRichMessage>,
    options: &SendOptions,
) -> CoreResult<Value> {
    if options.business().is_some() {
        return Err(err_payload(
            "config",
            "business messages can't be sent as ephemeral messages",
        ));
    }
    if ephemeral.receiver_user_id.is_none() && ephemeral.callback_query_id.is_none() {
        return Err(err_payload(
            "config",
            "an ephemeral message needs a receiver_user_id or a callback_query_id",
        ));
    }
    let (peer, receiver_id) = ephemeral_target(ctx, chat_id, ephemeral.receiver_user_id).await?;
    let reply_to = match peer {
        Some(_) => options.input_reply_to(ctx).await?,
        None => None,
    };
    let entities = resolve_mention_entities(&ctx.session, caption.entities).await;
    let updates = ctx
        .invoke(&tl::functions::ephemeral::SendMessage {
            invert_media: options.invert_media,
            welcome: false,
            anchor: ephemeral.replace_callback_query_message,
            noforwards: options.noforwards,
            peer,
            receiver_id,
            query_id: ephemeral.callback_query_id,
            message: caption.text.clone(),
            entities,
            media,
            reply_markup,
            rich_message,
            random_id: generate_random_id(),
            reply_to,
        })
        .await?;
    ctx.ingest_updates(&updates).await;
    Ok(sent_ephemeral_message_json(&updates).unwrap_or_else(|| {
        // a reply without the message: what was sent, in the chat it went to
        versioned(json!({
            "id": null,
            "ephemeral_message_id": null,
            "chat": chat_json_stub(chat_id, "private"),
            "text": caption.text,
            "outgoing": true,
        }))
    }))
}

/// What an ephemeral message edit changes: its text (or caption) with its
/// entities, its media, its markup, and where the caption goes.
#[derive(Default)]
pub(crate) struct EphemeralEdit {
    pub text: Option<String>,
    pub entities: Vec<tl::enums::MessageEntity>,
    pub media: Option<tl::enums::InputMedia>,
    pub reply_markup: Option<tl::enums::ReplyMarkup>,
    pub invert_media: bool,
    /// The rich message replacing the text (past Pyrogram 2.0.106).
    pub rich_message: Option<tl::enums::InputRichMessage>,
}

/// Edit the ephemeral message `ephemeral_message_id` that `receiver_user_id`
/// received in `chat_id` (`ephemeral.editMessage`). Returns `True`.
pub(crate) async fn edit_ephemeral(
    ctx: &Ctx,
    chat_id: i64,
    receiver_user_id: i64,
    ephemeral_message_id: i32,
    edit: EphemeralEdit,
) -> CoreResult<bool> {
    let (peer, receiver_id) = ephemeral_target(ctx, chat_id, Some(receiver_user_id)).await?;
    let entities = match edit.text {
        Some(_) => resolve_mention_entities(&ctx.session, edit.entities).await,
        None => None,
    };
    let updates = ctx
        .invoke(&tl::functions::ephemeral::EditMessage {
            invert_media: edit.invert_media,
            welcome: false,
            peer,
            receiver_id,
            id: ephemeral_message_id,
            message: edit.text,
            media: edit.media,
            entities,
            reply_markup: edit.reply_markup,
            rich_message: edit.rich_message,
        })
        .await?;
    ctx.ingest_updates(&updates).await;
    Ok(true)
}
