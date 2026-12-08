//! The Bing Maps Locations dialect of `gridpin serve`: `GET /REST/v1/Locations…`, in the JSON shape of the REST
//! reference (learn.microsoft.com/en-us/bingmaps/rest-services, "Locations", "Common Response Description" and "Output
//! Parameters", read 2026-12-07), so a program written for it only needs a new base URL. Path and parameter names are
//! read in any case, as that reference says of the parameters.
//!
//! Understood: `query` / `q` or a query in the path; `addressLine`, `locality`, `adminDistrict`, `postalCode`,
//! `countryRegion`, also as the path templates of the United States, Canada, France, Germany and the United Kingdom;
//! a point `lat,lon` in the path (reverse); `maxResults` (1 to 20, 5 by default), `include=ciso2`,
//! `includeEntityTypes`, `userLocation`, `jsonp` with `jsonso`, `suppressStatus`. Accepted and ignored: `key` (there
//! is no account; a server started with a shared key reads it there), `culture`, `userIp`, `userMapView`,
//! `includeNeighborhood`, `strictMatch`. `output=xml` is refused: the answer is JSON only.
//!
//! What Bing has and a sheet does not is left out (no logo, no neighbourhood, no county, no route point) or is a
//! documented stand-in: `bbox` is a box by precision, `copyright` is the attribution of the sheet. `confidence` is
//! `High` only for a house on the street asked, in a place the request named; the neighbour of a number the sheet
//! does not have is a `RoadBlock` without that neighbour's number.

use serde_json::{json, Map, Value};

use crate::query::{self, hit_is_weak, match_level, Hit};
use crate::serve::{
    decode_component, display_name, geocode, geocode_near, half_width, reverse_hits, Counters,
    Engine, Request, Response,
};

/// The routed form of every Locations path (`route_path`).
pub const ROUTE: &str = "/REST/v1/Locations";
const DEFAULT_RESULTS: usize = 5;
const MAX_RESULTS: usize = 20;
/// The countries the reference gives a path template of their own.
const PATH_COUNTRIES: [&str; 5] = ["us", "ca", "fr", "de", "uk"];

/// What follows `/REST/v1/Locations`, or `None` when the path is not one of this dialect.
pub fn tail(path: &str) -> Option<&str> {
    let head = path.get(..ROUTE.len())?;
    if !head.eq_ignore_ascii_case(ROUTE) {
        return None;
    }
    let rest = &path[ROUTE.len()..];
    if rest.is_empty() {
        return Some("");
    }
    rest.strip_prefix('/')
}

/// A parameter under its name or its short alias, in any case; an empty value is no value.
pub(crate) fn param<'a>(req: &'a Request, names: &[&str]) -> Option<&'a str> {
    req.query
        .iter()
        .find(|(k, v)| names.iter().any(|n| k.eq_ignore_ascii_case(n)) && !v.trim().is_empty())
        .map(|(_, v)| v.trim())
}

/// What a request asks for.
#[derive(Debug, PartialEq)]
enum Asked {
    Point(f64, f64),
    /// the line the engine reads, and the country it is restricted to
    Line(String, Option<String>),
}

fn point_of(text: &str) -> Option<(f64, f64)> {
    let (a, b) = text.split_once(',')?;
    let (lat, lon) = (a.trim().parse::<f64>().ok()?, b.trim().parse::<f64>().ok()?);
    (lat.abs() <= 90.0 && lon.abs() <= 180.0).then_some((lat, lon))
}

fn country_of(text: &str) -> String {
    crate::country_names::code_of(text).unwrap_or_else(|| text.to_ascii_lowercase())
}

