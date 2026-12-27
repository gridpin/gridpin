//! `gridpin parse` and `gridpin same` on a two-street fixture sheet: the reading of a line, the level two
//! lines share, and the pairs file whose output keeps the input order and reports a bad line in place.
use std::path::PathBuf;
use std::process::Command;

mod support;
use support::Scratch;

const BIN: &str = env!("CARGO_BIN_EXE_gridpin");
const HDR: &str = "nom_voie_norm,code_insee,nom_commune_norm,code_postal,numero,rep,lon,lat,nom_voie,nom_commune\n";

fn sheet(name: &str) -> (Scratch, PathBuf) {
    sheet_of(
        name,
        "rue a,001,ville,10000,1,,7.420,43.730,Rue A,Ville\nrue a,001,ville,10000,3,,7.421,43.731,Rue A,Ville\n\
         rue b,001,ville,10000,1,,7.425,43.735,Rue B,Ville\n",
    )
}

fn sheet_of(name: &str, rows: &str) -> (Scratch, PathBuf) {
    let dir = Scratch::dir(&format!("compare-{name}"));
    let csv = dir.join("in.csv");
    std::fs::write(&csv, format!("{HDR}{rows}")).unwrap();
    let man = dir.join("m.json");
    std::fs::write(
        &man,
        r#"{"country":"mc","layer":"addresses","license":"t","source_release":"test"}"#,
    )
    .unwrap();
    let bin = dir.join("s.bin");
    let out = Command::new(BIN)
        .args([
            "build",
            csv.to_str().unwrap(),
            bin.to_str().unwrap(),
            "--meta",
            man.to_str().unwrap(),
        ])
        .output()
        .unwrap();
    assert!(
        out.status.success(),
        "build failed: {}",
        String::from_utf8_lossy(&out.stderr)
    );
    (dir, bin)
}

fn json(args: &[&str]) -> serde_json::Value {
    let out = Command::new(BIN).args(args).output().unwrap();
    assert!(
        out.status.success(),
        "{args:?}: {}",
        String::from_utf8_lossy(&out.stderr)
    );
    serde_json::from_slice(&out.stdout).unwrap()
}

#[test]
fn parse_prints_the_first_reading_and_the_answer() {
    let (_dir, bin) = sheet("parse");
    let r = json(&["parse", bin.to_str().unwrap(), "rue a 3 ville"]);
    assert_eq!(r["house_number"], 3);
    assert_eq!(r["words"], "rue a ville");
    assert_eq!(r["answer"]["housenumber"], "3");
}

#[test]
fn same_prints_the_shared_level() {
    let (_dir, bin) = sheet("same");
    let s = bin.to_str().unwrap();
    assert_eq!(
        json(&["same", s, "rue a 1 ville", "Rue A 1, Ville"])["level"],
        "house"
    );
    assert_eq!(
        json(&["same", s, "rue a 1 ville", "rue a 3 ville"])["level"],
        "street"
    );
    assert_eq!(
        json(&["same", s, "rue a 1 ville", "rue b 1 ville"])["level"],
        "commune"
    );
    let none = json(&["same", s, "rue a 1 ville", "zzzz qqqq"]);
    assert_eq!(
        (none["level"].as_str(), none["text"].as_str()),
        (Some("unknown"), Some("different_text"))
    );
}

#[test]
fn two_lines_without_a_town_are_one_house_only_on_a_sheet_of_one_town() {
    let (_dir, one) = sheet("one-town");
    let s = one.to_str().unwrap();
    let same = json(&["same", s, "rue a 1", "Rue A, 1"]);
    assert_eq!(
        (same["level"].as_str(), same["a"]["place"].as_bool()),
        (Some("house"), Some(true))
    );
    let (_dir, two) = sheet_of(
        "two-towns",
        "rue a,001,ville,10000,1,,7.420,43.730,Rue A,Ville\nrue a,002,bourg,20000,1,,7.500,43.800,Rue A,Bourg\n",
    );
    let s = two.to_str().unwrap();
    let same = json(&["same", s, "rue a 1", "Rue A, 1"]);
    assert_eq!(same["level"], "unknown");
    assert_eq!(same["text"], "same_text");
    assert_eq!(same["a"]["place"], false);
    assert!(same["reason"]
        .as_str()
        .unwrap()
        .contains("names no town or postcode"));
    // one side with the town confirms nothing about the other
    assert_eq!(
        json(&["same", s, "rue a 1", "Rue A 1, Ville"])["level"],
        "unknown"
    );
    // the town or the postcode is enough
    assert_eq!(
        json(&["same", s, "rue a 1 bourg", "Rue A 1, 20000"])["level"],
        "house"
    );
    assert_eq!(
        json(&["same", s, "rue a 1 bourg", "Rue A 1, 10000"])["level"],
        "different"
    );
    // a line without an answer says nothing of a place
    assert!(json(&["parse", s, "zzzz qqqq"]).get("place").is_none());
}

