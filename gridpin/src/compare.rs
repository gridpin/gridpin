//! `parse` and `same_address`: how the engine reads an address line, and whether two lines name one place.
//!
//! No new parsing rules live here. `read` reports two things the engine already does: the first reading
//! of the line (the words, postcode and house number of the first parse hypothesis, the same record
//! `batch --diagnose` shows) and where the geocoder ended up (its top answer). The geocoder tries many
//! street/commune boundaries and keeps the one that answers best, so the answer is the reading it chose.
//!
//! `same_address` compares the two top answers. "house" requires the same street, number and commune
//! AND that neither answer is weak: on the published sets that keeps false merges at
//! or below 0.14 % in every country, where unfiltered answers merged up to 1.6 % of different
//! addresses (France). When either line has no answer the level is "unknown", and `text` says how the
//! two readings compare.

use crate::norm::normalize;
use crate::query::{hit_is_weak, query_cascade, Hit, Index};
use serde::Serialize;

#[derive(Serialize, Clone)]
pub struct Reading {
    pub query: String,
    /// words of the first parse hypothesis, normalized: street and commune words not yet split
    pub words: String,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub postcode: Option<u32>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub house_number: Option<u32>,
    /// the geocoder's top answer; `None` when it finds nothing
    pub answer: Option<Hit>,
    /// does the line name the place of the answer (`names_place`)? `None` without an answer
    #[serde(skip_serializing_if = "Option::is_none")]
    pub place: Option<bool>,
}

/// Did the geocoder itself match a town or a postcode of the line? `commune_prefix` is a town whose name on the sheet
/// is longer ("Hannover" of "Hannover, Landeshauptstadt", "Brisbane" of "Brisbane City").
pub fn place_matched(h: &Hit) -> bool {
    h.flags
        .iter()
        .any(|f| matches!(*f, "commune_exact" | "commune_prefix" | "pc_exact"))
}

/// Does `query` write the place the answer is in: the engine matched its town or postcode (`place_matched`), or the
/// line holds the answer's postcode, or a word of its commune that is not a word of its street ("Parnell; Auckland"
/// written with ";" the parser does not split).
pub fn writes_place(query: &str, h: &Hit) -> bool {
    if place_matched(h) {
        return true;
    }
    let line = normalize(query);
    let words: Vec<&str> = line.split_whitespace().collect();
    let street = normalize(&h.street);
    let street: Vec<&str> = street.split_whitespace().collect();
    let postcode = normalize(&h.postcode).replace(' ', "");
    if postcode.len() >= 4
        && (words.contains(&postcode.as_str())
            || words
                .windows(2)
                .any(|w| w[0].len() + w[1].len() == postcode.len() && w.concat() == postcode))
    {
        return true;
    }
    normalize(&h.commune)
        .split_whitespace()
        .any(|w| w.chars().count() >= 3 && words.contains(&w) && !street.contains(&w))
}

/// Does `query` say where the answer is, or did the engine choose one of the places that have such a street?
///
/// Yes when the line writes that place (`writes_place`), or when a part after the street is words that are neither a unit nor a country ("…, Auckland, New Zealand"
/// of a suburb's house), unless the engine found the same street as likely elsewhere (`ambiguous_far`).
pub fn names_place(query: &str, h: &Hit) -> bool {
    if writes_place(query, h) {
        return true;
    }
    if h.flags.contains(&"ambiguous_far") {
        return false;
    }
    let street = normalize(&h.street);
    let street: Vec<&str> = street.split_whitespace().collect();
    let number = normalize(h.housenumber.as_deref().unwrap_or_default());
    let spaced = query
        .replace(" - ", ",")
        .replace(['\u{2013}', '\u{2014}'], ",");
    let parts: Vec<String> = spaced.split([',', ';', '\n']).map(normalize).collect();
    let of_street = |part: &String| {
        part.split_whitespace()
            .any(|w| street.contains(&w) || w == number)
    };
    let Some(last) = parts.iter().rposition(of_street) else {
        return false;
    };
    parts[last + 1..].iter().any(|part| {
        !part.split_whitespace().any(crate::extras::is_unit_word)
            && crate::country_names::code_of(part).is_none()
            && part
                .split_whitespace()
                .any(|w| w.chars().count() >= 3 && w.chars().all(char::is_alphabetic))
    })
}

