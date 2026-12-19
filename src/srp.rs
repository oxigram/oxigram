//! Telegram's two-step verification math (<https://core.telegram.org/api/srp>)
//! for the cloud-password methods: the password hash `x`, the verifier a new
//! password is stored as, and the SRP proof of knowing the current one.
//!
//! The proof itself is grammers' `calculate_2fa`, the code its own login
//! (`check_password`) runs. Around it this module checks what the spec asks a
//! client to check before using the server's numbers: `p` is a 2048-bit safe
//! prime that `g` generates the right subgroup of, and `g_b` (and our own
//! `g_a`) lie in `[2^1984, p - 2^1984]`. Telegram's own prime skips the
//! (slow) primality test, as Telegram's clients do.
//!
//! The Python side (`oxigram.srp`) only moves raw TL objects in and out.

use grammers_crypto::two_factor_auth::{calculate_2fa, check_p_and_g};
use hmac::Hmac;
use num_bigint::BigUint;
use pyo3::prelude::*;
use sha2::{Digest, Sha256, Sha512};

use crate::client::bridge::{err_payload, to_py_err, CoreResult};

/// Every SRP number goes over the wire as 256 big-endian bytes.
const SIZE: usize = 256;

/// Telegram's 2048-bit safe prime, the `p` every `account.Password` carries.
const TELEGRAM_P: [u8; SIZE] = [
    0xc7, 0x1c, 0xae, 0xb9, 0xc6, 0xb1, 0xc9, 0x04, 0x8e, 0x6c, 0x52, 0x2f, 0x70, 0xf1, 0x3f, 0x73,
    0x98, 0x0d, 0x40, 0x23, 0x8e, 0x3e, 0x21, 0xc1, 0x49, 0x34, 0xd0, 0x37, 0x56, 0x3d, 0x93, 0x0f,
    0x48, 0x19, 0x8a, 0x0a, 0xa7, 0xc1, 0x40, 0x58, 0x22, 0x94, 0x93, 0xd2, 0x25, 0x30, 0xf4, 0xdb,
    0xfa, 0x33, 0x6f, 0x6e, 0x0a, 0xc9, 0x25, 0x13, 0x95, 0x43, 0xae, 0xd4, 0x4c, 0xce, 0x7c, 0x37,
    0x20, 0xfd, 0x51, 0xf6, 0x94, 0x58, 0x70, 0x5a, 0xc6, 0x8c, 0xd4, 0xfe, 0x6b, 0x6b, 0x13, 0xab,
    0xdc, 0x97, 0x46, 0x51, 0x29, 0x69, 0x32, 0x84, 0x54, 0xf1, 0x8f, 0xaf, 0x8c, 0x59, 0x5f, 0x64,
    0x24, 0x77, 0xfe, 0x96, 0xbb, 0x2a, 0x94, 0x1d, 0x5b, 0xcd, 0x1d, 0x4a, 0xc8, 0xcc, 0x49, 0x88,
    0x07, 0x08, 0xfa, 0x9b, 0x37, 0x8e, 0x3c, 0x4f, 0x3a, 0x90, 0x60, 0xbe, 0xe6, 0x7c, 0xf9, 0xa4,
    0xa4, 0xa6, 0x95, 0x81, 0x10, 0x51, 0x90, 0x7e, 0x16, 0x27, 0x53, 0xb5, 0x6b, 0x0f, 0x6b, 0x41,
    0x0d, 0xba, 0x74, 0xd8, 0xa8, 0x4b, 0x2a, 0x14, 0xb3, 0x14, 0x4e, 0x0e, 0xf1, 0x28, 0x47, 0x54,
    0xfd, 0x17, 0xed, 0x95, 0x0d, 0x59, 0x65, 0xb4, 0xb9, 0xdd, 0x46, 0x58, 0x2d, 0xb1, 0x17, 0x8d,
    0x16, 0x9c, 0x6b, 0xc4, 0x65, 0xb0, 0xd6, 0xff, 0x9c, 0xa3, 0x92, 0x8f, 0xef, 0x5b, 0x9a, 0xe4,
    0xe4, 0x18, 0xfc, 0x15, 0xe8, 0x3e, 0xbe, 0xa0, 0xf8, 0x7f, 0xa9, 0xff, 0x5e, 0xed, 0x70, 0x05,
    0x0d, 0xed, 0x28, 0x49, 0xf4, 0x7b, 0xf9, 0x59, 0xd9, 0x56, 0x85, 0x0c, 0xe9, 0x29, 0x85, 0x1f,
    0x0d, 0x81, 0x15, 0xf6, 0x35, 0xb1, 0x05, 0xee, 0x2e, 0x4e, 0x15, 0xd0, 0x4b, 0x24, 0x54, 0xbf,
    0x6f, 0x4f, 0xad, 0xf0, 0x34, 0xb1, 0x04, 0x03, 0x11, 0x9c, 0xd8, 0xe3, 0xb9, 0x2f, 0xcc, 0x5b,
];