#[test]
fn the_pairs_file_keeps_its_order_and_reports_a_bad_line_in_place() {
    let (dir, bin) = sheet("pairs");
    let input = dir.join("pairs.jsonl");
    let output = dir.join("out.jsonl");
    std::fs::write(
        &input,
        "{\"a\":\"rue a 1 ville\",\"b\":\"rue a 3 ville\"}\n{\"a\":\"only one\"}\n{\"a\":\"rue a 1 ville\",\"b\":\"rue a 1 ville\"}\n",
    )
    .unwrap();
    let out = Command::new(BIN)
        .args([
            "same",
            bin.to_str().unwrap(),
            input.to_str().unwrap(),
            output.to_str().unwrap(),
            "--pairs",
        ])
        .output()
        .unwrap();
    assert!(
        out.status.success(),
        "{}",
        String::from_utf8_lossy(&out.stderr)
    );
    let rows: Vec<serde_json::Value> = std::fs::read_to_string(&output)
        .unwrap()
        .lines()
        .map(|l| serde_json::from_str(l).unwrap())
        .collect();
    assert_eq!(rows.len(), 3);
    assert_eq!(rows[0]["level"], "street");
    assert!(rows[1]["error"].as_str().unwrap().contains("\"a\""));
    assert_eq!(rows[2]["level"], "house");
}

#[test]
fn exists_says_yes_maybe_or_no_with_the_reason() {
    let (_dir, bin) = sheet("exists");
    let s = bin.to_str().unwrap();
    let e = |q: &str| {
        let v = json(&["exists", s, q]);
        (
            v["exists"].as_str().unwrap().to_string(),
            v["reason"].as_str().unwrap().to_string(),
        )
    };
    let pair = |a: &str, b: &str| (a.to_string(), b.to_string());
    assert_eq!(e("rue a 1, ville"), pair("yes", "house_found"));
    assert_eq!(e("rue a 999, ville"), pair("no", "number_not_on_street"));
    assert_eq!(e("rue a, ville"), pair("maybe", "no_number"));
    assert_eq!(e("xyzzy plugh 5"), pair("no", "empty"));
}

/// A list must say what one address says: the row of a line without an answer had empty `gp_exists` cells, and an
/// address the sheet does not have looked like a row that was not checked (17.12.2026).
#[test]
fn batch_with_exists_gives_every_row_the_verdict_of_exists() {
    let (dir, bin) = sheet("exists-batch");
    let s = bin.to_str().unwrap();
    let lines = ["rue a 1, ville", "zzqx wwvk 7, ville", "rue a 2, ville", ""];
    let mut text = String::from("id,address\n");
    for (i, l) in lines.iter().enumerate() {
        text.push_str(&format!("{i},\"{l}\"\n"));
    }
    let input = dir.join("list.csv");
    std::fs::write(&input, text).unwrap();
    for strict in [false, true] {
        let out = dir.join(format!("out-{strict}.csv"));
        let mut cmd = Command::new(BIN);
        cmd.args(["batch", s, input.to_str().unwrap(), out.to_str().unwrap()]);
        cmd.args(["--with", "exists,verdict"]);
        if strict {
            cmd.arg("--strict");
        }
        let run = cmd.output().unwrap();
        assert!(
            run.status.success(),
            "{}",
            String::from_utf8_lossy(&run.stderr)
        );
        let mut r = csv::Reader::from_path(&out).unwrap();
        let head = r.headers().unwrap().clone();
        let at = |name: &str| head.iter().position(|h| h == name).unwrap();
        let rows: Vec<_> = r.records().map(|r| r.unwrap()).collect();
        for (line, row) in lines.iter().zip(&rows) {
            let one = json(&["exists", s, line]);
            assert_eq!(
                (&row[at("gp_exists")], &row[at("gp_exists_reason")]),
                (
                    one["exists"].as_str().unwrap(),
                    one["reason"].as_str().unwrap()
                ),
                "strict={strict}: {line:?}"
            );
        }
        // the line without an answer keeps the rest of its cells empty: there is no point and no field to judge
        assert_eq!(&rows[1][at("gp_exists")], "no");
        assert_eq!(&rows[1][at("gp_lat")], "");
        assert_eq!(&rows[1][at("gp_verdict_street")], "");
        if strict {
            // dropped by --strict, yet the number stands between two known houses: not a "no"
            assert_eq!(&rows[2][at("gp_lat")], "", "the fixture must be dropped");
            assert_eq!(&rows[2][at("gp_exists")], "maybe");
        }
    }
}