/// The suffix written right after house number `number` in the line: a letter glued to it ("6B", "1a") or a word of
/// the suffix set glued or spaced ("14ter", "14 bis"); empty when the line writes the number bare. A lone letter after
/// a space is taken only when `number`, as the sheet answered it, carries that letter ("Chemin 1 a" answered "1a"): in
/// "100 N Holliday St" it is a direction. Two lines whose answers share a number but not this
/// suffix name two doors: the sheet without "14ter" answers house 14, and "14ter place Gambetta" and "14 place Gambetta"
/// were one house (29.11.2026, check of `dedupe --lenient`, Bordeaux).
pub fn written_suffix(query: &str, number: &str) -> String {
    const WORDS: [&str; 5] = ["bis", "ter", "quater", "quinquies", "sexies"];
    let digits: String = number.chars().take_while(char::is_ascii_digit).collect();
    if digits.is_empty() {
        return String::new();
    }
    let line = query.to_lowercase();
    let mut from = 0;
    while let Some(at) = line[from..].find(&digits).map(|i| i + from) {
        let end = at + digits.len();
        from = end;
        let before_digit = line[..at]
            .chars()
            .next_back()
            .is_some_and(|c| c.is_ascii_digit());
        let after = &line[end..];
        if before_digit || after.starts_with(|c: char| c.is_ascii_digit()) {
            continue;
        }
        let glued: String = after.chars().take_while(|c| c.is_alphabetic()).collect();
        if glued.chars().count() == 1 || WORDS.contains(&glued.as_str()) {
            return glued;
        }
        if !glued.is_empty() {
            return String::new();
        }
        let spaced: String = after
            .trim_start_matches([' ', '-'])
            .chars()
            .take_while(|c| c.is_alphabetic())
            .collect();
        // "1 a" and "1a" were two doors: none of 60 right pairs of Switzerland so written was one house (23.12.2026)
        let own: String = number[digits.len()..]
            .to_lowercase()
            .chars()
            .take_while(|c| c.is_alphabetic())
            .collect();
        let letter = spaced.chars().count() == 1 && spaced == own;
        return if letter || WORDS.contains(&spaced.as_str()) {
            spaced
        } else {
            String::new()
        };
    }
    String::new()
}

/// The suffix the line writes after its own house number: the number the parse read ("4B" when the nearest door
/// answers "2k"; "277b" when the answer took "1ere" for a number), the answer's when the parse read none.
fn suffix_of(r: &Reading, h: &Hit) -> String {
    // a line that opens with its postal code is read with the code as the house ("1040 Echallens, Chemin 1a")
    let read = r.house_number.map(|n| n.to_string());
    let read = read.filter(|n| *n != h.postcode);
    let answered = h.housenumber.clone().filter(|number| {
        let digits = number.trim_end_matches(|c: char| !c.is_ascii_digit());
        read.as_deref().is_none_or(|n| n == digits)
    });
    let number = answered.or(read).unwrap_or_default();
    written_suffix(&r.query, &number)
}

/// On a sheet whose postal places are small and exact the line names another place than the answer's, and no code of it:
/// "Chemin des Baumettes 2.1, 1072 Forel (Lavaux)" was the house of Prilly (Switzerland, 23.12.2026: 12 of 240 pairs).
fn elsewhere(addr: &Index, query: &str, h: &Hit) -> bool {
    !h.flags.contains(&"pc_exact")
        && crate::query::line_names_place_of(addr, query, h) == Some(false)
}

/// One reading per line: the first hypothesis and the top answer of the address cascade.
pub fn read(addr: &Index, poi: Option<&Index>, query: &str) -> Reading {
    let scope = crate::diagnosis::Scope::new();
    let answer = query_cascade(addr, poi, query, 1).into_iter().next();
    let trace = scope.finish(usize::from(answer.is_some()));
    let first = &trace["parsed"]["examples"][0];
    let words = first["street_or_rest"]
        .as_str()
        .map(normalize)
        .unwrap_or_else(|| normalize(query));
    Reading {
        query: query.to_string(),
        words,
        postcode: first["postcode"]
            .as_u64()
            .and_then(|v| u32::try_from(v).ok()),
        house_number: first["house_number"]
            .as_u64()
            .and_then(|v| u32::try_from(v).ok()),
        place: answer
            .as_ref()
            .map(|h| addr.one_commune() || (names_place(query, h) && !elsewhere(addr, query, h))),
        answer,
    }
}

