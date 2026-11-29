//! Other readings of a line the sheet left without a house: the postcode in place of the town, the line without the
//! flat at the end of its street, the street with the type word it left out. Text only; `query::reread_for_a_house`
//! asks them and takes an answer by rules of its own. Measured on 24.11.2026 on 800 homes of seven US states: the sheet
//! held the house under the postcode written, or in the town named, for 49 of the 118 lines it answered without one.

/// The type words of an English street name, whole and as people shorten them.
const TYPES: [&str; 39] = [
    "street",
    "st",
    "avenue",
    "ave",
    "av",
    "road",
    "rd",
    "drive",
    "dr",
    "lane",
    "ln",
    "court",
    "ct",
    "boulevard",
    "blvd",
    "place",
    "pl",
    "way",
    "circle",
    "cir",
    "terrace",
    "ter",
    "trail",
    "trl",
    "parkway",
    "pkwy",
    "square",
    "sq",
    "plaza",
    "plz",
    "loop",
    "alley",
    "pike",
    "run",
    "crossing",
    "xing",
    "cove",
    "cv",
    "highway",
];
const DIRECTIONS: [&str; 12] = [
    "n", "s", "e", "w", "ne", "nw", "se", "sw", "north", "south", "east", "west",
];
/// Words that open a flat and are no unit word of the shared table ("NO 403", "BLDG 2").
const MORE_UNIT_WORDS: [&str; 4] = ["no", "bldg", "lot", "rm"];
/// The types tried when a street has none: the commonest of the United States, each in the form people write.
const TRIED: [&str; 6] = ["St", "Ave", "Rd", "Dr", "Blvd", "Ln"];

#[derive(Debug, PartialEq, Eq)]
pub(crate) struct Readings {
    /// the line without the flat at the end of its first part; `None` when it names none
    pub without_flat: Option<String>,
    /// the first part and the postcode, with the flat and without it (the second only when there is one)
    pub by_postcode: Vec<String>,
    /// the line with one type word after another in its first part; empty when it has a type word
    pub with_type: Vec<String>,
}

fn is_type(word: &str) -> bool {
    let w = word.trim_end_matches('.').to_ascii_lowercase();
    TYPES.contains(&w.as_str())
}

fn is_direction(word: &str) -> bool {
    let w = word.replace('.', "").to_ascii_lowercase();
    DIRECTIONS.contains(&w.as_str())
}

/// A flat's own token: a number of at most four digits with a letter or a part beside it ("403", "12B", "D-504",
/// "812-S"), or one letter.
fn is_flat(token: &str) -> bool {
    let t = token.trim_start_matches('#');
    let digits = t.chars().filter(char::is_ascii_digit).count();
    let letters = t.chars().filter(|c| c.is_ascii_alphabetic()).count();
    t.chars().all(|c| c.is_ascii_alphanumeric() || c == '-')
        && ((1..=4).contains(&digits) && letters <= 2 || digits == 0 && letters == 1)
}

/// The street part without the flat at its end: after a unit word, after "#", or bare
/// after the street's type word ("SHERMAN WAY 403", "PANORAMA CIR E 5"). The house number and a word of the
/// street stay before it.
fn drop_flat(part: &str) -> Option<String> {
    let words: Vec<&str> = part.split_whitespace().collect();
    let n = words.len();
    let keep = |m: usize| (m >= 2).then(|| words[..m].join(" "));
    let last = words.last()?;
    if !is_flat(last) {
        return None;
    }
    if last.starts_with('#') && last.len() > 1 {
        return keep(n - 1);
    }
    let before = words
        .get(n.checked_sub(2)?)?
        .trim_end_matches('.')
        .to_lowercase();
    if before == "#"
        || MORE_UNIT_WORDS.contains(&before.as_str())
        || crate::extras::is_unit_word(&before)
    {
        return keep(n - 2);
    }
    // a direction is no flat ("520 16th Street N")
    if is_direction(last) {
        return None;
    }
    let mut at = n - 2;
    if is_direction(words[at]) && at > 0 {
        at -= 1;
    }
    // the number after "Highway" is its name
    (at >= 2 && is_type(words[at]) && !words[at].eq_ignore_ascii_case("highway"))
        .then(|| keep(n - 1))
        .flatten()
}