#[test]
fn exists_says_wrong_city_when_the_street_is_in_another_town_than_the_named_one() {
    let dir = Scratch::dir("exists-city");
    let csv = dir.join("in.csv");
    std::fs::write(
        &csv,
        format!("{HDR}avenue du port,002,bourg,20000,1,,7.500,43.800,Avenue du Port,Bourg\nrue des lilas,001,ville,10000,1,,7.420,43.730,Rue des Lilas,Ville\n"),
    )
    .unwrap();
    let man = dir.join("m.json");
    std::fs::write(
        &man,
        r#"{"country":"mc","layer":"addresses","license":"t","source_release":"test"}"#,
    )
    .unwrap();
    let bin = dir.join("s.bin");
    assert!(Command::new(BIN)
        .args([
            "build",
            csv.to_str().unwrap(),
            bin.to_str().unwrap(),
            "--meta",
            man.to_str().unwrap()
        ])
        .status()
        .unwrap()
        .success());
    let v = json(&["exists", bin.to_str().unwrap(), "rue des lilas 1, bourg"]);
    assert_eq!(
        (v["exists"].as_str(), v["reason"].as_str()),
        (Some("no"), Some("wrong_city")),
        "{v}"
    );
}

#[test]
fn explain_names_the_reading_the_verdicts_and_the_candidates_or_the_reason_of_a_silence() {
    let (_dir, bin) = sheet("explain");
    let s = bin.to_str().unwrap();
    let text = |q: &str| {
        let out = Command::new(BIN).args(["explain", s, q]).output().unwrap();
        assert!(out.status.success());
        String::from_utf8(out.stdout).unwrap()
    };
    let t = text("rue a 3 ville");
    assert!(
        t.contains("street: confirmed") && t.contains("number: confirmed"),
        "{t}"
    );
    assert!(t.contains("1. Rue A 3, Ville (house)"), "{t}");
    let two = text("rue 1 ville");
    assert!(
        two.contains("1. Rue ") && two.contains("2. Rue ") && two.contains("lost on"),
        "candidates: {two}"
    );
    let silent = text("xyzzy plugh 999");
    assert!(silent.contains("No answer: "), "{silent}");
    let j = json(&["explain", s, "rue a 3 ville", "--format", "json"]);
    assert_eq!(j["exists"]["exists"], "yes");
    assert_eq!(j["reading"]["house_number"], 3);
}

fn build_rows(name: &str, rows: &str) -> (Scratch, PathBuf) {
    let dir = Scratch::dir(name);
    let csv = dir.join("in.csv");
    std::fs::write(&csv, format!("{HDR}{rows}")).unwrap();
    let man = dir.join("m.json");
    std::fs::write(
        &man,
        r#"{"country":"it","layer":"addresses","license":"t","source_release":"test"}"#,
    )
    .unwrap();
    let bin = dir.join("s.bin");
    assert!(Command::new(BIN)
        .args([
            "build",
            csv.to_str().unwrap(),
            bin.to_str().unwrap(),
            "--meta",
            man.to_str().unwrap()
        ])
        .status()
        .unwrap()
        .success());
    (dir, bin)
}