fn asked(req: &Request, rest: &str) -> Result<Asked, String> {
    // a path segment: `+` is a plus sign, only `%XX` is decoded
    let segments: Vec<String> = rest
        .split('/')
        .map(|s| decode_component(&s.replace('+', "%2B")))
        .collect::<Option<_>>()
        .ok_or("the path is not UTF-8")?;
    let segments: Vec<&str> = segments.iter().map(|s| s.trim()).collect();
    let mut segments = segments.as_slice();
    while let [head @ .., ""] = segments {
        segments = head;
    }
    if let [country, parts @ ..] = segments {
        if !parts.is_empty() && PATH_COUNTRIES.contains(&country.to_ascii_lowercase().as_str()) {
            // every template goes from the widest part to the street: read it backwards
            let line: Vec<&str> = parts
                .iter()
                .rev()
                .filter(|p| !p.is_empty() && **p != "-")
                .copied()
                .collect();
            if line.is_empty() {
                return Err("the address in the path is empty".into());
            }
            return Ok(Asked::Line(line.join(", "), Some(country_of(country))));
        }
        let text = segments.join("/");
        return Ok(match point_of(&text) {
            Some((lat, lon)) => Asked::Point(lat, lon),
            None => Asked::Line(text, None),
        });
    }
    let country = param(req, &["countryRegion"]).map(country_of);
    if let Some(q) = param(req, &["query", "q"]) {
        return Ok(Asked::Line(q.to_string(), country));
    }
    let line: Vec<&str> = ["addressLine", "locality", "postalCode", "adminDistrict"]
        .iter()
        .filter_map(|name| param(req, &[name]))
        .filter(|v| *v != "-")
        .collect();
    if line.is_empty() {
        return Err("give query, or addressLine, locality, postalCode or adminDistrict".into());
    }
    Ok(Asked::Line(line.join(", "), country))
}

/// The `entityType` of an answer. The neighbour of a number the sheet lacks is the street, as Bing answers a number it
/// cannot find with a `RoadBlock`.
pub fn entity_type(h: &Hit) -> &'static str {
    match match_level(h).0 {
        "POI" => "PointOfInterest",
        "PointAddress" | "StreetAddress" => "Address",
        "StreetAddressExt" | "StreetName" => "RoadBlock",
        "StreetInt" => "RoadIntersection",
        "Postal" => "Postcode1",
        _ if h.precision == "approximate" => "Address",
        _ if h.precision == "region" => "AdminDivision1",
        _ => "PopulatedPlace",
    }
}

/// Is there a house number in the line: digits with at most one letter, neither the answer's postcode nor a word of
/// its street ("Rue du 8 Mai").
fn writes_a_number(line: &str, h: &Hit) -> bool {
    let words = |s: &str| -> Vec<String> {
        s.split(|c: char| !c.is_alphanumeric())
            .filter(|w| !w.is_empty())
            .map(str::to_lowercase)
            .collect()
    };
    let (street, postcode) = (words(&h.street), words(&h.postcode));
    words(line).iter().any(|w| {
        let digits = w.trim_end_matches(|c: char| c.is_alphabetic());
        !digits.is_empty()
            && digits.len() <= 5
            && w.len() - digits.len() <= 1
            && digits.chars().all(|c| c.is_ascii_digit())
            && !street.contains(w)
            && !postcode.contains(w)
            && (digits.len() != 5 || h.postcode.is_empty())
    })
}

/// `confidence` and `matchCodes` of an answer to `line`, or to a point when there is no line.
pub fn confidence(h: &Hit, line: Option<&str>) -> (&'static str, Vec<&'static str>) {
    let Some(line) = line else {
        return if h.precision == "approximate" {
            ("Low", vec!["UpHierarchy"])
        } else {
            ("High", vec!["Good"])
        };
    };
    let kind = entity_type(h);
    let house = matches!(kind, "Address" | "PointOfInterest");
    let up =
        h.precision == "near" || (!house && kind != "RoadIntersection" && writes_a_number(line, h));
    // another town written in the line is not this answer's place: "Davenstedter Str. 115, Kassel" in Hannover
    let elsewhere = !crate::compare::writes_place(line, h) || h.flags.contains(&"ambiguous_far");
    let town = matches!(kind, "PopulatedPlace" | "Postcode1" | "AdminDivision1");
    let mut codes = Vec::new();
    if up {
        codes.push("UpHierarchy");
    }
    if !town && elsewhere {
        codes.push("Ambiguous");
    }
    if codes.is_empty() {
        codes.push("Good");
    }
    let exact = h.flags.contains(&"street_exact") || kind == "PointOfInterest";
    let level = if town {
        // a town is what the engine calls weak when an address was asked; on its own it is the answer
        if up || h.confidence < 0.30 {
            "Low"
        } else {
            "Medium"
        }
    } else if hit_is_weak(h) {
        "Low"
    } else if house && exact && !elsewhere {
        "High"
    } else {
        "Medium"
    };
    (level, codes)
}

