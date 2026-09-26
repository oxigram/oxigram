//! Pyrogram-faithful command parsing as a native hot path (DESIGN.md §4.2).
//!
//! This module reimplements `filters.command`'s text analysis — the quoting
//! tokenizer, `@bot` suffixing, prefix stripping and case handling — without
//! regular expressions. The semantics it reproduces (and the quirks it keeps)
//! come from Pyrogram 2.0.106:
//!
//! * a command matches when the text starts with a prefix, then one of the
//!   commands, then optionally `@username` (the `@` is optional), then
//!   whitespace or the end of the text;
//! * the first (leftmost) suffix candidate wins, with the regex engine's
//!   backtracking order `@user` → `user` → none;
//! * arguments are split on whitespace, except a token that *starts* with a
//!   quote runs until the first same-kind quote not preceded by a backslash
//!   (a quoted argument cannot span a newline, because `.` never matches one);
//! * every token then has `\"` / `\'` unescaped into plain quotes — a lone
//!   backslash survives.
//!
//! The shared golden corpus `tests/parse_command.jsonl` pins this to the
//! Python reference implementation (`oxigram._fakenative.parse_command`).
//!
//! Divergence from Pyrogram: command names are matched literally here, while
//! Pyrogram splices them into a regex — names containing regex metacharacters
//! raise `re.error` there and simply match literally here.

use pyo3::prelude::*;

/// Python's `\s` for `str` patterns: Unicode whitespace plus `\x1c`–`\x1f`.
fn is_py_ws(c: char) -> bool {
    c.is_whitespace() || matches!(c, '\u{1c}'..='\u{1f}')
}

/// `re.sub(r"\\([\"'])", r"\1", token)`: a backslash directly followed by a
/// quote becomes that quote; every other character (backslashes included) is
/// kept as-is.
fn unescape(token: &str) -> String {
    let mut out = String::with_capacity(token.len());
    let mut chars = token.chars().peekable();
    while let Some(c) = chars.next() {
        if c == '\\' {
            if let Some(&next) = chars.peek() {
                if next == '"' || next == '\'' {
                    out.push(next);
                    chars.next();
                    continue;
                }
            }
        }
        out.push(c);
    }
    out
}

/// The byte index of the closing quote for the one opening at `open`, or
/// `None` when there is none (the regex then falls back to its `\S+` arm).
///
/// A candidate closes only if it is the same quote kind, sits on the same
/// line (`.` never matches `\n`), and is not immediately preceded by a
/// backslash (`(?<!\\)`).
fn find_closing_quote(text: &str, open: usize, quote: u8) -> Option<usize> {
    let bytes = text.as_bytes();
    let mut j = open + 1;
    while j < bytes.len() {
        let b = bytes[j];
        if b == b'\n' {
            return None;
        }
        if b == quote && bytes[j - 1] != b'\\' {
            return Some(j);
        }
        j += 1;
    }
    None
}

/// Split arguments the way Pyrogram's `(["'])(.*?)(?<!\\)\1|(\S+)` finditer
/// does, unescaping each token. Positions inside a whitespace run start no
/// match, so they are simply skipped.
fn tokenize_args(text: &str) -> Vec<String> {
    let mut tokens = Vec::new();
    let mut pos = 0;
    while pos < text.len() {
        let c = match text[pos..].chars().next() {
            Some(c) => c,
            None => break,
        };
        if is_py_ws(c) {
            pos += c.len_utf8();
            continue;
        }
        // A token *starting* with a quote is quoted; an unterminated quote
        // falls back to the plain `\S+` token below.
        if c == '"' || c == '\'' {
            let quote = c as u8;
            if let Some(close) = find_closing_quote(text, pos, quote) {
                tokens.push(unescape(&text[pos + 1..close]));
                pos = close + 1;
                continue;
            }
        }
        let start = pos;
        while let Some(c) = text[pos..].chars().next() {
            if is_py_ws(c) {
                break;
            }
            pos += c.len_utf8();
        }
        tokens.push(unescape(&text[start..pos]));
    }
    tokens
}

/// If `subject` starts with `needle`, the number of subject bytes it covers.
/// Case-insensitive matching folds per character, like Python's `re.IGNORECASE`.
fn match_prefix(subject: &str, needle: &str, ignore_case: bool) -> Option<usize> {
    let mut consumed = 0;
    let mut chars = subject.chars();
    for nc in needle.chars() {
        let sc = chars.next()?;
        let equal = if ignore_case {
            sc.to_lowercase().eq(nc.to_lowercase())
        } else {
            sc == nc
        };
        if !equal {
            return None;
        }
        consumed += sc.len_utf8();
    }
    Some(consumed)
}

/// The bytes of `rest` left after one parsed `@?{username}` suffix.
///
/// `with_user` selects between the alternatives of the group; the caller
/// drives them in the regex engine's backtracking order (see below).
fn match_suffix(rest: &str, at_sign: bool, username: &str, ignore_case: bool) -> Option<usize> {
    let mut consumed = 0;
    if at_sign {
        consumed += match_prefix(rest, "@", ignore_case)?;
    }
    if !username.is_empty() {
        consumed += match_prefix(&rest[consumed..], username, ignore_case)?;
    }
    Some(consumed)
}