#[test]
fn an_exonym_names_the_local_town_only_when_the_sheet_has_no_town_of_that_name() {
    let zaragoza = "calle mayor,001,zaragoza,50001,1,,-0.88,41.65,Calle Mayor,Zaragoza\n";
    let saragossa = "calle mayor,002,saragossa,30100,1,,-97.5,30.9,Calle Mayor,Saragossa\n";
    let (_d, both) = build_rows("exonym", &format!("{zaragoza}{saragossa}"));
    // a commune "Saragossa" of its own: the name is read as written
    let q = "Calle Mayor 1, Saragossa";
    assert_eq!(
        json(&["query", both.to_str().unwrap(), q])["commune"],
        "Saragossa"
    );
    // no commune "Saragossa": the exonym names Zaragoza
    // and Huesca has a Calle Mayor 1 too: without the exonym the town named would not choose
    let huesca = "calle mayor,003,huesca,22001,1,,-0.41,42.14,Calle Mayor,Huesca\n";
    let zaragoza_last = "calle mayor,009,zaragoza,50001,1,,-0.88,41.65,Calle Mayor,Zaragoza\n";
    let (_d2, only) = build_rows("exonym2", &format!("{huesca}{zaragoza_last}"));
    assert_eq!(
        json(&["query", only.to_str().unwrap(), q])["commune"],
        "Zaragoza"
    );
    // a query that is only the exonym names the local town too ("Brussels", Belgium, 28.11.2026), and only where
    // the sheet has no town of that name
    assert_eq!(
        json(&["query", only.to_str().unwrap(), "Saragossa"])["commune"],
        "Zaragoza"
    );
    assert_eq!(
        json(&["query", both.to_str().unwrap(), "Saragossa"])["commune"],
        "Saragossa"
    );
}

/// Revision 0.9.0,(E1): "majorca → palma" put every address of the island in Palma ("Carrer de sa Lluna 5,
/// Sóller, Majorca" → a house 16 km away). The table holds towns only; these islands and regions are the ones people
/// write as the last segment of an address in the languages of the table.
#[test]
fn the_exonym_table_holds_towns_not_islands_or_regions() {
    let table = include_str!("../src/exonyms.tsv");
    let names: Vec<String> = table
        .lines()
        .filter(|l| !l.starts_with('#'))
        .filter_map(|l| l.split_once('\t'))
        .flat_map(|(e, local)| [e.to_lowercase(), local.to_lowercase()])
        .collect();
    for place in [
        "majorca",
        "mallorca",
        "minorca",
        "menorca",
        "ibiza",
        "tenerife",
        "sicily",
        "sicilia",
        "sardinia",
        "sardegna",
        "corsica",
        "corse",
        "crete",
        "bavaria",
        "bayern",
        "tuscany",
        "toscana",
        "catalonia",
        "cataluña",
        "andalusia",
        "andalucía",
        "brittany",
        "bretagne",
        "normandy",
        "flanders",
        "lombardy",
        "lombardia",
        "saxony",
        "sachsen",
        "galicia",
        "vojvodina",
    ] {
        assert!(!names.contains(&place.to_string()), "{place} is not a town");
    }
    // the near miss: a town of the same table stays
    assert!(names.contains(&"zaragoza".to_string()));
}

#[test]
fn an_island_written_last_does_not_pull_the_house_into_one_town_of_it() {
    // the street in Sóller and in Palma: "…, Majorca" names neither, so it must not choose Palma
    let soller = "carrer de sa lluna,001,soller,07100,5,,2.715,39.767,Carrer de sa Lluna,Sóller\n";
    let palma = "carrer de sa lluna,002,palma,07001,5,,2.650,39.570,Carrer de sa Lluna,Palma\n";
    let (_d, bin) = build_rows("exonym-island", &format!("{soller}{palma}"));
    let out = Command::new(BIN)
        .args([
            "query",
            bin.to_str().unwrap(),
            "Carrer de sa Lluna 5, Majorca",
            "-k",
            "1",
        ])
        .output()
        .unwrap();
    let text = String::from_utf8_lossy(&out.stdout);
    if let Ok(v) = serde_json::from_str::<serde_json::Value>(text.trim()) {
        assert!(
            !v["flags"]
                .as_array()
                .unwrap()
                .iter()
                .any(|f| f == "commune_exact")
                || v["commune"] != "Palma",
            "the island read as Palma: {v}"
        );
    }
    // the near miss: an exonym of a town still names it
    let q = json(&[
        "query",
        bin.to_str().unwrap(),
        "Carrer de sa Lluna 5, Palma",
    ]);
    assert_eq!(q["commune"], "Palma");
}