/// One answer as a Location resource. `__type` sorts before every other key, where the .NET serializer needs it.
pub fn location(h: &Hit, country: &str, line: Option<&str>, iso2: bool) -> Value {
    let mut shown = h.clone();
    if h.precision == "near" {
        shown.housenumber = None;
    }
    let name = display_name(&shown);
    let mut address = Map::new();
    let street = match &shown.housenumber {
        Some(n) if !shown.street.is_empty() => format!("{n} {}", shown.street),
        _ => shown.street.clone(),
    };
    for (key, value) in [
        ("addressLine", street.as_str()),
        ("locality", shown.commune.as_str()),
        ("adminDistrict", shown.region.as_deref().unwrap_or("")),
        ("postalCode", shown.postcode.as_str()),
        (
            "countryRegion",
            crate::country_names::name_of(country).unwrap_or(""),
        ),
    ] {
        if !value.is_empty() {
            address.insert(key.into(), json!(value));
        }
    }
    address.insert("formattedAddress".into(), json!(name));
    if iso2 && !country.is_empty() {
        address.insert(
            "countryRegionIso2".into(),
            json!(country.to_ascii_uppercase()),
        );
    }
    let (level, codes) = confidence(h, line);
    let method = match h.precision {
        "house" => "Rooftop",
        _ => "Interpolation",
    };
    let w = half_width(h.precision);
    let point = json!([h.lat, h.lon]);
    json!({
        "__type": "Location:http://schemas.microsoft.com/search/local/ws/rest/v1",
        "bbox": [h.lat - w, h.lon - w, h.lat + w, h.lon + w],
        "name": name,
        "point": { "type": "Point", "coordinates": point },
        "address": address,
        "confidence": level,
        "entityType": entity_type(h),
        "geocodePoints": [{ "type": "Point", "coordinates": point, "calculationMethod": method,
            "usageTypes": ["Display"] }],
        "matchCodes": codes,
    })
}

fn envelope(status: u16, description: &str, copyright: &str) -> Map<String, Value> {
    let mut out = Map::new();
    out.insert("authenticationResultCode".into(), json!("ValidCredentials"));
    out.insert("copyright".into(), json!(copyright));
    out.insert("statusCode".into(), json!(status));
    out.insert("statusDescription".into(), json!(description));
    out.insert("traceId".into(), json!("gridpin"));
    out
}

fn found(resources: Vec<Value>, copyright: &str) -> Value {
    let mut out = envelope(200, "OK", copyright);
    out.insert(
        "resourceSets".into(),
        json!([{ "estimatedTotal": resources.len(), "resources": resources }]),
    );
    Value::Object(out)
}

fn failure(status: u16, description: &str, message: &str) -> Value {
    let mut out = envelope(status, description, "");
    out.insert("errorDetails".into(), json!([message]));
    out.insert("resourceSets".into(), json!([]));
    Value::Object(out)
}

/// The answer to a request without the shared key of a server started with one.
pub(crate) fn denied() -> Response {
    let mut body = failure(
        401,
        "Unauthorized",
        "Access was denied: give the key of this server as key=",
    );
    body["authenticationResultCode"] = json!("InvalidCredentials");
    Response::json(401, &body)
}

