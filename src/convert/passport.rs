//! Telegram Passport (past Pyrogram 2.0.106): the data a user shares with
//! the bot, as the Bot API's `PassportData`. It stays encrypted: the bot
//! decrypts it with its private key, as the Bot API leaves it to.

use grammers_tl_types as tl;
use serde_json::{Value, json};

use crate::file_id::{
    FILE_TYPE_SECURE, b64_urlsafe_encode, pack_document_file_id, pack_secure_unique_id,
};

/// Standard base64 with padding, the Bot API's encoding for Passport bytes.
pub(crate) fn b64_std_encode(data: &[u8]) -> String {
    let mut text: String = b64_urlsafe_encode(data)
        .chars()
        .map(|c| match c {
            '-' => '+',
            '_' => '/',
            c => c,
        })
        .collect();
    while !text.len().is_multiple_of(4) {
        text.push('=');
    }
    text
}

/// A Passport element type's Bot API name (`EncryptedPassportElement.type`).
pub(crate) fn element_type_name(kind: &tl::enums::SecureValueType) -> &'static str {
    use tl::enums::SecureValueType as T;
    match kind {
        T::PersonalDetails => "personal_details",
        T::Passport => "passport",
        T::DriverLicense => "driver_license",
        T::IdentityCard => "identity_card",
        T::InternalPassport => "internal_passport",
        T::Address => "address",
        T::UtilityBill => "utility_bill",
        T::BankStatement => "bank_statement",
        T::RentalAgreement => "rental_agreement",
        T::PassportRegistration => "passport_registration",
        T::TemporaryRegistration => "temporary_registration",
        T::Phone => "phone_number",
        T::Email => "email",
    }
}

/// A Passport file as schema `passport_file`; `null` for an empty one.
fn passport_file_json(file: &tl::enums::SecureFile) -> Value {
    let tl::enums::SecureFile::File(file) = file else {
        return Value::Null;
    };
    json!({
        "file_id": pack_document_file_id(FILE_TYPE_SECURE, file.id, file.access_hash, file.dc_id, &[]),
        "file_unique_id": pack_secure_unique_id(file.id),
        "file_size": file.size,
        "file_date": file.date,
    })
}

fn passport_files_json(files: Option<&Vec<tl::enums::SecureFile>>) -> Value {
    files.map_or(Value::Null, |files| {
        json!(files.iter().map(passport_file_json).collect::<Vec<_>>())
    })
}