#[test]
fn a_sheet_from_bytes_answers_as_the_same_sheet_from_its_file() {
    let (_dir, bin) = sheet("from-bytes");
    let file = gridpin::query::Index::open_address(&bin).unwrap();
    let bytes = gridpin::query::Index::from_bytes(std::fs::read(&bin).unwrap(), "s.bin").unwrap();
    for q in ["rue a 1 ville", "rue a 3 ville", "rue 1 ville", "xyzzy"] {
        let a = serde_json::to_string(&gridpin::query::query_cascade(&file, None, q, 3)).unwrap();
        let b = serde_json::to_string(&gridpin::query::query_cascade(&bytes, None, q, 3)).unwrap();
        assert_eq!(a, b, "{q}");
    }
    assert!(gridpin::query::Index::from_bytes(vec![0; 16], "broken.bin").is_err());
}

#[test]
fn exists_counts_a_district_house_for_the_city_the_sheet_records_by_districts() {
    // "Berlin" holds a handful of houses, its district Mitte thousands; the house of the district,
    // 5 km from the city's point, is in the city named. Next to it, a town of its own stays wrong_city (test above).
    let dir = Scratch::dir("exists-districts");
    let csv = dir.join("in.csv");
    std::fs::write(
        &csv,
        format!(
            "{HDR}place de la ville,001,grande ville,10000,1,,7.420,43.730,Place de la Ville,Grande Ville\n\
             rue du quartier,002,quartier,10001,1,,7.420,43.775,Rue du Quartier,Quartier\n\
             rue du quartier,002,quartier,10001,2,,7.4205,43.775,Rue du Quartier,Quartier\n\
             rue du quartier,002,quartier,10001,3,,7.421,43.775,Rue du Quartier,Quartier\n\
             rue lointaine,003,lointain,20000,1,,7.420,44.200,Rue Lointaine,Lointain\n\
             rue lointaine,003,lointain,20000,2,,7.4205,44.200,Rue Lointaine,Lointain\n"
        ),
    )
    .unwrap();
    let man = dir.join("m.json");
    std::fs::write(
        &man,
        r#"{"country":"mc","layer":"addresses","license":"t","source_release":"test"}"#,
    )
    .unwrap();
    let bin = dir.join("s.bin");
    assert!(Command::new(BIN)
        .args([
            "build",
            csv.to_str().unwrap(),
            bin.to_str().unwrap(),
            "--meta",
            man.to_str().unwrap()
        ])
        .status()
        .unwrap()
        .success());
    let v = json(&[
        "exists",
        bin.to_str().unwrap(),
        "rue du quartier 2, grande ville",
    ]);
    assert_eq!(
        (v["exists"].as_str(), v["reason"].as_str()),
        (Some("yes"), Some("house_found")),
        "{v}"
    );
    // a bigger commune 52 km away is not a district of the city (the engine drops it before exists sees it)
    let far = json(&[
        "exists",
        bin.to_str().unwrap(),
        "rue lointaine 1, grande ville",
    ]);
    assert_eq!(far["exists"].as_str(), Some("no"), "{far}");
}

#[test]
fn exists_does_not_confirm_a_house_when_the_named_town_is_not_on_the_sheet() {
    // "Sparkassenstraße 5, 80331 München" on a sheet without Bavaria answered a house 500 km away
    let (_dir, bin) = sheet("exists-unknown-town");
    let s = bin.to_str().unwrap();
    let v = json(&["exists", s, "rue a 1, lointainville"]);
    assert_eq!(
        (v["exists"].as_str(), v["reason"].as_str()),
        (Some("maybe"), Some("town_not_on_sheet")),
        "{v}"
    );
    // the postcode of the line places the house: then the house is enough
    let v = json(&["exists", s, "rue a 1, 10000 lointainville"]);
    assert_eq!(v["exists"], "yes", "{v}");
    // the near miss: the town of the sheet
    let v = json(&["exists", s, "rue a 1, ville"]);
    assert_eq!(v["exists"], "yes", "{v}");
}