fn run(engine: &Engine, counters: &Counters, req: &Request, rest: &str) -> Result<Value, String> {
    if param(req, &["output", "o"]).is_some_and(|o| !o.eq_ignore_ascii_case("json")) {
        return Err("output must be json: this server writes no XML".into());
    }
    let results = match param(req, &["maxResults", "maxRes"]) {
        None => DEFAULT_RESULTS,
        Some(v) => match v.parse::<usize>() {
            Ok(n) if (1..=MAX_RESULTS).contains(&n) => n,
            _ => return Err("maxResults must be a whole number from 1 to 20".into()),
        },
    };
    let iso2 = param(req, &["include", "incl"])
        .is_some_and(|v| v.split(',').any(|x| x.trim().eq_ignore_ascii_case("ciso2")));
    match asked(req, rest)? {
        Asked::Point(lat, lon) => {
            let (hits, pick) = reverse_hits(engine, counters, lat, lon, 1, &[])?;
            let types = param(req, &["includeEntityTypes"]);
            let resources = hits
                .iter()
                .filter(|h| {
                    types.is_none_or(|t| {
                        t.split(',')
                            .any(|x| x.trim().eq_ignore_ascii_case(entity_type(h)))
                    })
                })
                .map(|h| location(h, pick.country, None, iso2))
                .collect();
            Ok(found(resources, pick.attribution))
        }
        Asked::Line(line, country) => {
            if line.len() > query::MAX_QUERY_BYTES {
                return Err(format!("query over {} bytes", query::MAX_QUERY_BYTES));
            }
            let only: Vec<String> = country.into_iter().collect();
            if only.first().is_some_and(|c| !engine.serves(c)) {
                return Ok(found(Vec::new(), engine.picks()[0].attribution));
            }
            let near = param(req, &["userLocation", "ul"]).and_then(|v| {
                let mut parts = v.split(',');
                point_of(&format!("{},{}", parts.next()?, parts.next()?))
            });
            let (hits, pick) = match near {
                Some((lat, lon)) => {
                    geocode_near(engine, counters, &line, results, lat, lon, &only)?
                }
                None => geocode(engine, counters, &line, results, &only),
            };
            let resources = hits
                .iter()
                .map(|h| location(h, pick.country, Some(&line), iso2))
                .collect();
            Ok(found(resources, pick.attribution))
        }
    }
}

/// `jsonp=name`: the answer wrapped as `name(…)`, with `jsonso` as the second argument. The name is a dotted
/// JavaScript identifier and nothing else, and the state is written as a JSON string, so neither can add script.
fn wrap(name: &str, state: Option<&str>, body: &str) -> Option<String> {
    let identifier = |part: &str| {
        let mut chars = part.chars();
        chars
            .next()
            .is_some_and(|c| c.is_ascii_alphabetic() || c == '_' || c == '$')
            && chars.all(|c| c.is_ascii_alphanumeric() || c == '_' || c == '$')
    };
    if name.len() > 128 || !name.split('.').all(identifier) {
        return None;
    }
    Some(match state {
        Some(s) => format!("{name}({body},{})", json!(s)),
        None => format!("{name}({body})"),
    })
}