/// The five-digit postcode of the tail, its last one ("CA 91343", "NY 10707-1699").
fn postcode_of(tail: &[&str]) -> Option<String> {
    tail.iter()
        .flat_map(|part| part.split_whitespace())
        .rev()
        .find_map(|w| {
            let (five, rest) = w.split_at_checked(5)?;
            let plus = rest.is_empty()
                || rest
                    .strip_prefix('-')
                    .is_some_and(|p| p.len() == 4 && p.bytes().all(|b| b.is_ascii_digit()));
            (five.bytes().all(|b| b.is_ascii_digit()) && plus).then(|| five.to_string())
        })
}

/// A street part a type word may be missing from: a house number and, directions aside, one or two words or ordinals
/// ("433 S 14th", "4301 W Markham"), none of them a word that is no street of its own ("US 301", "Hall"). Six readings
/// are six queries: a part that cannot be a bare street name is not worth them.
fn may_lack_a_type(part: &str) -> bool {
    const NO_STREET: [&str; 17] = [
        "us", "hwy", "route", "rte", "rt", "sr", "cr", "state", "county", "hall", "bldg",
        "building", "box", "mi", "and", "corner", "jct",
    ];
    let mut words = part.split_whitespace();
    let number = words.next().unwrap_or_default();
    if number.is_empty() || !number.chars().all(|c| c.is_ascii_digit() || c == '-') {
        return false;
    }
    let names: Vec<String> = words
        .filter(|w| !is_direction(w))
        .map(|w| {
            w.trim_matches(|c: char| c == '.' || c == '\'')
                .to_ascii_lowercase()
        })
        .collect();
    (1..=2).contains(&names.len())
        && names.iter().all(|w| {
            let ordinal = ["st", "nd", "rd", "th"].iter().any(|e| {
                w.strip_suffix(e)
                    .is_some_and(|n| !n.is_empty() && n.bytes().all(|b| b.is_ascii_digit()))
            });
            let word = w.chars().count() >= 2
                && w.chars()
                    .all(|c| c.is_alphabetic() || c == '\'' || c == '-');
            (ordinal || word) && !NO_STREET.contains(&w.as_str())
        })
}