/// A sheet for the forms of a named town (revision of 0.9.0): "Grande Ville" with a few houses, a bigger commune
/// "Voisin" 21 km away, "Sarstedt, Stadt" (a commune whose name holds a comma) and "Quartier" 5 km from the city.
fn towns_sheet(name: &str) -> (Scratch, PathBuf) {
    let dir = Scratch::dir(&format!("exists-towns-{name}"));
    let mut rows = vec![
        "place de la ville,001,grande ville,10000,1,,7.420,43.730,Place de la Ville,Grande Ville".to_string(),
        "rue du quartier,002,quartier,10001,1,,7.420,43.775,Rue du Quartier,Quartier".to_string(),
        "rue du quartier,002,quartier,10001,2,,7.4205,43.775,Rue du Quartier,Quartier".to_string(),
        "rue du quartier,002,quartier,10001,3,,7.421,43.775,Rue du Quartier,Quartier".to_string(),
        "rue de la gare,005,sarstedt stadt,30000,4,,7.900,44.500,Rue de la Gare,\"Sarstedt, Stadt\"".to_string(),
        // "Stadt" alone names a commune's start: without reading "Sarstedt, Stadt" as one name it would be the town
        "rue du lac,006,stadt am see,40000,1,,8.300,45.000,Rue du Lac,Stadt am See".to_string(),
        // a commune of two letters, the way a state code is written
        "rue de ab,009,ab,70000,1,,9.500,46.000,Rue de AB,AB".to_string(),
    ];
    for n in 1..=6 {
        rows.push(format!(
            "rue voisine,003,voisin,20000,{n},,{:.4},43.920,Rue Voisine,Voisin",
            7.420 + f64::from(n) * 0.0005
        ));
    }
    rows.sort();
    std::fs::write(dir.join("in.csv"), format!("{HDR}{}\n", rows.join("\n"))).unwrap();
    let man = dir.join("m.json");
    std::fs::write(
        &man,
        r#"{"country":"mc","layer":"addresses","license":"t","source_release":"test"}"#,
    )
    .unwrap();
    let bin = dir.join("s.bin");
    let out = Command::new(BIN)
        .args([
            "build",
            dir.join("in.csv").to_str().unwrap(),
            bin.to_str().unwrap(),
            "--meta",
            man.to_str().unwrap(),
        ])
        .output()
        .unwrap();
    assert!(
        out.status.success(),
        "{}",
        String::from_utf8_lossy(&out.stderr)
    );
    (dir, bin)
}

#[test]
fn exists_reads_the_town_in_the_forms_people_write_it() {
    let (_dir, bin) = towns_sheet("forms");
    let s = bin.to_str().unwrap();
    let e = |q: &str| {
        let v = json(&["exists", s, q]);
        format!(
            "{} {}",
            v["exists"].as_str().unwrap(),
            v["reason"].as_str().unwrap()
        )
    };
    // a district 5 km from the city: in the city
    assert_eq!(e("rue du quartier 1, grande ville"), "yes house_found");
    // a bigger commune 21 km away is not a district of it: the engine's own test reaches 25 km
    assert_eq!(e("rue voisine 1, grande ville"), "no wrong_city");
    // the town before its district ("Köln-Nippes")
    assert_eq!(e("rue voisine 1, voisin-centre"), "yes house_found");
    // a commune whose name holds a comma: two segments are one town
    assert_eq!(e("rue de la gare 4, sarstedt, stadt"), "yes house_found");
}

#[test]
fn iso20022_takes_the_named_town_not_the_house_elsewhere() {
    let (_dir, bin) = towns_sheet("iso");
    let s = bin.to_str().unwrap();
    let iso = |q: &str| json(&["format", s, q, "--out", "iso20022"]);
    // the house of Voisin for a line naming Grande Ville: hybrid in the town the line names
    let v = iso("rue voisine 1, grande ville");
    assert_eq!(
        (v["mode"].as_str(), v["PstlAdr"]["TwnNm"].as_str()),
        (Some("hybrid"), Some("grande ville")),
        "{v}"
    );
    assert!(v["PstlAdr"].get("StrtNm").is_none(), "{v}");
    // the house with another postcode than the line's: exists maybe, so not structured
    let p = iso("rue voisine 1, 20001 voisin");
    assert_eq!(p["exists"]["reason"], "postcode_differs", "{p}");
    assert_eq!(p["mode"], "hybrid", "{p}");
    // a two-letter segment is a state code, never TwnNm, even when a commune of the sheet spells it
    let w = iso("rue inconnue 5, grande ville, AB 10000");
    assert_eq!(w["PstlAdr"]["TwnNm"], "grande ville", "{w}");
}