/// One shared element as schema `encrypted_passport_element`.
fn element_json(value: &tl::enums::SecureValue) -> Value {
    let tl::enums::SecureValue::Value(value) = value;
    let data = value.data.as_ref().map(|data| {
        let tl::enums::SecureData::Data(data) = data;
        b64_std_encode(&data.data)
    });
    let (phone_number, email) = match &value.plain_data {
        Some(tl::enums::SecurePlainData::SecurePlainPhone(p)) => (Some(p.phone.as_str()), None),
        Some(tl::enums::SecurePlainData::SecurePlainEmail(e)) => (None, Some(e.email.as_str())),
        None => (None, None),
    };
    json!({
        "type": element_type_name(&value.r#type),
        "data": data,
        "phone_number": phone_number,
        "email": email,
        "files": passport_files_json(value.files.as_ref()),
        "front_side": value.front_side.as_ref().map_or(Value::Null, passport_file_json),
        "reverse_side": value.reverse_side.as_ref().map_or(Value::Null, passport_file_json),
        "selfie": value.selfie.as_ref().map_or(Value::Null, passport_file_json),
        "translation": passport_files_json(value.translation.as_ref()),
        "hash": b64_std_encode(&value.hash),
    })
}

/// The `(service kind, value)` of the data a user shared with the bot.
pub(crate) fn action_fields(action: &tl::enums::MessageAction) -> Option<(&'static str, Value)> {
    let tl::enums::MessageAction::SecureValuesSentMe(action) = action else {
        return None;
    };
    let tl::enums::SecureCredentialsEncrypted::Encrypted(credentials) = &action.credentials;
    Some((
        "passport_data",
        json!({
            "data": action.values.iter().map(element_json).collect::<Vec<_>>(),
            "credentials": {
                "data": b64_std_encode(&credentials.data),
                "hash": b64_std_encode(&credentials.hash),
                "secret": b64_std_encode(&credentials.secret),
            },
        }),
    ))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn standard_base64_pads_and_uses_plus_and_slash() {
        assert_eq!(b64_std_encode(b""), "");
        assert_eq!(b64_std_encode(b"f"), "Zg==");
        assert_eq!(b64_std_encode(b"fo"), "Zm8=");
        assert_eq!(b64_std_encode(&[0xfb, 0xff]), "+/8=");
    }

    fn file(id: i64) -> tl::enums::SecureFile {
        tl::enums::SecureFile::File(tl::types::SecureFile {
            id,
            access_hash: 9,
            size: 1200,
            dc_id: 2,
            date: 1_700_000_000,
            file_hash: vec![1],
            secret: vec![2],
        })
    }

    #[test]
    fn shared_values_become_passport_data() {
        let passport = tl::enums::SecureValue::Value(tl::types::SecureValue {
            r#type: tl::enums::SecureValueType::Passport,
            data: Some(tl::enums::SecureData::Data(tl::types::SecureData {
                data: b"encrypted".to_vec(),
                data_hash: vec![3],
                secret: vec![4],
            })),
            front_side: Some(file(10)),
            reverse_side: None,
            selfie: Some(tl::enums::SecureFile::Empty),
            translation: Some(vec![file(11)]),
            files: None,
            plain_data: None,
            hash: vec![0xfb, 0xff],
        });
        let phone = tl::enums::SecureValue::Value(tl::types::SecureValue {
            r#type: tl::enums::SecureValueType::Phone,
            data: None,
            front_side: None,
            reverse_side: None,
            selfie: None,
            translation: None,
            files: None,
            plain_data: Some(tl::enums::SecurePlainData::SecurePlainPhone(
                tl::types::SecurePlainPhone {
                    phone: "15550100".into(),
                },
            )),
            hash: vec![5],
        });
        let action = tl::enums::MessageAction::SecureValuesSentMe(
            tl::types::MessageActionSecureValuesSentMe {
                values: vec![passport, phone],
                credentials: tl::enums::SecureCredentialsEncrypted::Encrypted(
                    tl::types::SecureCredentialsEncrypted {
                        data: b"cred".to_vec(),
                        hash: b"h".to_vec(),
                        secret: b"s".to_vec(),
                    },
                ),
            },
        );
        let (kind, value) = action_fields(&action).unwrap();
        assert_eq!(kind, "passport_data");
        let passport = &value["data"][0];
        assert_eq!(passport["type"], "passport");
        assert_eq!(passport["data"], b64_std_encode(b"encrypted"));
        assert_eq!(passport["hash"], "+/8=");
        assert_eq!(passport["front_side"]["file_size"], 1200);
        assert_eq!(passport["front_side"]["file_date"], 1_700_000_000);
        assert_eq!(
            passport["front_side"]["file_unique_id"],
            pack_secure_unique_id(10)
        );
        assert!(passport["reverse_side"].is_null());
        assert!(passport["selfie"].is_null());
        assert!(passport["files"].is_null());
        assert_eq!(passport["translation"].as_array().unwrap().len(), 1);
        let file_id = passport["front_side"]["file_id"].as_str().unwrap();
        let decoded = crate::file_id::unpack_download_file_id(file_id).unwrap();
        assert_eq!(
            (decoded.file_type, decoded.id, decoded.access_hash),
            (FILE_TYPE_SECURE, 10, 9)
        );
        let phone = &value["data"][1];
        assert_eq!(phone["type"], "phone_number");
        assert_eq!(phone["phone_number"], "15550100");
        assert!(phone["data"].is_null());
        assert_eq!(value["credentials"]["data"], b64_std_encode(b"cred"));
        assert_eq!(value["credentials"]["secret"], "cw==");

        // the bare notice the user's side gets is not passport data
        let sent =
            tl::enums::MessageAction::SecureValuesSent(tl::types::MessageActionSecureValuesSent {
                types: Vec::new(),
            });
        assert!(action_fields(&sent).is_none());
    }
}