#[derive(Serialize)]
pub struct Same {
    /// house | street | commune | different | unknown
    pub level: &'static str,
    pub reason: String,
    /// only when a line has no answer or names no place: same_text | different_number | different_text
    #[serde(skip_serializing_if = "Option::is_none")]
    pub text: Option<&'static str>,
    pub a: Reading,
    pub b: Reading,
}

fn same_key(x: &str, y: &str) -> bool {
    let x = normalize(x);
    !x.is_empty() && x == normalize(y)
}

/// The level two answers share, before the weak rule.
pub fn answer_level(a: &Hit, b: &Hit) -> &'static str {
    let commune = same_key(&a.commune, &b.commune);
    let street = commune && same_key(&a.street, &b.street);
    match (&a.housenumber, &b.housenumber) {
        (Some(x), Some(y)) if street && normalize(x) == normalize(y) => "house",
        _ if street => "street",
        _ if commune => "commune",
        _ => "different",
    }
}

fn text_level(a: &Reading, b: &Reading) -> &'static str {
    let postcodes_agree = a.postcode.is_none() || b.postcode.is_none() || a.postcode == b.postcode;
    if a.words.is_empty() || a.words != b.words || !postcodes_agree {
        "different_text"
    } else if a.house_number == b.house_number
        && a.house_number.is_none_or(|n| {
            written_suffix(&a.query, &n.to_string()) == written_suffix(&b.query, &n.to_string())
        })
    {
        "same_text"
    } else {
        "different_number"
    }
}

pub fn decide(a: Reading, b: Reading) -> Same {
    let (level, reason, text) = match (&a.answer, &b.answer) {
        (Some(_), Some(_)) if a.place == Some(false) || b.place == Some(false) => (
            "unknown",
            "a line names no town or postcode: its answer is one of the places that have such a street; `text` \
             compares how the two lines read"
                .to_string(),
            Some(text_level(&a, &b)),
        ),
        (Some(x), Some(y)) => {
            let weak = hit_is_weak(x) || hit_is_weak(y);
            match answer_level(x, y) {
                "house" if weak => (
                    "street",
                    "same street and number, but an answer is weak: not confirmed as one house".to_string(),
                    None,
                ),
                // the nearest door answers with the number of a neighbour, not the one written: two lines with different
                // numbers the sheet lacks meet at one neighbour ("Avenida Carlos III 21" and "… 31, Toledo"), so with a
                // "near" answer it is one house only when both lines wrote the same number (19.11.2026, plan M M7: 26 of
                // 283 such pairs in Poland, 15 of 395 in Spain said "house")
                "house"
                    if (x.precision == "near" || y.precision == "near")
                        && !(a.house_number.is_some() && a.house_number == b.house_number) =>
                (
                    "street",
                    "same street; an answer is the nearest door, not the number written: not confirmed as one house"
                        .to_string(),
                    None,
                ),
                "house" if suffix_of(&a, x) != suffix_of(&b, y) =>
                (
                    "street",
                    "same street and number, another suffix written (bis, ter, a letter): two doors".to_string(),
                    None,
                ),
                "house" => ("house", "same street, number and commune; neither answer is weak".to_string(), None),
                "different" if weak => (
                    "unknown",
                    "the answers differ and an answer is weak: the difference may be a wrong answer".to_string(),
                    None,
                ),
                "street" => ("street", "same street and commune, different or missing house number".to_string(), None),
                "commune" => ("commune", "same commune, different street".to_string(), None),
                _ => ("different", "the answers are in different communes".to_string(), None),
            }
        }
        _ => (
            "unknown",
            "a line has no answer in this sheet; `text` compares how the two lines read"
                .to_string(),
            Some(text_level(&a, &b)),
        ),
    };
    Same {
        level,
        reason,
        text,
        a,
        b,
    }
}