/// Revision 0.9.0: "The line was read as…" described the first reading tried, so the town was always "not named"
/// next to "city: confirmed". The reading named is the one that agrees with the answer.
/// "Chicago, Illinois": the state written in full opens the name of another town (Illinois City); the segment before
/// it names the town, and the state stays a town only when nothing before it is one.
#[test]
fn exists_reads_a_state_written_in_full_as_the_state_when_a_town_stands_before_it() {
    let rules = concat!(env!("CARGO_MANIFEST_DIR"), "/../rules/us");
    if !std::path::Path::new(rules).is_dir() {
        eprintln!("skipped: no rules/us in this tree (it is not part of the public export)");
        return;
    }
    let dir = Scratch::dir("exists-state");
    let csv = dir.join("in.csv");
    std::fs::write(
        &csv,
        format!(
            "{HDR}rock street,002,illinois city,61259,5,,-90.900,41.390,Rock Street,Illinois City\n\
             south wacker drive,001,chicago,60606,233,,-87.636,41.879,South Wacker Drive,Chicago\n"
        ),
    )
    .unwrap();
    let man = dir.join("m.json");
    std::fs::write(
        &man,
        r#"{"country":"us","layer":"addresses","license":"t","source_release":"test"}"#,
    )
    .unwrap();
    let bin = dir.join("s.bin");
    assert!(Command::new(BIN)
        .args([
            "build",
            csv.to_str().unwrap(),
            bin.to_str().unwrap(),
            "--meta",
            man.to_str().unwrap(),
            "--rules",
            rules,
        ])
        .status()
        .unwrap()
        .success());
    let exists = |q: &str| {
        let v = json(&["exists", bin.to_str().unwrap(), q]);
        v["reason"].as_str().unwrap().to_owned()
    };
    for q in [
        "233 South Wacker Drive, Chicago, IL 60606",
        "233 South Wacker Drive, Chicago, Illinois",
        "233 South Wacker Drive, Chicago, Illinois 60606",
    ] {
        assert_eq!(exists(q), "house_found", "{q}");
    }
    // the town of that name is still a town: the house of another one is not confirmed there
    assert_ne!(
        exists("233 South Wacker Drive, Illinois City, Illinois"),
        "house_found"
    );
}

/// "Mejlgade 35B, 2. tv": the number of the floor is not the number asked for.
#[test]
fn exists_reads_the_house_number_not_the_floor() {
    let rules = concat!(env!("CARGO_MANIFEST_DIR"), "/../rules/dk");
    if !std::path::Path::new(rules).is_dir() {
        eprintln!("skipped: no rules/dk in this tree (it is not part of the public export)");
        return;
    }
    let dir = Scratch::dir("exists-floor");
    let csv = dir.join("in.csv");
    std::fs::write(
        &csv,
        format!("{HDR}mejlgade,001,aarhus c,8000,35,b,10.210,56.160,Mejlgade,Aarhus C\n"),
    )
    .unwrap();
    let man = dir.join("m.json");
    std::fs::write(
        &man,
        r#"{"country":"dk","layer":"addresses","license":"t","source_release":"test"}"#,
    )
    .unwrap();
    let bin = dir.join("s.bin");
    let built = Command::new(BIN)
        .args(["build", csv.to_str().unwrap(), bin.to_str().unwrap()])
        .args(["--meta", man.to_str().unwrap(), "--rules", rules])
        .status()
        .unwrap();
    assert!(built.success());
    let exists = |q: &str| {
        let v = json(&["exists", bin.to_str().unwrap(), q]);
        v["reason"].as_str().unwrap().to_owned()
    };
    for q in [
        "Mejlgade 35B, 8000 Aarhus C",
        "Mejlgade 35B, 2. tv, 8000 Aarhus C",
        "Mejlgade 35B 1. sal, 8000 Aarhus C",
        "Mejlgade 35B, st. th, 8000 Aarhus C",
        "8000 Aarhus C, Mejlgade 35B",
        "8000 Aarhus C Mejlgade 35B",
    ] {
        assert_eq!(exists(q), "house_found", "{q}");
    }
    // the short and the definite form of the type, with the rule pack of the sheet
    for q in ["Mejlg. 35B, 8000 Aarhus C", "Mejlgaden 35B, 8000 Aarhus C"] {
        let v = json(&["query", bin.to_str().unwrap(), q]);
        assert_eq!(v["housenumber"], "35b", "{q}: {v}");
    }
    // another house with a floor is still another house
    assert_ne!(exists("Mejlgade 99, 2. tv, 8000 Aarhus C"), "house_found");
}