/// Parse a Pyrogram command out of `text` (DESIGN.md §4.2).
///
/// Mirrors `filters.command` exactly: `prefixes` and `commands` are tried in
/// the given order; a command matches when the text starts with the prefix,
/// then the command, then the bot `username` — with or without its `@`, or
/// nothing — followed by whitespace or the end of the text. Arguments are
/// then split honoring Pyrogram's quoting rules (quoted runs, escaped quotes
/// and `\"` / `\'` unescaping).
///
/// Returns `(command, args)` on a match — the *registered* command as
/// iterated, not as typed — or `None` when nothing matches.
#[pyfunction]
pub fn parse_command(
    text: &str,
    prefixes: Vec<String>,
    commands: Vec<String>,
    username: &str,
    case_sensitive: bool,
) -> Option<(String, Vec<String>)> {
    parse_command_inner(text, &prefixes, &commands, username, case_sensitive)
}

fn parse_command_inner(
    text: &str,
    prefixes: &[String],
    commands: &[String],
    username: &str,
    case_sensitive: bool,
) -> Option<(String, Vec<String>)> {
    let ignore_case = !case_sensitive;

    for prefix in prefixes {
        let without_prefix = match text.strip_prefix(prefix.as_str()) {
            Some(rest) => rest,
            None => continue,
        };

        for cmd in commands {
            let cmd_len = match match_prefix(without_prefix, cmd, ignore_case) {
                Some(len) => len,
                None => continue,
            };
            let after_cmd = &without_prefix[cmd_len..];

            // The optional `@?{username}` group, tried in the regex
            // engine's backtracking order: "@user", "user", "" (with an
            // empty username the first candidate is a lone "@").
            let alternatives: [(bool, bool); 3] = if username.is_empty() {
                [(true, false), (false, false), (false, false)]
            } else {
                [(true, true), (false, true), (false, false)]
            };

            for (at_sign, with_user) in alternatives {
                let suffix_user = if with_user { username } else { "" };
                let consumed = match match_suffix(after_cmd, at_sign, suffix_user, ignore_case) {
                    Some(consumed) => consumed,
                    None => continue, // this alternative can't even prefix-match
                };

                // Pyrogram's terminator `(?:\s|$)`: the strip pattern's
                // `\s?` then eats exactly one whitespace character.
                let rest = &after_cmd[consumed..];
                let args_source = match rest.chars().next() {
                    None => "",
                    Some(c) if is_py_ws(c) => &rest[c.len_utf8()..],
                    // No terminator: backtrack to the next alternative.
                    Some(_) => continue,
                };
                return Some((cmd.clone(), tokenize_args(args_source)));
            }
        }
    }
    None
}

#[cfg(test)]
mod tests {
    use super::*;

    /// The same corpus pytest cross-checks against the Python reference
    /// (`tests/test_native_parse.py`) — one source of truth for both engines.
    const CORPUS: &str = include_str!("../tests/parse_command.jsonl");

    #[test]
    fn golden_corpus() {
        let mut ran = 0;
        for line in CORPUS.lines() {
            if line.trim().is_empty() {
                continue;
            }
            let case: serde_json::Value = serde_json::from_str(line)
                .unwrap_or_else(|e| panic!("bad corpus line {line:?}: {e}"));
            let label = case["label"].as_str().unwrap_or("?");

            let text = case["text"].as_str().unwrap();
            let prefixes: Vec<String> = case["prefixes"]
                .as_array()
                .expect("prefixes array")
                .iter()
                .map(|v| v.as_str().unwrap().to_string())
                .collect();
            let commands: Vec<String> = case["commands"]
                .as_array()
                .expect("commands array")
                .iter()
                .map(|v| v.as_str().unwrap().to_string())
                .collect();
            let username = case["username"].as_str().unwrap();
            let case_sensitive = case["case_sensitive"].as_bool().unwrap();

            let got = parse_command_inner(text, &prefixes, &commands, username, case_sensitive);

            match case["expected"] {
                serde_json::Value::Null => {
                    assert!(got.is_none(), "{label}: expected no match, got {got:?}");
                }
                ref expected => {
                    let (cmd, args) = got.unwrap_or_else(|| panic!("{label}: expected a match"));
                    assert_eq!(cmd, expected[0].as_str().unwrap(), "{label}: command");
                    let want: Vec<&str> = expected[1]
                        .as_array()
                        .expect("args array")
                        .iter()
                        .map(|v| v.as_str().unwrap())
                        .collect();
                    assert_eq!(args, want, "{label}: args");
                }
            }
            ran += 1;
        }
        assert!(ran >= 30, "corpus looks truncated: {ran} cases");
    }

    #[test]
    fn unescape_keeps_lone_backslashes() {
        assert_eq!(unescape("a\\sb"), "a\\sb");
        assert_eq!(unescape("a\\\"b"), "a\"b");
        assert_eq!(unescape("a\\\\\"b"), "a\\\"b");
        assert_eq!(unescape("trailing\\"), "trailing\\");
    }

    #[test]
    fn unterminated_quote_falls_back_to_plain_token() {
        assert_eq!(tokenize_args("\"abc"), vec!["\"abc"]);
        assert_eq!(tokenize_args("\"a\nb\" c"), vec!["\"a", "b\"", "c"]);
    }
}