/// The readings of a line of the form "number street, town, region postcode"; `None` for any other line.
pub(crate) fn readings(line: &str) -> Option<Readings> {
    let parts: Vec<&str> = line
        .split(',')
        .map(str::trim)
        .filter(|p| !p.is_empty())
        .collect();
    let (head, tail) = parts.split_first()?;
    if tail.is_empty()
        || !head.starts_with(|c: char| c.is_ascii_digit())
        || head.split_whitespace().count() < 2
    {
        return None;
    }
    let rest = tail.join(", ");
    let bare = drop_flat(head);
    let postcode = postcode_of(tail);
    let street = bare.as_deref().unwrap_or(head);
    let by_postcode = postcode
        .iter()
        .flat_map(|code| {
            std::iter::once(format!("{head}, {code}"))
                .chain(bare.iter().map(move |b| format!("{b}, {code}")))
        })
        .collect();
    let with_type = if street.split_whitespace().any(is_type) || !may_lack_a_type(street) {
        Vec::new()
    } else {
        TRIED
            .iter()
            .map(|t| format!("{street} {t}, {rest}"))
            .collect()
    };
    Some(Readings {
        without_flat: bare.map(|b| format!("{b}, {rest}")),
        by_postcode,
        with_type,
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    fn flat(part: &str) -> Option<String> {
        drop_flat(part)
    }

    #[test]
    fn a_flat_at_the_end_of_the_street_is_dropped_and_nothing_else_is() {
        for (part, left) in [
            ("9019 E PANORAMA CIR Unit D-504", "9019 E PANORAMA CIR"),
            ("1808 MANNING AVE NO 202", "1808 MANNING AVE"),
            ("720 S Colorado Blvd Ste 1150N", "720 S Colorado Blvd"),
            ("12 Oak St # 5", "12 Oak St"),
            ("12 Oak St #5", "12 Oak St"),
            ("12 Broadway #5", "12 Broadway"),
            ("12 Broadway Apt 5", "12 Broadway"),
            ("12 Oak St. Apt. B", "12 Oak St."),
            ("13941 SHERMAN WAY 403", "13941 SHERMAN WAY"),
            ("727 W 7TH ST 414", "727 W 7TH ST"),
            ("401 N Oak St A", "401 N Oak St"),
            ("2170 CENTURY PARK BLVD E 812-S", "2170 CENTURY PARK BLVD E"),
        ] {
            assert_eq!(flat(part).as_deref(), Some(left), "{part}");
        }
        for part in [
            "520 16th Street North",
            "520 16th Street N",
            "373 Highway 62",
            "373 State Highway 62",
            "101 Route 9",
            "12 Oak St",
            "12 Oak",
            "12 Great Oak 5",
            "12 Unit 5",
            "12 #5",
            "100 5",
            "St 5",
            "1004 Avenue",
            "12 Oak St 12345",
            "12 Oak St Unit",
            "12 Norwood",
            "",
        ] {
            assert_eq!(flat(part), None, "{part}");
        }
    }

    #[test]
    fn the_postcode_is_the_last_of_the_tail_and_five_digits() {
        assert_eq!(
            postcode_of(&["Los Angeles", "CA 91343"]).as_deref(),
            Some("91343")
        );
        assert_eq!(
            postcode_of(&["Yonkers", "NY", "10707-1699"]).as_deref(),
            Some("10707")
        );
        assert_eq!(
            postcode_of(&["10001", "NY 10002", "USA"]).as_deref(),
            Some("10002")
        );
        for none in ["CA", "9134", "913433", "91343-12", "9134a", "CA-91343"] {
            assert_eq!(postcode_of(&[none]), None, "{none}");
        }
    }

    #[test]
    fn a_type_is_tried_only_on_a_number_and_a_bare_street_name() {
        for part in [
            "433 S 14th",
            "402 W OAK",
            "4301 W Markham",
            "201 E. 3rd",
            "121-123 W. Main",
            "512 S. Indianola",
            "901 E Alosta",
            "19808 COACHMAN'S REACH",
            "202 BEL-AIR",
        ] {
            assert!(may_lack_a_type(part), "{part}");
        }
        for part in [
            "18050 US 301 N.",
            "1156 Route 374",
            "1206 Hwy 98 East",
            "1 Nassau Hall",
            "103 Allen Bldg",
            "2 mi. N of Lake Byron",
            "8th and Vermillion",
            "8970 S. 200 West",
            "198 West 300 North",
            "8481 CR 638",
            "1450 El Prado Grande",
            "14th Oak",
            "300 N",
            "12 5",
            "100 B",
            "",
            "Oak 12",
        ] {
            assert!(!may_lack_a_type(part), "{part}");
        }
    }

    #[test]
    fn a_line_gets_the_readings_its_parts_allow() {
        let r = readings("9765 Marklein Ave, Los Angeles, CA 91343").unwrap();
        assert_eq!(r.by_postcode, ["9765 Marklein Ave, 91343"]);
        assert_eq!((r.without_flat, r.with_type.len()), (None, 0));
        let r = readings("9058 NOBLE AVE NO 2, LOS ANGELES, CA 91343").unwrap();
        assert_eq!(
            r.without_flat.as_deref(),
            Some("9058 NOBLE AVE, LOS ANGELES, CA 91343")
        );
        assert_eq!(
            r.by_postcode,
            ["9058 NOBLE AVE NO 2, 91343", "9058 NOBLE AVE, 91343"]
        );
        let r = readings("433 S 14th, West Memphis, AR").unwrap();
        assert!(r.by_postcode.is_empty() && r.without_flat.is_none());
        assert_eq!(r.with_type[0], "433 S 14th St, West Memphis, AR");
        assert_eq!(r.with_type.len(), TRIED.len());
        let r = readings("103 Allen Bldg, Ann Arbor, MI 48109").unwrap();
        assert!(r.with_type.is_empty(), "{r:?}");
        // no house number first, no tail, no street
        for none in [
            "Marklein Ave 9765, Los Angeles",
            "9765 Marklein Ave",
            "9765, Los Angeles, CA 91343",
            "",
            ",,",
        ] {
            assert_eq!(readings(none), None, "{none}");
        }
    }
}