/// A sheet without floor words of its own: "18 Rue Eugène Sue, 2e étage" answered house 2 of the street as an exact
/// house, and the verdict of a house with a letter read the floor ("23A, 2. OG": no such number).
#[test]
fn a_floor_is_not_the_house_on_a_sheet_without_floor_words() {
    let (_dir, bin) = sheet_of(
        "floor-any-sheet",
        "rue eugene sue,001,paris,75018,2,,2.340,48.890,Rue Eugène Sue,Paris\n\
         rue eugene sue,001,paris,75018,18,,2.350,48.892,Rue Eugène Sue,Paris\n\
         rue eugene sue,001,paris,75018,23,a,2.352,48.893,Rue Eugène Sue,Paris\n",
    );
    let b = bin.to_str().unwrap();
    for (q, number) in [
        ("18 Rue Eugène Sue, 2e étage, 75018 Paris", "18"),
        ("23A Rue Eugène Sue, 2. OG, 75018 Paris", "23a"),
        ("23A Rue Eugène Sue, Level 2, 75018 Paris", "23a"),
    ] {
        let v = json(&["query", b, q]);
        assert_eq!(v["housenumber"], number, "{q}: {v}");
        assert_eq!(json(&["exists", b, q])["reason"], "house_found", "{q}");
    }
    // the place written first: the code is not the house asked for, and the town is read (19.12.2026)
    for q in [
        "75018 Paris, 18 Rue Eugène Sue",
        "75018 Paris, Rue Eugène Sue 23A",
        "75 018 Paris, 18 Rue Eugène Sue",
    ] {
        assert_eq!(json(&["exists", b, q])["reason"], "house_found", "{q}");
    }
    // a house number and a street named first are no place
    let v = json(&["exists", b, "7501 Rue Eugène Sue, Paris 18"]);
    assert_ne!(v["exists"], "yes", "{v}");
    let v = json(&["exists", b, "75018 Paris, 99 Rue Eugène Sue"]);
    assert_ne!(v["exists"], "yes", "{v}");
    // a house that is not there stays "no" with its floor
    let v = json(&["exists", b, "99 Rue Eugène Sue, 2e étage, 75018 Paris"]);
    assert_ne!(v["exists"], "yes", "{v}");
}

#[test]
fn explain_names_the_reading_that_gave_the_answer() {
    let (_dir, bin) = sheet("explain-reading");
    let s = bin.to_str().unwrap();
    for q in ["rue a 3, ville", "rue a 3 ville", "Rue A 3, Ville"] {
        let j = json(&["explain", s, q, "--format", "json"]);
        assert_eq!(j["reading"]["answered_by"], "answer", "{q}: {j}");
        assert_eq!(j["reading"]["town"], "ville", "{q}: {}", j["reading"]);
        assert_eq!(j["reading"]["house_number"], 3, "{q}");
        let out = Command::new(BIN).args(["explain", s, q]).output().unwrap();
        let t = String::from_utf8(out.stdout).unwrap();
        assert!(t.contains("town \"ville\""), "{q}: {t}");
        assert!(!t.contains("\"null\""), "{q}: {t}");
    }
    // no answer: the first reading, and an empty field is said, not printed as null
    let none = Command::new(BIN)
        .args(["explain", s, "xyzzy plugh 999"])
        .output()
        .unwrap();
    let t = String::from_utf8(none.stdout).unwrap();
    assert!(!t.contains("null"), "{t}");
}