/// `GET /REST/v1/Locations…`.
pub fn locations(engine: &Engine, counters: &Counters, req: &Request) -> Response {
    let rest = tail(&req.path).unwrap_or("");
    let (mut status, mut body) = match run(engine, counters, req, rest) {
        Ok(body) => (200, body),
        Err(message) => (400, failure(400, "Bad Request", &message)),
    };
    if param(req, &["suppressStatus", "ss"]).is_some_and(|v| v.eq_ignore_ascii_case("true")) {
        status = 200;
    }
    let Some(name) = param(req, &["jsonp"]) else {
        return Response::json(status, &body);
    };
    match wrap(name, param(req, &["jsonso"]), &body.to_string()) {
        Some(script) => Response {
            status,
            content_type: "application/javascript; charset=utf-8",
            body: script.into_bytes(),
        },
        None => {
            body = failure(400, "Bad Request", "jsonp must be a JavaScript name");
            Response::json(400, &body)
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn hit(precision: &'static str, flags: Vec<&'static str>) -> Hit {
        Hit {
            lat: 47.6405683,
            lon: -122.1293731,
            precision,
            score: 7.0,
            confidence: 0.95,
            street: "Microsoft Way".into(),
            housenumber: matches!(precision, "house" | "interp" | "near" | "approximate")
                .then(|| "1".to_string()),
            commune: "Redmond".into(),
            postcode: "98052".into(),
            flags,
            region: Some("WA".into()),
            distance_m: None,
        }
    }

    fn exact(precision: &'static str) -> Hit {
        hit(precision, vec!["street_exact", "commune_exact"])
    }

    const LINE: Option<&str> = Some("1 Microsoft Way, Redmond, WA 98052");

    #[test]
    fn a_location_has_the_documented_fields_with_latitude_first() {
        let r = location(&exact("house"), "us", LINE, true);
        assert_eq!(
            r["__type"],
            "Location:http://schemas.microsoft.com/search/local/ws/rest/v1"
        );
        assert!(r.to_string().starts_with("{\"__type\""), "{r}");
        assert_eq!(r["name"], "1 Microsoft Way, Redmond, WA, 98052");
        assert_eq!(
            r["point"],
            json!({"type": "Point", "coordinates": [47.6405683, -122.1293731]})
        );
        let bbox: Vec<f64> = r["bbox"]
            .as_array()
            .unwrap()
            .iter()
            .map(|v| v.as_f64().unwrap())
            .collect();
        assert!(bbox[0] < 47.6405683 && bbox[2] > 47.6405683, "{bbox:?}");
        assert!(bbox[1] < -122.1293731 && bbox[3] > -122.1293731, "{bbox:?}");
        assert_eq!(
            r["address"],
            json!({"addressLine": "1 Microsoft Way", "locality": "Redmond", "adminDistrict": "WA",
                "postalCode": "98052", "countryRegion": "United States",
                "formattedAddress": "1 Microsoft Way, Redmond, WA, 98052", "countryRegionIso2": "US"})
        );
        assert_eq!(
            (&r["confidence"], &r["entityType"]),
            (&json!("High"), &json!("Address"))
        );
        assert_eq!(r["matchCodes"], json!(["Good"]));
        assert_eq!(r["geocodePoints"][0]["calculationMethod"], "Rooftop");
        assert_eq!(r["geocodePoints"][0]["usageTypes"], json!(["Display"]));
        // the two-letter code only when asked
        assert!(location(&exact("house"), "us", LINE, false)["address"]
            .get("countryRegionIso2")
            .is_none());
        assert_eq!(
            location(&exact("interp"), "us", LINE, false)["geocodePoints"][0]["calculationMethod"],
            "Interpolation"
        );
    }

    #[test]
    fn the_neighbour_of_a_missing_number_is_the_street_and_keeps_no_number() {
        let r = location(&exact("near"), "us", LINE, false);
        assert_eq!(r["entityType"], "RoadBlock");
        assert_eq!(r["address"]["addressLine"], "Microsoft Way");
        assert_eq!(r["name"], "Microsoft Way, Redmond, WA, 98052");
        assert_eq!(r["confidence"], "Medium");
        assert_eq!(r["matchCodes"], json!(["UpHierarchy"]));
    }

    #[test]
    fn high_is_a_house_on_the_asked_street_in_a_named_place_only() {
        let of = |h: Hit, line: &str| {
            let (level, codes) = confidence(&h, Some(line));
            (level, codes.join("+"))
        };
        let line = LINE.unwrap();
        let got = |level: &'static str, codes: &str| (level, codes.to_string());
        assert_eq!(of(exact("house"), line), got("High", "Good"));
        assert_eq!(of(exact("interp"), line), got("High", "Good"));
        // no place named: one of the places with such a street
        assert_eq!(
            of(hit("house", vec!["street_exact"]), "1 Microsoft Way"),
            got("Medium", "Ambiguous")
        );
        assert_eq!(
            of(
                hit(
                    "house",
                    vec!["street_exact", "commune_exact", "ambiguous_far"]
                ),
                line
            ),
            got("Medium", "Ambiguous")
        );
        // another town written after the street is not the place of this answer
        assert_eq!(
            of(
                hit("house", vec!["street_exact"]),
                "1 Microsoft Way, Kassel"
            ),
            got("Medium", "Ambiguous")
        );
        // the town or the postcode of the answer written in the line is enough, without a flag of the engine
        for line in ["1 Microsoft Way; Redmond", "1 Microsoft Way, 98052"] {
            assert_eq!(
                of(hit("house", vec!["street_exact"]), line),
                got("High", "Good")
            );
        }
        // a corrected street is never High
        assert_eq!(
            of(hit("house", vec!["street_fuzzy", "commune_exact"]), line),
            got("Medium", "Good")
        );
        // what the engine calls weak is Low
        let mut weak = hit("house", vec!["street_fuzzy", "commune_exact"]);
        weak.confidence = 0.4;
        assert_eq!(of(weak, line), got("Low", "Good"));
        // a street for a numbered address went up the hierarchy; asked as a street it did not
        assert_eq!(of(exact("street"), line), got("Medium", "UpHierarchy"));
        assert_eq!(
            of(exact("street"), "Microsoft Way, Redmond"),
            got("Medium", "Good")
        );
        // a town asked on its own is Medium, a town for a numbered address Low
        let town = || {
            let mut h = hit("city", vec!["place_exact"]);
            h.street.clear();
            h
        };
        assert_eq!(of(town(), "Redmond, WA"), got("Medium", "Good"));
        assert_eq!(of(town(), "Redmond 98052"), got("Medium", "Good"));
        assert_eq!(of(town(), line), got("Low", "UpHierarchy"));
        let mut doubtful = town();
        doubtful.confidence = 0.2;
        assert_eq!(of(doubtful, "Redmond"), got("Low", "Good"));
    }

    #[test]
    fn a_point_answers_the_nearest_house_and_says_when_it_is_far() {
        assert_eq!(confidence(&exact("house"), None), ("High", vec!["Good"]));
        assert_eq!(
            confidence(&exact("approximate"), None),
            ("Low", vec!["UpHierarchy"])
        );
        assert_eq!(entity_type(&exact("approximate")), "Address");
    }

    #[test]
    fn entity_types_follow_the_match_level() {
        for (h, kind) in [
            (exact("house"), "Address"),
            (exact("interp"), "Address"),
            (exact("near"), "RoadBlock"),
            (exact("street"), "RoadBlock"),
            (
                hit("intersection", vec!["intersection"]),
                "RoadIntersection",
            ),
            (hit("city", vec!["place_exact"]), "PopulatedPlace"),
            (hit("city", vec!["postal_place"]), "Postcode1"),
            (hit("house", vec!["poi_layer"]), "PointOfInterest"),
        ] {
            assert_eq!(entity_type(&h), kind, "{}", h.precision);
        }
    }

    #[test]
    fn a_number_is_digits_that_are_neither_the_postcode_nor_part_of_the_street() {
        let mut h = exact("street");
        assert!(writes_a_number("12 Microsoft Way", &h));
        assert!(writes_a_number("Microsoft Way 12b, Redmond", &h));
        assert!(!writes_a_number("Microsoft Way, Redmond 98052", &h));
        assert!(!writes_a_number("Microsoft Way, 5th floor", &h));
        // another code than the answer's is a code all the same, not a house number
        assert!(!writes_a_number("Microsoft Way, Redmond 98053", &h));
        h.street = "Rue du 8 Mai".into();
        assert!(!writes_a_number("Rue du 8 Mai, Redmond", &h));
    }

    #[test]
    fn the_path_is_read_in_any_case_and_only_the_locations_path_is_ours() {
        assert_eq!(tail("/REST/v1/Locations"), Some(""));
        assert_eq!(tail("/rest/V1/locations/47.6,-122.1"), Some("47.6,-122.1"));
        assert_eq!(tail("/REST/v1/Locations/"), Some(""));
        assert_eq!(tail("/REST/v1/LocationsRecog/1,2"), None);
        assert_eq!(tail("/REST/v1/Imagery/Map"), None);
        assert_eq!(tail("/REST/v1/Location"), None);
        // a multi-byte character where the prefix ends is not a panic
        assert_eq!(tail("/REST/v1/Locationé"), None);
    }

    fn request(query: &[(&str, &str)]) -> Request {
        Request {
            method: "GET".into(),
            path: ROUTE.into(),
            query: query
                .iter()
                .map(|(k, v)| (k.to_string(), v.to_string()))
                .collect(),
            body: Vec::new(),
            authorization: None,
            headers: Vec::new(),
        }
    }

    #[test]
    fn the_request_is_a_query_fields_a_path_template_or_a_point() {
        let line = |text: &str, cc: Option<&str>| {
            Ok(Asked::Line(text.to_string(), cc.map(str::to_string)))
        };
        let none = request(&[]);
        assert_eq!(
            asked(&request(&[("Query", "1 Microsoft Way")]), ""),
            line("1 Microsoft Way", None)
        );
        assert_eq!(
            asked(
                &request(&[("q", "x"), ("countryRegion", "United States")]),
                ""
            ),
            line("x", Some("us"))
        );
        assert_eq!(
            asked(
                &request(&[
                    ("adminDistrict", "WA"),
                    ("postalCode", "98052"),
                    ("locality", "Redmond"),
                    ("addressLine", "1 Microsoft Way"),
                    ("CountryRegion", "US"),
                ]),
                ""
            ),
            line("1 Microsoft Way, Redmond, 98052, WA", Some("us"))
        );
        assert_eq!(
            asked(&none, "US/WA/98052/Redmond/1%20Microsoft%20Way"),
            line("1 Microsoft Way, Redmond, 98052, WA", Some("us"))
        );
        assert_eq!(
            asked(&none, "FR/-/Paris/8+rue%20de%20Rivoli"),
            line("8+rue de Rivoli, Paris", Some("fr"))
        );
        assert_eq!(asked(&none, "UK/SW1A%201AA"), line("SW1A 1AA", Some("gb")));
        assert_eq!(
            asked(&none, "1%20Microsoft%20Way%20Redmond"),
            line("1 Microsoft Way Redmond", None)
        );
        // a slash left raw in a query stays in it
        assert_eq!(asked(&none, "12/3%20Main%20St"), line("12/3 Main St", None));
        assert_eq!(
            asked(&none, "47.64054,-122.12934"),
            Ok(Asked::Point(47.64054, -122.12934))
        );
        // out of range is not a point
        assert_eq!(asked(&none, "147.6,12"), line("147.6,12", None));
        for empty in [
            asked(&none, ""),
            asked(&request(&[("query", " ")]), ""),
            asked(&request(&[("countryRegion", "US")]), ""),
            asked(&none, "US/-/-"),
            asked(&none, "%ff"),
        ] {
            assert!(empty.is_err(), "{empty:?}");
        }
    }

    #[test]
    fn the_script_wrapper_takes_a_name_and_nothing_else() {
        assert_eq!(wrap("a.b_1", None, "{}").as_deref(), Some("a.b_1({})"));
        assert_eq!(
            wrap("cb", Some("x\"),alert(1"), "{}").as_deref(),
            Some("cb({},\"x\\\"),alert(1\")")
        );
        for bad in ["alert(1)", "a b", "1x", "a..b", ""] {
            assert_eq!(wrap(bad, None, "{}"), None, "{bad}");
        }
    }
}
