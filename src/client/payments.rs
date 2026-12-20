//! Payments past Pyrogram 2.0.106: the invoice an invoice message or link
//! carries (`inputMediaInvoice`), and the price portions invoices and
//! shipping options share.

use grammers_tl_types as tl;
use serde::Deserialize;

use crate::client::bridge::flag;

/// One price portion (the Bot API's `LabeledPrice`).
#[derive(Deserialize)]
pub(crate) struct LabeledPriceArg {
    label: String,
    amount: i64,
}

impl LabeledPriceArg {
    pub(crate) fn into_tl(self) -> tl::enums::LabeledPrice {
        tl::enums::LabeledPrice::Price(tl::types::LabeledPrice {
            label: self.label,
            amount: self.amount,
        })
    }
}

/// An invoice as the Python layer passes it, with the Bot API's field
/// names (`sendInvoice`, `createInvoiceLink`).
#[derive(Deserialize)]
pub(crate) struct InvoiceArg {
    title: String,
    description: String,
    payload: String,
    currency: String,
    #[serde(default)]
    prices: Vec<LabeledPriceArg>,
    #[serde(default)]
    provider_token: Option<String>,
    #[serde(default)]
    max_tip_amount: Option<i64>,
    #[serde(default)]
    suggested_tip_amounts: Option<Vec<i64>>,
    #[serde(default)]
    start_parameter: Option<String>,
    #[serde(default)]
    provider_data: Option<String>,
    #[serde(default)]
    photo_url: Option<String>,
    #[serde(default)]
    photo_size: Option<i32>,
    #[serde(default)]
    photo_width: Option<i32>,
    #[serde(default)]
    photo_height: Option<i32>,
    #[serde(default, deserialize_with = "flag")]
    need_name: bool,
    #[serde(default, deserialize_with = "flag")]
    need_phone_number: bool,
    #[serde(default, deserialize_with = "flag")]
    need_email: bool,
    #[serde(default, deserialize_with = "flag")]
    need_shipping_address: bool,
    #[serde(default, deserialize_with = "flag")]
    send_phone_number_to_provider: bool,
    #[serde(default, deserialize_with = "flag")]
    send_email_to_provider: bool,
    #[serde(default, deserialize_with = "flag")]
    is_flexible: bool,
    #[serde(default)]
    subscription_period: Option<i32>,
}

/// The JSON Telegram gets when an invoice has no provider data: an empty
/// object, which every provider accepts.
const NO_PROVIDER_DATA: &str = "{}";

/// An invoice's wire parts, shared by `inputMediaInvoice` and the inline
/// `inputBotInlineMessageMediaInvoice`.
struct InvoiceParts {
    title: String,
    description: String,
    photo: Option<tl::enums::InputWebDocument>,
    invoice: tl::enums::Invoice,
    payload: Vec<u8>,
    provider: Option<String>,
    provider_data: tl::enums::DataJson,
    start_param: Option<String>,
}

impl InvoiceArg {
    /// The `inputMediaInvoice` that sends this invoice or exports its
    /// link. An empty provider token (an invoice in Telegram Stars) sends
    /// none.
    pub(crate) fn into_media(self) -> tl::enums::InputMedia {
        let parts = self.into_parts();
        tl::enums::InputMedia::Invoice(Box::new(tl::types::InputMediaInvoice {
            title: parts.title,
            description: parts.description,
            photo: parts.photo,
            invoice: parts.invoice,
            payload: parts.payload,
            provider: parts.provider,
            provider_data: parts.provider_data,
            start_param: parts.start_param,
            extended_media: None,
        }))
    }

    /// The message an inline result with this invoice sends
    /// (`inputBotInlineMessageMediaInvoice`, the Bot API's
    /// `InputInvoiceMessageContent`): an empty provider for Telegram Stars.
    pub(crate) fn into_inline_message(
        self,
        reply_markup: Option<tl::enums::ReplyMarkup>,
    ) -> tl::enums::InputBotInlineMessage {
        let parts = self.into_parts();
        tl::enums::InputBotInlineMessage::MediaInvoice(
            tl::types::InputBotInlineMessageMediaInvoice {
                title: parts.title,
                description: parts.description,
                photo: parts.photo,
                invoice: parts.invoice,
                payload: parts.payload,
                provider: parts.provider.unwrap_or_default(),
                provider_data: parts.provider_data,
                reply_markup,
            },
        )
    }