/// The spec's `PH2(password, salt1, salt2)`: salted SHA-256 rounds around
/// 100 000 PBKDF2-HMAC-SHA512 iterations.
#[pyfunction]
pub fn srp_password_hash(py: Python<'_>, password: &str, salt1: &[u8], salt2: &[u8]) -> Vec<u8> {
    let (password, salt1, salt2) = (password.to_owned(), salt1.to_vec(), salt2.to_vec());
    py.detach(move || password_hash(password.as_bytes(), &salt1, &salt2).to_vec())
}

/// A new password's settings: `salt1` extended with 32 fresh random bytes
/// (as the spec asks) and the verifier `g^x mod p` the password is stored
/// as, after checking the server's `p` and `g`.
#[pyfunction]
pub fn srp_new_password(
    py: Python<'_>,
    password: &str,
    salt1: &[u8],
    salt2: &[u8],
    g: i32,
    p: &[u8],
) -> PyResult<(Vec<u8>, Vec<u8>)> {
    let (password, salt1, salt2, p) = (
        password.to_owned(),
        salt1.to_vec(),
        salt2.to_vec(),
        p.to_vec(),
    );
    py.detach(move || {
        check_group(&p, g)?;
        let mut salt1 = salt1;
        salt1.extend_from_slice(&random_bytes::<32>()?);
        let verifier = verifier(password.as_bytes(), &salt1, &salt2, g, &p);
        Ok((salt1, verifier.to_vec()))
    })
    .map_err(to_py_err)
}

/// The SRP proof `(A, M1)` of knowing `password`, against the server's
/// `p`, `g` and `g_b` (an `account.Password`'s `srp_B`).
#[pyfunction]
pub fn srp_check_password(
    py: Python<'_>,
    password: &str,
    salt1: &[u8],
    salt2: &[u8],
    g: i32,
    p: &[u8],
    g_b: &[u8],
) -> PyResult<(Vec<u8>, Vec<u8>)> {
    let password = password.to_owned();
    let (salt1, salt2, p, g_b) = (salt1.to_vec(), salt2.to_vec(), p.to_vec(), g_b.to_vec());
    py.detach(move || {
        check_group(&p, g)?;
        if !in_safe_range(&g_b, &p) {
            return Err(security_error("the server's g_b is out of range"));
        }
        // A random `a` whose g_a falls outside the safe range (odds about
        // 2^-60) is drawn again, as the spec asks.
        loop {
            let a = random_bytes::<SIZE>()?;
            let (a_pub, m1) = prove(password.as_bytes(), &salt1, &salt2, g, &p, &g_b, &a);
            if in_safe_range(&a_pub, &p) {
                return Ok((a_pub, m1));
            }
        }
    })
    .map_err(to_py_err)
}

fn security_error(message: &str) -> serde_json::Value {
    err_payload("security", format!("two-step verification: {message}"))
}

/// `p` is a 2048-bit safe prime and `g` generates its prime-order subgroup.
fn check_group(p: &[u8], g: i32) -> CoreResult<()> {
    // grammers panics on a `g` outside 2..=7, which the spec never sends.
    let valid = (2..=7).contains(&g) && ((p == TELEGRAM_P && g == 3) || check_p_and_g(p, &g));
    if valid {
        Ok(())
    } else {
        Err(security_error("the server's p and g are not a safe group"))
    }
}

/// `2^(2048-64) <= value <= p - 2^(2048-64)`, the spec's bound for g_a and
/// g_b.
fn in_safe_range(value: &[u8], p: &[u8]) -> bool {
    let value = BigUint::from_bytes_be(value);
    let p = BigUint::from_bytes_be(p);
    let bound = BigUint::from(1u8) << (2048 - 64);
    value >= bound && p >= bound && value <= &p - &bound
}

