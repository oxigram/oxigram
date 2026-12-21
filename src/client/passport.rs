//! Telegram Passport errors (`users.setSecureValueErrors`): the error
//! argument `set_passport_data_errors` takes, as the Bot API's
//! `PassportElementError*` classes describe it.

use grammers_tl_types as tl;
use pyo3::PyResult;
use serde::Deserialize;

use crate::client::bridge::config_err;
use crate::file_id::b64_urlsafe_decode;

/// One error in a user's Passport data: where it is (`source`), the
/// element's type, the hashes of what is wrong (standard base64), the data
/// field for a `data` error, and the message shown to the user.
#[derive(Deserialize)]
pub(crate) struct PassportErrorArg {
    source: String,
    #[serde(rename = "type")]
    element_type: String,
    #[serde(default)]
    hashes: Vec<String>,
    #[serde(default)]
    field_name: String,
    message: String,
}

/// A Passport element type by its Bot API name.
fn element_type(name: &str) -> PyResult<tl::enums::SecureValueType> {
    use tl::enums::SecureValueType as T;
    Ok(match name {
        "personal_details" => T::PersonalDetails,
        "passport" => T::Passport,
        "driver_license" => T::DriverLicense,
        "identity_card" => T::IdentityCard,
        "internal_passport" => T::InternalPassport,
        "address" => T::Address,
        "utility_bill" => T::UtilityBill,
        "bank_statement" => T::BankStatement,
        "rental_agreement" => T::RentalAgreement,
        "passport_registration" => T::PassportRegistration,
        "temporary_registration" => T::TemporaryRegistration,
        "phone_number" => T::Phone,
        "email" => T::Email,
        _ => {
            return Err(config_err(format!(
                "unknown Passport element type {name:?}"
            )));
        }
    })
}

/// Standard base64, padded or not, as the Bot API gives Passport hashes.
fn b64_std_decode(text: &str) -> PyResult<Vec<u8>> {
    let urlsafe: String = text
        .trim_end_matches('=')
        .chars()
        .map(|c| match c {
            '+' => '-',
            '/' => '_',
            c => c,
        })
        .collect();
    b64_urlsafe_decode(&urlsafe)
        .ok_or_else(|| config_err(format!("invalid base64 Passport hash {text:?}")))
}

impl PassportErrorArg {
    /// The wire error.
    pub(crate) fn into_tl(self) -> PyResult<tl::enums::SecureValueError> {
        use tl::enums::SecureValueError as E;
        let r#type = element_type(&self.element_type)?;
        let text = self.message;
        let mut hashes = self
            .hashes
            .iter()
            .map(|hash| b64_std_decode(hash))
            .collect::<PyResult<Vec<_>>>()?;
        let mut one = || {
            if hashes.len() == 1 {
                Ok(hashes.remove(0))
            } else {
                Err(config_err(format!(
                    "a {:?} Passport error takes one hash",
                    self.source
                )))
            }
        };
        Ok(match self.source.as_str() {
            "data" => E::Data(tl::types::SecureValueErrorData {
                r#type,
                data_hash: one()?,
                field: self.field_name,
                text,
            }),
            "front_side" => E::FrontSide(tl::types::SecureValueErrorFrontSide {
                r#type,
                file_hash: one()?,
                text,
            }),
            "reverse_side" => E::ReverseSide(tl::types::SecureValueErrorReverseSide {
                r#type,
                file_hash: one()?,
                text,
            }),
            "selfie" => E::Selfie(tl::types::SecureValueErrorSelfie {
                r#type,
                file_hash: one()?,
                text,
            }),
            "file" => E::File(tl::types::SecureValueErrorFile {
                r#type,
                file_hash: one()?,
                text,
            }),
            "translation_file" => E::TranslationFile(tl::types::SecureValueErrorTranslationFile {
                r#type,
                file_hash: one()?,
                text,
            }),
            "unspecified" => E::Error(tl::types::SecureValueError {
                r#type,
                hash: one()?,
                text,
            }),
            "files" => E::Files(tl::types::SecureValueErrorFiles {
                r#type,
                file_hash: hashes,
                text,
            }),
            "translation_files" => {
                E::TranslationFiles(tl::types::SecureValueErrorTranslationFiles {
                    r#type,
                    file_hash: hashes,
                    text,
                })
            }
            source => {
                return Err(config_err(format!(
                    "unknown Passport error source {source:?}"
                )));
            }
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;

    fn error(value: serde_json::Value) -> PyResult<tl::enums::SecureValueError> {
        serde_json::from_value::<PassportErrorArg>(value)
            .unwrap()
            .into_tl()
    }

    #[test]
    fn errors_map_onto_their_wire_kind() {
        let data = error(
            json!({"source": "data", "type": "passport", "hashes": ["+/8="],
                                "field_name": "document_no", "message": "Wrong number"}),
        )
        .unwrap();
        let tl::enums::SecureValueError::Data(data) = data else {
            panic!("a data error");
        };
        assert_eq!(data.data_hash, vec![0xfb, 0xff]);
        assert_eq!(data.field, "document_no");
        assert_eq!(data.text, "Wrong number");
        assert!(matches!(data.r#type, tl::enums::SecureValueType::Passport));

        let files = error(json!({"source": "files", "type": "utility_bill",
                                 "hashes": ["AQ==", "Ag"], "message": "Blurry"}))
        .unwrap();
        let tl::enums::SecureValueError::Files(files) = files else {
            panic!("a files error");
        };
        assert_eq!(files.file_hash, vec![vec![1], vec![2]]);

        let unspecified = error(json!({"source": "unspecified", "type": "phone_number",
                                       "hashes": ["AQ=="], "message": "No"}))
        .unwrap();
        assert!(matches!(
            unspecified,
            tl::enums::SecureValueError::Error(tl::types::SecureValueError {
                r#type: tl::enums::SecureValueType::Phone,
                ..
            })
        ));
    }

    #[test]
    fn bad_errors_are_refused() {
        pyo3::Python::initialize();
        let bad = |value| error(value).is_err();
        assert!(bad(
            json!({"source": "selfie", "type": "nope", "hashes": ["AQ=="], "message": "x"})
        ));
        assert!(bad(
            json!({"source": "nope", "type": "passport", "hashes": ["AQ=="], "message": "x"})
        ));
        assert!(bad(
            json!({"source": "selfie", "type": "passport", "hashes": [], "message": "x"})
        ));
        assert!(bad(
            json!({"source": "selfie", "type": "passport", "hashes": ["!"], "message": "x"})
        ));
    }
}