    fn into_parts(self) -> InvoiceParts {
        let photo = self.photo_url.map(|url| {
            let mut attributes = Vec::new();
            if let (Some(w), Some(h)) = (self.photo_width, self.photo_height) {
                attributes.push(tl::enums::DocumentAttribute::ImageSize(
                    tl::types::DocumentAttributeImageSize { w, h },
                ));
            }
            tl::enums::InputWebDocument::Document(tl::types::InputWebDocument {
                url,
                size: self.photo_size.unwrap_or(0),
                mime_type: "image/jpeg".to_string(),
                attributes,
            })
        });
        let tips = self.max_tip_amount.filter(|&amount| amount > 0);
        let invoice = tl::enums::Invoice::Invoice(tl::types::Invoice {
            test: false,
            name_requested: self.need_name,
            phone_requested: self.need_phone_number,
            email_requested: self.need_email,
            shipping_address_requested: self.need_shipping_address,
            flexible: self.is_flexible,
            phone_to_provider: self.send_phone_number_to_provider,
            email_to_provider: self.send_email_to_provider,
            recurring: false,
            currency: self.currency,
            prices: self
                .prices
                .into_iter()
                .map(LabeledPriceArg::into_tl)
                .collect(),
            max_tip_amount: tips,
            suggested_tip_amounts: tips.map(|_| self.suggested_tip_amounts.unwrap_or_default()),
            terms_url: None,
            subscription_period: self.subscription_period.filter(|&period| period > 0),
        });
        InvoiceParts {
            title: self.title,
            description: self.description,
            photo,
            invoice,
            payload: self.payload.into_bytes(),
            provider: self.provider_token.filter(|token| !token.is_empty()),
            provider_data: tl::enums::DataJson::Json(tl::types::DataJson {
                data: self
                    .provider_data
                    .unwrap_or_else(|| NO_PROVIDER_DATA.to_string()),
            }),
            start_param: self.start_parameter.filter(|param| !param.is_empty()),
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn invoice(value: serde_json::Value) -> tl::types::InputMediaInvoice {
        let arg: InvoiceArg = serde_json::from_value(value).expect("an invoice");
        match arg.into_media() {
            tl::enums::InputMedia::Invoice(invoice) => *invoice,
            _ => panic!("not an invoice"),
        }
    }

    #[test]
    fn a_stars_invoice_sends_no_provider() {
        let media = invoice(serde_json::json!({
            "title": "T",
            "description": "D",
            "payload": "p",
            "currency": "XTR",
            "prices": [{"label": "Item", "amount": 5}],
            "provider_token": "",
            "subscription_period": 2592000,
        }));
        assert_eq!(media.provider, None);
        assert_eq!(media.payload, b"p");
        assert!(media.photo.is_none());
        let tl::enums::DataJson::Json(data) = &media.provider_data;
        assert_eq!(data.data, "{}");
        let tl::enums::Invoice::Invoice(inner) = &media.invoice;
        assert_eq!(inner.currency, "XTR");
        assert_eq!(inner.subscription_period, Some(2592000));
        assert_eq!(inner.max_tip_amount, None);
        assert_eq!(inner.suggested_tip_amounts, None);
    }

    #[test]
    fn a_provider_invoice_carries_its_photo_tips_and_flags() {
        let media = invoice(serde_json::json!({
            "title": "T",
            "description": "D",
            "payload": "p",
            "currency": "USD",
            "prices": [{"label": "Item", "amount": 500}, {"label": "Off", "amount": -50}],
            "provider_token": "tok",
            "max_tip_amount": 300,
            "suggested_tip_amounts": [100, 200],
            "photo_url": "https://a.example/p.jpg",
            "photo_width": 64,
            "photo_height": 32,
            "need_email": true,
            "is_flexible": true,
        }));
        assert_eq!(media.provider.as_deref(), Some("tok"));
        let Some(tl::enums::InputWebDocument::Document(photo)) = &media.photo else {
            panic!("no photo");
        };
        assert_eq!(photo.url, "https://a.example/p.jpg");
        assert!(matches!(
            photo.attributes.as_slice(),
            [tl::enums::DocumentAttribute::ImageSize(size)] if size.w == 64 && size.h == 32
        ));
        let tl::enums::Invoice::Invoice(inner) = &media.invoice;
        assert_eq!(inner.prices.len(), 2);
        assert_eq!(inner.max_tip_amount, Some(300));
        assert_eq!(inner.suggested_tip_amounts, Some(vec![100, 200]));
        assert!(inner.email_requested && inner.flexible && !inner.name_requested);
    }
}