fn random_bytes<const N: usize>() -> CoreResult<[u8; N]> {
    let mut out = [0u8; N];
    getrandom::fill(&mut out)
        .map_err(|e| err_payload("other", format!("no system randomness: {e}")))?;
    Ok(out)
}

fn sha256(parts: &[&[u8]]) -> [u8; 32] {
    let mut hasher = Sha256::new();
    for part in parts {
        hasher.update(part);
    }
    hasher.finalize().into()
}

fn password_hash(password: &[u8], salt1: &[u8], salt2: &[u8]) -> [u8; 32] {
    // SH(data, salt) := H(salt | data | salt)
    let sh = |data: &[u8], salt: &[u8]| sha256(&[salt, data, salt]);
    let ph1 = sh(&sh(password, salt1), salt2);
    let mut key = [0u8; 64];
    pbkdf2::pbkdf2::<Hmac<Sha512>>(&ph1, salt1, 100_000, &mut key)
        .expect("HMAC takes keys of any length");
    sh(&key, salt2)
}

/// `g^x mod p`, as 256 big-endian bytes.
fn verifier(password: &[u8], salt1: &[u8], salt2: &[u8], g: i32, p: &[u8]) -> [u8; SIZE] {
    let x = BigUint::from_bytes_be(&password_hash(password, salt1, salt2));
    let v = BigUint::from(g as u32).modpow(&x, &BigUint::from_bytes_be(p));
    pad(&v.to_bytes_be())
}

/// The proof `(A, M1)` for the secret `a`.
fn prove(
    password: &[u8],
    salt1: &[u8],
    salt2: &[u8],
    g: i32,
    p: &[u8],
    g_b: &[u8],
    a: &[u8],
) -> (Vec<u8>, Vec<u8>) {
    let (m1, g_a) = calculate_2fa(salt1, salt2, p, &g, g_b.to_vec(), a.to_vec(), password);
    (g_a.to_vec(), m1.to_vec())
}

fn pad(data: &[u8]) -> [u8; SIZE] {
    let mut out = [0u8; SIZE];
    out[SIZE - data.len()..].copy_from_slice(data);
    out
}

#[cfg(test)]
mod tests {
    use super::*;

    fn unhex(text: &str) -> Vec<u8> {
        (0..text.len())
            .step_by(2)
            .map(|i| u8::from_str_radix(&text[i..i + 2], 16).unwrap())
            .collect()
    }

    fn vectors() -> std::collections::HashMap<String, Vec<u8>> {
        include_str!("srp_vectors.txt")
            .lines()
            .filter(|line| !line.starts_with('#'))
            .filter_map(|line| line.split_once(' '))
            .map(|(name, value)| (name.to_string(), unhex(value)))
            .collect()
    }

    #[test]
    fn the_password_hash_matches_the_python_one() {
        let hash = password_hash(b"hunter2", b"salt-one", b"salt-two");
        assert_eq!(hash.to_vec(), vectors()["x"]);
    }

    #[test]
    fn the_verifier_and_proof_match_the_python_ones() {
        let v = vectors();
        let verifier = verifier(b"hunter2", b"salt-one", b"salt-two", 3, &TELEGRAM_P);
        assert_eq!(verifier.to_vec(), v["v"]);
        let (a_pub, m1) = prove(
            b"hunter2",
            b"salt-one",
            b"salt-two",
            3,
            &TELEGRAM_P,
            &v["gb"],
            &v["a"],
        );
        assert_eq!(a_pub, v["A"]);
        assert_eq!(m1, v["M1"]);
    }

    #[test]
    fn telegrams_group_is_accepted_and_others_are_not() {
        assert!(check_group(&TELEGRAM_P, 3).is_ok());
        // g = 2 needs p ≡ 7 (mod 8); Telegram's p is 3.
        assert!(check_group(&TELEGRAM_P, 2).is_err());
        assert!(check_group(&TELEGRAM_P, 9).is_err());
        let mut composite = TELEGRAM_P;
        composite[SIZE - 1] = composite[SIZE - 1].wrapping_add(2);
        assert!(check_group(&composite, 3).is_err());
        assert!(check_group(&TELEGRAM_P[1..], 3).is_err());
    }

    #[test]
    fn g_b_must_lie_in_the_safe_range() {
        assert!(!in_safe_range(&[5], &TELEGRAM_P));
        assert!(!in_safe_range(&TELEGRAM_P, &TELEGRAM_P));
        assert!(in_safe_range(&vectors()["gb"], &TELEGRAM_P));
    }
}