/// A stable identifier of an address across releases of a sheet: the first 16 hex digits of BLAKE2b-512 over the
/// country code, the commune, the street and the house number (each normalized), joined by 0x1F. The names are the
/// key, so an address keeps its id while it keeps its name; a renamed street is a new id. The country is in the
/// key: one street name in two countries has two ids.
pub fn address_id(country: &str, commune: &str, street: &str, number: &str) -> String {
    use blake2::{Blake2b512, Digest};
    let mut h = Blake2b512::new();
    for (i, part) in [
        country.to_ascii_lowercase(),
        normalize(commune),
        normalize(street),
        normalize(number),
    ]
    .iter()
    .enumerate()
    {
        if i > 0 {
            h.update([0x1f]);
        }
        h.update(part.as_bytes());
    }
    h.finalize()[..8]
        .iter()
        .map(|b| format!("{b:02x}"))
        .collect()
}

pub fn same_address(addr: &Index, poi: Option<&Index>, a: &str, b: &str) -> Same {
    decide(read(addr, poi, a), read(addr, poi, b))
}

#[cfg(test)]
mod id_tests {
    use super::address_id;

    #[test]
    fn the_id_reads_names_as_the_engine_does_and_holds_the_country() {
        let a = address_id("rs", "Novi Sad", "Bulevar Oslobođenja", "100");
        assert_eq!(a.len(), 16);
        assert_eq!(
            a,
            address_id("RS", "novi sad", "bulevar oslobodenja", "100"),
            "case and diacritics fold"
        );
        assert_ne!(
            a,
            address_id("ba", "Novi Sad", "Bulevar Oslobođenja", "100")
        );
        assert_ne!(
            a,
            address_id("rs", "Novi Sad", "Bulevar Oslobođenja", "102")
        );
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn hit(
        street: &str,
        number: Option<&str>,
        commune: &str,
        precision: &'static str,
        confidence: f32,
    ) -> Hit {
        Hit {
            lat: 0.0,
            lon: 0.0,
            precision,
            score: 0.0,
            confidence,
            street: street.into(),
            housenumber: number.map(Into::into),
            commune: commune.into(),
            postcode: String::new(),
            flags: vec!["street_exact"],
            region: None,
            distance_m: None,
        }
    }

    fn reading(
        answer: Option<Hit>,
        words: &str,
        number: Option<u32>,
        postcode: Option<u32>,
    ) -> Reading {
        Reading {
            query: words.into(),
            words: words.into(),
            postcode,
            house_number: number,
            place: answer.as_ref().map(|_| true),
            answer,
        }
    }

    fn level(a: Option<Hit>, b: Option<Hit>) -> &'static str {
        decide(reading(a, "x", None, None), reading(b, "x", None, None)).level
    }

    #[test]
    fn house_needs_the_same_street_number_and_commune_and_no_weak_answer() {
        let strong = |street, number, commune| Some(hit(street, number, commune, "house", 0.9));
        assert_eq!(
            level(
                strong("Main St", Some("12"), "Ames"),
                strong("MAIN ST", Some("12"), "ames")
            ),
            "house"
        );
        // near misses of each field: number, street, commune
        assert_eq!(
            level(
                strong("Main St", Some("12"), "Ames"),
                strong("Main St", Some("14"), "Ames")
            ),
            "street"
        );
        assert_eq!(
            level(
                strong("Main St", Some("12"), "Ames"),
                strong("Main St", None, "Ames")
            ),
            "street"
        );
        assert_eq!(
            level(
                strong("Main St", Some("12"), "Ames"),
                strong("Oak St", Some("12"), "Ames")
            ),
            "commune"
        );
        assert_eq!(
            level(
                strong("Main St", Some("12"), "Ames"),
                strong("Main St", Some("12"), "Boone")
            ),
            "different"
        );
        // the same house through a weak answer on either side is only the same street
        let mut fuzzy = hit("Main St", Some("12"), "Ames", "house", 0.2);
        fuzzy.flags = vec!["street_fuzzy"];
        let weak = Some(fuzzy);
        assert_eq!(
            level(strong("Main St", Some("12"), "Ames"), weak.clone()),
            "street"
        );
        assert_eq!(level(weak, strong("Main St", Some("12"), "Ames")), "street");
        // an exact house on an exact street is never weak, whatever its confidence
        let exact_low = Some(hit("Main St", Some("12"), "Ames", "house", 0.1));
        assert_eq!(
            level(exact_low, strong("Main St", Some("12"), "Ames")),
            "house"
        );
    }

    fn placed(flags: &[&'static str], postcode: &str, commune: &str) -> Hit {
        let mut h = hit("Main Street", Some("201"), commune, "house", 0.6);
        h.flags = [&["street_exact", "house_rep"], flags].concat();
        h.postcode = postcode.into();
        h
    }

    #[test]
    fn a_line_names_the_place_by_a_matched_flag_its_postcode_its_commune_or_a_part_after_the_street(
    ) {
        let annapolis = placed(&[], "21401", "Annapolis");
        let no = |q: &str, h: &Hit| assert!(!names_place(q, h), "{q}");
        let yes = |q: &str, h: &Hit| assert!(names_place(q, h), "{q}");
        // the defect: nothing but a street and a number, with a unit or a country at most
        no("201 Main Street", &annapolis);
        no("201 Main Street, Suite 800", &annapolis);
        no("201 Main Street, United States of America", &annapolis);
        no("201 Main Street, 2500", &annapolis);
        no("201 Main Street, TX", &annapolis);
        // the same words before the street are a firm, not a place
        no("The News Corporation Limited, 201 Main Street", &annapolis);
        // what the engine matched
        for flag in ["commune_exact", "commune_prefix", "pc_exact"] {
            yes("201 Main Street", &placed(&[flag], "21401", "Annapolis"));
        }
        for near_miss in ["pc_dept", "house_rep", "dropped_suffix", "region"] {
            no(
                "201 Main Street",
                &placed(&[near_miss], "21401", "Annapolis"),
            );
        }
        // a postcode alone, whole or in two halves; another postcode is not it
        yes("201 Main Street 21401", &annapolis);
        no("201 Main Street 21402", &annapolis);
        let toronto = placed(&[], "M3H 2H2", "North York");
        yes("201 Main Street M3H 2H2", &toronto);
        yes("201 Main Street M3H2H2", &toronto);
        no("201 Main Street 2H2 M3H", &toronto);
        no("201 Main Street 12", &placed(&[], "12", "Annapolis"));
        // a word of the commune that is not a word of the street
        yes("201 Main Street Annapolis", &annapolis);
        no("201 Main Street", &placed(&[], "", "Main"));
        no("201 Main Street at 5", &placed(&[], "", "At Sea"));
        // a part after the street: a suburb's house under the name of its city
        yes("201 Main Street, Baltimore", &annapolis);
        yes(
            "Level 3; 201 Main Street; Baltimore; United States",
            &annapolis,
        );
        yes("201 Main Street - Baltimore", &annapolis);
        yes("201 Main Street \u{2014} Baltimore", &annapolis);
        // ... not when the same street is as likely far away, unless the line names this commune
        let far = placed(&["ambiguous_far"], "21401", "Annapolis");
        no("201 Main Street, Baltimore", &far);
        yes("201 Main Street; Annapolis", &far);
        yes("201 Main Street; 21401", &far);
        // the street may be written in another form: the number finds its part
        yes("201 Mainstr., Baltimore", &annapolis);
        no("Baltimore", &annapolis);
    }

    #[test]
    fn two_lines_without_a_place_are_never_one_house_and_the_reason_says_so() {
        let of = |place| {
            let mut r = reading(
                Some(hit("Main St", Some("12"), "Ames", "house", 0.9)),
                "12 main st",
                Some(12),
                None,
            );
            r.place = Some(place);
            r
        };
        for (a, b) in [(false, false), (false, true), (true, false)] {
            let same = decide(of(a), of(b));
            assert_eq!(same.level, "unknown", "{a} {b}");
            assert!(
                same.reason.contains("names no town or postcode"),
                "{}",
                same.reason
            );
            assert_eq!(same.text, Some("same_text"));
        }
        assert_eq!(decide(of(true), of(true)).level, "house");
    }

    #[test]
    fn the_nearest_door_never_confirms_one_house() {
        let strong = |precision, number| Some(hit("Main St", Some(number), "Ames", precision, 0.9));
        // a written number the sheet lacks answers with a neighbour's number: on either side it is only the street
        assert_eq!(level(strong("house", "21"), strong("near", "21")), "street");
        assert_eq!(level(strong("near", "21"), strong("house", "21")), "street");
        assert_eq!(level(strong("near", "21"), strong("near", "21")), "street");
        // near misses: an interpolated number is the one written, and a registry house is a house
        assert_eq!(
            level(strong("interp", "21"), strong("house", "21")),
            "house"
        );
        assert_eq!(level(strong("house", "21"), strong("house", "21")), "house");
        let same = decide(
            reading(strong("house", "21"), "x", Some(21), None),
            reading(strong("near", "21"), "x", Some(31), None),
        );
        assert_eq!(same.level, "street");
        assert!(same.reason.contains("nearest door"), "{}", same.reason);
        // both lines wrote the same number the sheet lacks: one house, met at the same neighbour
        let written = |n| reading(strong("near", "21"), "x", n, None);
        assert_eq!(decide(written(Some(31)), written(Some(31))).level, "house");
        // near misses of the written number: another number, or none written on one side
        assert_eq!(decide(written(Some(31)), written(Some(33))).level, "street");
        assert_eq!(decide(written(Some(31)), written(None)).level, "street");
        assert_eq!(decide(written(None), written(None)).level, "street");
    }

    #[test]
    fn a_difference_through_a_weak_answer_is_unknown_not_different() {
        let city = Some(hit("", None, "Boone", "city", 0.05));
        let strong = Some(hit("Main St", Some("12"), "Ames", "house", 0.9));
        assert_eq!(level(strong.clone(), city), "unknown");
        let other = Some(hit("Oak St", Some("1"), "Boone", "house", 0.9));
        assert_eq!(level(strong, other), "different");
    }

    #[test]
    fn without_an_answer_the_level_is_unknown_and_text_compares_the_readings() {
        let a = reading(None, "main st ames", Some(12), Some(50010));
        let same = decide(a.clone(), reading(None, "main st ames", Some(12), None));
        assert_eq!((same.level, same.text), ("unknown", Some("same_text")));
        let number = decide(
            a.clone(),
            reading(None, "main st ames", Some(14), Some(50010)),
        );
        assert_eq!(number.text, Some("different_number"));
        let postcode = decide(
            a.clone(),
            reading(None, "main st ames", Some(12), Some(50011)),
        );
        assert_eq!(postcode.text, Some("different_text"));
        let words = decide(a, reading(None, "oak st ames", Some(12), Some(50010)));
        assert_eq!(words.text, Some("different_text"));
        let answered = decide(
            reading(
                Some(hit("Main St", Some("12"), "Ames", "house", 0.9)),
                "x",
                None,
                None,
            ),
            reading(
                Some(hit("Main St", Some("12"), "Ames", "house", 0.9)),
                "x",
                None,
                None,
            ),
        );
        assert_eq!(answered.text, None);
    }
    #[test]
    fn the_written_suffix_is_the_glued_letter_or_a_suffix_word() {
        for (line, number, want) in [
            ("14ter place Gambetta, Bordeaux", "14", "ter"),
            ("14 ter place Gambetta", "14", "ter"),
            ("14 bis, rue X", "14", "bis"),
            ("Rue Du Faing 6B, 6810 Jamoigne", "6", "b"),
            ("Kerkstraat 1a", "1", "a"),
            ("14 place Gambetta, Bordeaux", "14", ""),
            // a lone letter after a space is a direction, an ordinal ending is no suffix
            ("100 N Holliday St, Baltimore, MD 21202", "100", ""),
            ("12 12th Ave", "12", ""),
            // the number is a whole number: 4 is not read inside 14, nor 14 inside 140
            ("140b Main St", "14", ""),
            ("14ter place Gambetta", "4", ""),
            ("Rue Joseph Wauters 1A, 7321 Blaton", "1A", "a"),
            // the letter the sheet answered, written apart; another letter is a word of the line
            ("Chemin de la Robellaz 1 a, 1040 Echallens", "1a", "a"),
            ("Chemin de la Robellaz 1 A, 1040 Echallens", "1a", "a"),
            ("Chemin de la Robellaz 1 b, 1040 Echallens", "1a", ""),
            ("Chemin de la Robellaz 1 a, 1040 Echallens", "1", ""),
        ] {
            assert_eq!(written_suffix(line, number), want, "{line} / {number}");
        }
    }

    #[test]
    fn a_door_is_one_house_with_its_letter_apart_or_its_postal_code_first() {
        // none of 60 right pairs "1a" and "1 a" was one house, 6 of 60 with the code first were two (23.12.2026)
        let pair = |q: &str, number: u32| Reading {
            query: q.into(),
            ..reading(
                Some(Hit {
                    postcode: "1040".into(),
                    ..hit("Chemin", Some("1a"), "Echallens", "house", 0.95)
                }),
                "chemin echallens",
                Some(number),
                None,
            )
        };
        let door = pair("Chemin 1a, 1040 Echallens", 1);
        let level = |b: Reading| decide(door.clone(), b).level;
        assert_eq!(level(pair("Chemin 1 a, 1040 Echallens", 1)), "house");
        assert_eq!(level(pair("1040 Echallens, Chemin 1a", 1040)), "house");
        assert_eq!(level(pair("Chemin 1, 1040 Echallens", 1)), "street");
        assert_eq!(level(pair("Chemin 1ter, 1040 Echallens", 1)), "street");
    }

    #[test]
    fn one_number_with_another_written_suffix_is_two_doors() {
        // 29.11.2026, Bordeaux: the sheet has no 14ter and answers house 14 to both lines
        let h = || Some(hit("Place Gambetta", Some("14"), "Bordeaux", "house", 0.9));
        let with = |q: &str| Reading {
            query: q.into(),
            ..reading(h(), "place gambetta", Some(14), None)
        };
        let a = with("14ter place Gambetta, Bordeaux");
        assert_eq!(
            decide(a.clone(), with("14 place Gambetta, Bordeaux")).level,
            "street"
        );
        assert_eq!(
            decide(a.clone(), with("14bis place Gambetta, Bordeaux")).level,
            "street"
        );
        assert_eq!(
            decide(a.clone(), with("14 ter place Gambetta, Bordeaux")).level,
            "house"
        );
        assert_eq!(
            decide(
                with("14 place Gambetta"),
                with("14 place Gambetta, Bordeaux")
            )
            .level,
            "house"
        );
    }

    #[test]
    fn the_suffix_is_read_after_the_number_the_line_wrote() {
        // the nearest door answers another number ("2k" to "4B"), and an answer may take a word of the street for its
        // number ("1ere ... 277b"): the suffix is the one after the number the parse read (29.11.2026, Belgium)
        let near = || Some(hit("Chemin Du Comte", Some("2k"), "Lessines", "near", 0.9));
        let at = |q: &str| Reading {
            query: q.into(),
            ..reading(near(), "chemin du comte", Some(4), None)
        };
        assert_eq!(
            decide(
                at("Chemin Du Comte 4B, Lessines"),
                at("Chemin Du Comte 4, Lessines")
            )
            .level,
            "street"
        );
        let one = || Some(hit("1ere Avenue", Some("1"), "Herstal", "house", 0.9));
        let read = |q: &str| Reading {
            query: q.into(),
            ..reading(one(), "1ere avenue", Some(277), None)
        };
        assert_eq!(
            decide(
                read("1ere Avenue 277b, Herstal"),
                read("1ere Avenue 277, Herstal")
            )
            .level,
            "street"
        );
        assert_eq!(
            decide(
                read("1ere Avenue 277b, Herstal"),
                read("1ere Avenue 277B, Herstal")
            )
            .level,
            "house"
        );
    }

    #[test]
    fn without_an_answer_the_text_with_another_suffix_is_another_number() {
        let with = |q: &str| Reading {
            query: q.into(),
            ..reading(None, "place gambetta", Some(14), None)
        };
        let a = with("14ter place Gambetta");
        assert_eq!(
            decide(a.clone(), with("14 place Gambetta")).text,
            Some("different_number")
        );
        assert_eq!(
            decide(a, with("14ter place Gambetta")).text,
            Some("same_text")
        );
    }
}
