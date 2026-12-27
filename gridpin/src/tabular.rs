//! CSV and TSV for `gridpin batch`: the input file comes back with its own columns plus `gp_*` answer columns.
//!
//! JSONL stays the default and is handled in `main.rs` unchanged; this module only takes over when the input
//! is a `.csv` / `.tsv` / `.tab` file or `--format csv|tsv` is given. Rows are read in windows (the same
//! bound on memory as the JSONL path) and written in input order; a row without an address keeps its place
//! with empty answer columns, so N rows in always gives N rows out (one per candidate with `-k` > 1).

use std::io::Write;
use std::path::Path;

use anyhow::{anyhow, bail, Context, Result};

use crate::aliases::{self, Aliases};
use crate::query::{hit_is_weak, match_level, Hit};

/// Answer columns appended to every row; the same names `gp_geocode_df` adds in the R package.
pub const GP_COLUMNS: [&str; 12] = [
    "gp_lat",
    "gp_lon",
    "gp_precision",
    "gp_confidence",
    "gp_weak",
    "gp_street",
    "gp_housenumber",
    "gp_postcode",
    "gp_commune",
    "gp_region",
    "gp_match_level",
    "gp_match_status",
];

/// `gp_match_status` of a row without an answer; every other answer column stays empty there.
const UNMATCHED: &str = "U";

/// Header names taken as the address column when `--column` is not given (case-insensitive).
const ADDRESS_NAMES: [&str; 3] = ["address", "query", "q"];

/// Headers taken as coordinates (case-insensitive), here and in `gridpin nearest` and `join`.
/// The lines `gridpin list`, `export`, `sample` and `stats` write above the header of a CSV: the licence travels with
/// the addresses. A table read back skips exactly these at its top and nothing else.
pub const LICENCE_LINES: [&str; 2] = ["# license: ", "# attribution: "];

/// Open a table for reading, past the licence lines GridPin writes above the header, so the output of `sample`,
/// `list` or `export` is the input of `batch`, `nearest`, `join` and `bench` as it is.
pub fn open_table(path: &Path) -> Result<std::io::BufReader<std::fs::File>> {
    use std::io::BufRead;
    let file =
        std::fs::File::open(path).with_context(|| format!("cannot open {}", path.display()))?;
    let mut reader = std::io::BufReader::new(file);
    loop {
        let head = reader.fill_buf()?;
        if !LICENCE_LINES.iter().any(|p| head.starts_with(p.as_bytes())) {
            return Ok(reader);
        }
        reader.read_until(b'\n', &mut Vec::new())?;
    }
}

pub const LAT_NAMES: [&str; 2] = ["lat", "latitude"];
pub const LON_NAMES: [&str; 3] = ["lon", "lng", "longitude"];

/// The first header with one of these names.
pub fn coordinate_column(headers: &csv::StringRecord, names: &[&str]) -> Option<usize> {
    headers
        .iter()
        .position(|h| names.iter().any(|n| h.trim().eq_ignore_ascii_case(n)))
}

/// Rows per window, as on the JSONL path.
const WINDOW: usize = 65_536;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Format {
    Jsonl,
    Csv,
    Tsv,
}

impl Format {
    /// `--format` value, or the input extension: `.csv` -> CSV, `.tsv`/`.tab` -> TSV, anything else -> JSONL
    /// (every input that worked before this module keeps working as JSONL).
    pub fn of_input(explicit: Option<&str>, path: &Path) -> Result<Format> {
        match explicit {
            Some(name) => Format::parse(name),
            None => Ok(
                match path
                    .extension()
                    .and_then(|e| e.to_str())
                    .map(str::to_ascii_lowercase)
                    .as_deref()
                {
                    Some("csv") => Format::Csv,
                    Some("tsv") | Some("tab") => Format::Tsv,
                    _ => Format::Jsonl,
                },
            ),
        }
    }

    pub fn parse(name: &str) -> Result<Format> {
        match name.to_ascii_lowercase().as_str() {
            "jsonl" => Ok(Format::Jsonl),
            "csv" => Ok(Format::Csv),
            "tsv" => Ok(Format::Tsv),
            other => {
                bail!("unknown format {other:?}: use jsonl, csv or tsv (an input may also be list)")
            }
        }
    }

    fn default_delimiter(self) -> u8 {
        if self == Format::Tsv {
            b'\t'
        } else {
            b','
        }
    }
}

/// What the lines of a table input are.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Lines {
    /// a header, then the rows
    Header,
    /// rows from the first line on; the columns are called "Column 1", "Column 2"... and are named by number
    NoHeader,
    /// one address per line, its commas and tabs part of the address
    List,
}

/// Whether a `.txt` input is a list of addresses: it is, unless its first line is a JSON object (a JSONL file under
/// another name, read as such before this) or holds a tab (a table, and which one the caller has to say).
pub fn is_address_list(path: &Path) -> Result<bool> {
    use std::io::BufRead;
    if !path
        .extension()
        .and_then(|e| e.to_str())
        .is_some_and(|e| e.eq_ignore_ascii_case("txt"))
    {
        return Ok(false);
    }
    for line in open_table(path)?.split(b'\n') {
        let line = line?;
        let line = line
            .strip_prefix(b"\xef\xbb\xbf")
            .unwrap_or(&line)
            .trim_ascii();
        if line.is_empty() {
            continue;
        }
        if line.contains(&b'\t') {
            bail!(
                "{} holds tabs: pass --format tsv for a table, or --format list for one address per line",
                path.display()
            );
        }
        return Ok(!line.starts_with(b"{"));
    }
    Ok(false)
}

/// The line of a list as its address: trimmed, and without the quotes a spreadsheet puts around a cell with commas.
fn list_line(line: &str) -> String {
    let line = line.trim();
    match line.strip_prefix('"').and_then(|l| l.strip_suffix('"')) {
        Some(inner) if !inner.replace("\"\"", "").contains('"') => inner.replace("\"\"", "\""),
        _ => line.to_string(),
    }
}

/// Under `--no-header` a column is named by its number: "2,3" or "street=2,number=3" with the names `run` gave them.
fn by_number(headers: &csv::StringRecord, spec: &str) -> Result<String> {
    let mut out = Vec::new();
    for item in spec.split(',').map(str::trim).filter(|s| !s.is_empty()) {
        let (field, column) = match item.split_once('=') {
            Some((f, c)) => (Some(f), c.trim()),
            None => (None, item),
        };
        let name = match column.parse::<usize>() {
            Ok(n) => n
                .checked_sub(1)
                .and_then(|at| headers.get(at))
                .ok_or_else(|| anyhow!("no column {n}; the file has {}", headers.len()))?,
            Err(_) => column,
        };
        out.push(match field {
            Some(f) => format!("{f}={name}"),
            None => name.to_string(),
        });
    }
    Ok(out.join(","))
}

/// Everything the table path needs from the command line.
pub struct Options<'a> {
    pub input_format: Format,
    /// what the lines of the input are (`--format list`, `--no-header`)
    pub lines: Lines,
    pub output_format: Format,
    pub columns: Option<&'a str>,
    /// `--columns street=Street,number=No,...`: the cells go to the engine as fields, not as one line
    pub fields: Option<&'a str>,
    /// `--aliases`: names read before the sheet; adds the column `gp_alias_name`
    pub aliases: Option<&'a Aliases>,
    /// `--reverse`: the coordinate columns; adds `gp_distance_m`
    pub reverse: Option<(Option<&'a str>, Option<&'a str>)>,
    pub delimiter: Option<&'a str>,
    pub k: usize,
    /// `--with`: extra answer fields as `gp_*` columns after the others (before `gp_rank`)
    pub extras: Option<(&'a crate::extras::Extras, &'a crate::query::Index)>,
    /// `--strict`: an empty answer may be one the run dropped (`Extras::cells_without_answer`)
    pub strict: bool,
    /// `--aggregate`: counts by cell instead of rows, and the bar under which cells merge (`--min-count`)
    pub aggregate: Option<(&'a crate::publish::Cells, u64)>,
    /// answers kept for rows that repeat an earlier row (`crate::repeats`); 0 answers every row
    pub repeat_cap: usize,
    /// `--mask`: every point moved; adds `gp_masked_m` (and `gp_mask_k` with k), blanks street and number
    pub mask: Option<(&'a crate::publish::Mask, &'a crate::query::Index)>,
}

/// What the run did, for the closing line on stderr.
pub struct Stats {
    pub rows: u64,
    pub without_address: u64,
    /// rows answered from an earlier row of the run with the same question (`crate::repeats`)
    pub repeated: u64,
}

/// The question of a row as the repeat cache keys it: exactly the cells the row is read from, nothing normalised.
#[derive(Clone, PartialEq, Eq, Hash)]
enum AskKey {
    Line(String),
    Fields(
        String,
        Option<String>,
        String,
        Option<String>,
        Option<String>,
    ),
    Point(u64, u64),
}

/// The question of a row as one line; a coordinate row has none.
fn asked_text(asked: &RowQuery) -> Option<String> {
    match asked {
        RowQuery::Line(text) => Some(text.clone()),
        RowQuery::Fields {
            street,
            number,
            city,
            region,
            postcode,
        } => Some(
            [
                Some(street.as_str()),
                number.as_deref(),
                Some(city.as_str()),
                region.as_deref(),
                postcode.as_deref(),
            ]
            .into_iter()
            .flatten()
            .filter(|s| !s.is_empty())
            .collect::<Vec<_>>()
            .join(", "),
        ),
        RowQuery::Point(..) => None,
    }
}

fn ask_key(q: &RowQuery) -> Option<AskKey> {
    if q.is_empty() {
        return None; // no question, nothing to look up: answered empty as before and not counted
    }
    Some(match q {
        RowQuery::Line(text) => AskKey::Line(text.clone()),
        RowQuery::Fields {
            street,
            number,
            city,
            region,
            postcode,
        } => AskKey::Fields(
            street.clone(),
            number.clone(),
            city.clone(),
            region.clone(),
            postcode.clone(),
        ),
        RowQuery::Point(lat, lon) => AskKey::Point(lat.to_bits(), lon.to_bits()),
    })
}

/// `--delimiter`: one ASCII character, or `tab` / `\t`.
pub fn parse_delimiter(raw: &str) -> Result<u8> {
    match raw {
        "tab" | "\\t" | "\t" => Ok(b'\t'),
        s if s.len() == 1 && s.is_ascii() => Ok(s.as_bytes()[0]),
        s => bail!("--delimiter must be one ASCII character or `tab`, got {s:?}"),
    }
}

/// Which header columns make the query. With `--column`, every listed name (comma-separated) must be a
/// header, compared without regard to case but otherwise exactly; without it, exactly one header must be
/// one of `address`, `query`, `q`.
pub fn query_columns(headers: &csv::StringRecord, columns: Option<&str>) -> Result<Vec<usize>> {
    let names: Vec<&str> = headers.iter().collect();
    let find = |want: &str| -> Result<usize> {
        let hits: Vec<usize> = names
            .iter()
            .enumerate()
            .filter(|(_, h)| h.eq_ignore_ascii_case(want))
            .map(|(i, _)| i)
            .collect();
        match hits.as_slice() {
            [one] => Ok(*one),
            [] => Err(anyhow!(
                "no column {want:?}; the file has: {}",
                list(&names)
            )),
            _ => Err(anyhow!(
                "column {want:?} appears more than once in the header"
            )),
        }
    };
    match columns {
        Some(spec) => {
            let wanted: Vec<&str> = spec
                .split(',')
                .map(str::trim)
                .filter(|s| !s.is_empty())
                .collect();
            if wanted.is_empty() {
                bail!("--column is empty; the file has: {}", list(&names));
            }
            wanted.into_iter().map(find).collect()
        }
        None => {
            let found: Vec<usize> = names
                .iter()
                .enumerate()
                .filter(|(_, h)| ADDRESS_NAMES.iter().any(|a| h.eq_ignore_ascii_case(a)))
                .map(|(i, _)| i)
                .collect();
            match found.as_slice() {
                [one] => Ok(vec![*one]),
                [] => bail!(
                    "no address column: name it with --column (several columns are joined with \", \"); \
                     the file has: {}",
                    list(&names)
                ),
                _ => bail!(
                    "several address-like columns ({}): choose one with --column",
                    found.iter().map(|&i| names[i]).collect::<Vec<_>>().join(", ")
                ),
            }
        }
    }
}

fn list(names: &[&str]) -> String {
    names
        .iter()
        .map(|n| format!("{n:?}"))
        .collect::<Vec<_>>()
        .join(", ")
}

/// Which header column holds each field of `--columns`.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct FieldColumns {
    pub street: usize,
    pub number: Option<usize>,
    pub city: Option<usize>,
    pub region: Option<usize>,
    pub postcode: Option<usize>,
}

/// What one row asks the engine.
#[derive(Clone, Debug, PartialEq)]
pub enum RowQuery {
    /// the address as one line (empty: the row has no address)
    Line(String),
    /// the address as fields, nothing left to guess about their boundaries
    Fields {
        street: String,
        number: Option<String>,
        city: String,
        region: Option<String>,
        postcode: Option<String>,
    },
    /// a point to read the address of
    Point(f64, f64),
}

impl RowQuery {
    fn is_empty(&self) -> bool {
        matches!(self, RowQuery::Line(q) if q.is_empty())
    }
}

/// `--columns street=Street,number=No,city=Town,region=State,postcode=ZIP`. A name without `=` is both the field
/// and the column ("Street,City,State"). `street` is required; every other field may be left out. Columns are found
/// as in `--column`, and a refused list of plain column names says how `--column` takes it.
pub fn field_columns(headers: &csv::StringRecord, spec: &str) -> Result<FieldColumns> {
    read_field_columns(headers, spec).map_err(|e| {
        if !spec.contains('=') && query_columns(headers, Some(spec)).is_ok() {
            anyhow!("{e}. To read these columns joined into one line: --column {spec:?}")
        } else {
            e
        }
    })
}

/// The five fields of an address and what each may be called, the same in `--columns`, in the JSONL of
/// `gridpin batch` and in `POST /v1/geocode`: beside its own name, what address tables of the US, Canada and the
/// UK call it. A space counts as `_` ("Zip Code"), the case does not matter. Deliberately absent: `address` (as
/// often a whole line as a street), `county` (no sheet's region) and the words of other languages.
const FIELD_NAMES: [(&str, &[&str]); 5] = [
    ("street", &["street"]),
    ("number", &["housenumber", "number"]),
    ("city", &["city", "town"]),
    ("region", &["region", "state", "province"]),
    (
        "postcode",
        &["postcode", "zip", "zipcode", "zip_code", "postal_code"],
    ),
];

fn fold_name(name: &str) -> String {
    name.trim().to_ascii_lowercase().replace(' ', "_")
}

/// One field of an address object, as text or as a whole number; a blank one counts as absent, so it neither
/// hijacks a valid `q` nor hides another name of the same field. The name exactly as listed wins
/// over its other spellings, and an earlier name of the list over a later one.
pub fn json_field(
    object: &serde_json::Map<String, serde_json::Value>,
    field: &str,
) -> Option<String> {
    json_field_where(object, field, |_, _| true)
}

/// The region of an address object: the first of its names whose value `accept(key, value)` takes. The caller asks
/// whether the sheet has such a region, because a record often carries a `state` that is no place ("active"): taken
/// for a region, it cost 42 of 300 United States addresses their answer (17.12.2026).
pub fn json_region(
    object: &serde_json::Map<String, serde_json::Value>,
    accept: impl Fn(&str, &str) -> bool,
) -> Option<String> {
    json_field_where(object, "region", accept)
}

fn json_field_where(
    object: &serde_json::Map<String, serde_json::Value>,
    field: &str,
    accept: impl Fn(&str, &str) -> bool,
) -> Option<String> {
    let names = FIELD_NAMES.iter().find(|(f, _)| *f == field)?.1;
    let read = |(key, v): (&String, &serde_json::Value)| {
        v.as_str()
            .map(String::from)
            .or_else(|| v.as_u64().map(|n| n.to_string()))
            .map(|s| s.trim().to_string())
            .filter(|s| !s.is_empty() && accept(key, s))
    };
    let exact = names
        .iter()
        .find_map(|name| object.get_key_value(*name).and_then(&read));
    exact.or_else(|| {
        names.iter().find_map(|name| {
            object
                .iter()
                .filter(|(key, _)| fold_name(key) == *name)
                .find_map(&read)
        })
    })
}

fn read_field_columns(headers: &csv::StringRecord, spec: &str) -> Result<FieldColumns> {
    let mut at: [Option<usize>; FIELD_NAMES.len()] = [None; FIELD_NAMES.len()];
    for pair in spec.split(',').map(str::trim).filter(|p| !p.is_empty()) {
        let (name, column) = pair.split_once('=').unwrap_or((pair, pair));
        let column = *query_columns(headers, Some(column.trim()))?
            .first()
            .ok_or_else(|| anyhow!("--columns: {pair:?} names no column"))?;
        let name = fold_name(name);
        let Some(slot) = FIELD_NAMES
            .iter()
            .position(|(_, names)| names.contains(&name.as_str()))
        else {
            bail!(
                "--columns: unknown field {name:?}; use street, number (housenumber), city (town), region (state, \
                 province), postcode (zip, zipcode, zip_code, postal_code); a column of another name is given as \
                 <field>=<column>"
            );
        };
        if at[slot].replace(column).is_some() {
            bail!("--columns: field {:?} is given twice", FIELD_NAMES[slot].0);
        }
    }
    let [street, number, city, region, postcode] = at;
    Ok(FieldColumns {
        street: street.ok_or_else(|| anyhow!("--columns needs street=<column>"))?,
        number,
        city,
        region,
        postcode,
    })
}

fn cell(record: &csv::StringRecord, at: Option<usize>) -> Option<String> {
    at.and_then(|i| record.get(i))
        .map(str::trim)
        .filter(|s| !s.is_empty())
        .map(String::from)
}

/// The query of one row under `--reverse`: a cell that is no coordinate leaves the row without a query.
pub fn point_query(record: &csv::StringRecord, lat_at: usize, lon_at: usize) -> RowQuery {
    let number = |at: usize| record.get(at)?.trim().parse::<f64>().ok();
    match (number(lat_at), number(lon_at)) {
        (Some(lat), Some(lon)) if lat.abs() <= 90.0 && lon.abs() <= 180.0 => {
            RowQuery::Point(lat, lon)
        }
        _ => RowQuery::Line(String::new()),
    }
}

/// The query of one row under `--columns`. A row whose street cell is empty still has whatever the other
/// cells say ("Springfield", "62704"), read as one line.
pub fn field_query(record: &csv::StringRecord, cols: &FieldColumns) -> RowQuery {
    match cell(record, Some(cols.street)) {
        Some(street) => RowQuery::Fields {
            street,
            number: cell(record, cols.number),
            city: cell(record, cols.city).unwrap_or_default(),
            region: cell(record, cols.region),
            postcode: cell(record, cols.postcode),
        },
        None => RowQuery::Line(
            [cols.number, cols.postcode, cols.city, cols.region]
                .into_iter()
                .filter_map(|at| cell(record, at))
                .collect::<Vec<_>>()
                .join(", "),
        ),
    }
}

/// The query of one row: the chosen cells, trimmed, empty ones skipped, joined with ", ".
pub fn query_text(record: &csv::StringRecord, cols: &[usize]) -> String {
    cols.iter()
        .filter_map(|&i| record.get(i))
        .map(str::trim)
        .filter(|s| !s.is_empty())
        .collect::<Vec<_>>()
        .join(", ")
}

/// A TabSeparated field as ClickHouse writes it: backslash, tab and newline escaped.
pub fn tsv_escape(s: &str) -> String {
    s.replace('\\', "\\\\")
        .replace('\t', "\\t")
        .replace('\n', "\\n")
        .replace('\r', "\\r")
}

/// The text of a TabSeparated field (`\\`, `\t`, `\n`, `\r`; any other escaped character stands for itself).
pub fn tsv_unescape(s: &str) -> String {
    let mut out = String::with_capacity(s.len());
    let mut chars = s.chars();
    while let Some(c) = chars.next() {
        if c != '\\' {
            out.push(c);
            continue;
        }
        match chars.next() {
            Some('t') => out.push('\t'),
            Some('n') => out.push('\n'),
            Some('r') => out.push('\r'),
            Some('0') => out.push('\0'),
            Some(other) => out.push(other),
            None => out.push('\\'),
        }
    }
    out
}

/// The answer columns of one hit, in the order of `GP_COLUMNS`.
pub fn hit_cells(h: &Hit) -> [String; 12] {
    let (level, status) = match_level(h);
    [
        h.lat.to_string(),
        h.lon.to_string(),
        h.precision.to_string(),
        h.confidence.to_string(),
        hit_is_weak(h).to_string(),
        h.street.clone(),
        h.housenumber.clone().unwrap_or_default(),
        h.postcode.clone(),
        h.commune.clone(),
        h.region.clone().unwrap_or_default(),
        level.to_string(),
        status.to_string(),
    ]
}

/// The CSV reader drops a UTF-8 byte-order mark itself; anything that is not UTF-8 stops with a hint.
fn utf8_hint(err: csv::Error, input: &Path) -> anyhow::Error {
    if matches!(err.kind(), csv::ErrorKind::Utf8 { .. }) {
        anyhow!(
            "{} is not UTF-8 ({err}); save it as \"CSV UTF-8\" (Excel: File > Save As) or convert it, \
             e.g. iconv -f WINDOWS-1252 -t UTF-8",
            input.display()
        )
    } else {
        anyhow::Error::new(err).context(format!("cannot read {}", input.display()))
    }
}

/// Read the table, answer each row with `geocode`, write the table with `gp_*` columns to `out`.
/// `geocode` runs on the rayon pool the caller installs; rows keep their input order.
pub fn run<W, G>(
    input: &Path,
    out: W,
    opts: &Options,
    pool: &rayon::ThreadPool,
    geocode: G,
) -> Result<Stats>
where
    W: Write,
    G: Fn(&RowQuery) -> Vec<Hit> + Sync,
{
    use rayon::prelude::*;
    let list = opts.lines == Lines::List;
    let in_delim = match opts.delimiter {
        Some(raw) => parse_delimiter(raw)?,
        // a list has one cell per line: nothing that can stand in an address separates it
        None if list => b'\x1f',
        None => opts.input_format.default_delimiter(),
    };
    let mut reader = csv::ReaderBuilder::new()
        .delimiter(in_delim)
        .quoting(!list)
        .has_headers(opts.lines == Lines::Header)
        .flexible(false)
        .from_reader(open_table(input)?);
    // without a header the first line is read ahead for the number of columns, and is the first row
    let mut first_row_read: Option<csv::StringRecord> = None;
    let headers = if opts.lines == Lines::Header {
        reader.headers().map_err(|e| utf8_hint(e, input))?.clone()
    } else {
        let mut first = csv::StringRecord::new();
        loop {
            if !reader
                .read_record(&mut first)
                .map_err(|e| utf8_hint(e, input))?
            {
                bail!("{} is empty", input.display());
            }
            if !list || !first[0].trim().is_empty() {
                break;
            }
        }
        // a list may still carry the one name a list can have
        let named = list
            && ADDRESS_NAMES
                .iter()
                .any(|a| first[0].trim().eq_ignore_ascii_case(a));
        let headers = match first.len() {
            _ if named => csv::StringRecord::from(vec![first[0].trim()]),
            1 => csv::StringRecord::from(vec![ADDRESS_NAMES[0]]),
            n => (1..=n).map(|i| format!("Column {i}")).collect(),
        };
        if !named {
            first_row_read = Some(first);
        }
        headers
    };
    // `--column`, `--columns` and the coordinate columns as names of the header
    let named = |spec: Option<&str>| -> Result<Option<String>> {
        spec.map(|s| match opts.lines {
            Lines::NoHeader => by_number(&headers, s),
            _ => Ok(s.to_string()),
        })
        .transpose()
    };
    let (columns, fields) = (named(opts.columns)?, named(opts.fields)?);
    let reverse = match opts.reverse {
        Some((lat, lon)) => Some((named(lat)?, named(lon)?)),
        None => None,
    };
    let mut extra: Vec<&str> = Vec::new();
    let mut extra_taken: Vec<&str> = Vec::new();
    if opts.reverse.is_some() {
        extra.push("gp_distance_m");
    }
    if opts.aliases.is_some() {
        extra.push("gp_alias_name");
    }
    if let Some((e, _)) = opts.extras {
        extra.extend(e.with.columns());
    }
    if opts.aggregate.is_some() || opts.mask.is_some() {
        let what = if opts.aggregate.is_some() {
            "--aggregate"
        } else {
            "--mask"
        };
        if opts.aggregate.is_some() && opts.mask.is_some() {
            bail!("--aggregate and --mask together: an aggregate has no points left to move");
        }
        if opts.extras.is_some() || opts.reverse.is_some() || opts.k > 1 {
            bail!("{what} works on one answer per row of addresses: drop --with, --reverse and -k");
        }
    }
    if let Some((m, _)) = opts.mask {
        extra.push("gp_masked_m");
        if m.k.is_some() {
            extra.push("gp_mask_k");
        }
    }
    if opts.k > 1 {
        extra_taken.push("gp_rank");
    }
    if let Some(taken) = headers.iter().find(|h| {
        GP_COLUMNS
            .iter()
            .chain(extra.iter())
            .chain(extra_taken.iter())
            .any(|g| h.eq_ignore_ascii_case(g))
    }) {
        bail!("the input already has a {taken:?} column (output of an earlier run?); rename or drop it");
    }
    // exactly one reading of the row: fields under --columns, one joined line otherwise
    enum Reading {
        Line(Vec<usize>),
        Fields(FieldColumns),
        Point(usize, usize),
    }
    let reading = match (&reverse, &fields) {
        (Some((lat, lon)), _) => {
            let found = |name: Option<&str>, names: &[&str], what: &str| -> Result<usize> {
                match name {
                    Some(name) => Ok(*query_columns(&headers, Some(name))?
                        .first()
                        .ok_or_else(|| anyhow!("--reverse names no column"))?),
                    None => coordinate_column(&headers, names)
                        .ok_or_else(|| anyhow!("no {what} column: name it with --{what}-column")),
                }
            };
            Reading::Point(
                found(lat.as_deref(), &LAT_NAMES, "lat")?,
                found(lon.as_deref(), &LON_NAMES, "lon")?,
            )
        }
        (None, Some(spec)) => Reading::Fields(field_columns(&headers, spec)?),
        (None, None) => {
            Reading::Line(query_columns(&headers, columns.as_deref()).map_err(|e| {
                let hint = match (opts.lines, opts.columns) {
                (Lines::Header, None) => {
                    "; a file without a header line: --format list when each line is one address, \
                     --no-header with --column 1,2 when it has columns"
                }
                (Lines::NoHeader, None) => " (by number: --column 1,2)",
                _ => "",
            };
                anyhow!("{e}{hint}")
            })?)
        }
    };
    let ranked = opts.k > 1;

    let mut writer = csv::WriterBuilder::new()
        .delimiter(opts.output_format.default_delimiter())
        .terminator(csv::Terminator::Any(b'\n'))
        .from_writer(out);
    let mut head: Vec<&str> = headers.iter().collect();
    head.extend(GP_COLUMNS);
    head.extend(extra.iter().copied());
    if ranked {
        head.push("gp_rank");
    }
    if opts.aggregate.is_none() {
        writer.write_record(&head)?;
    }
    let mut aggregate = crate::publish::Aggregate::default();

    let width = headers.len();
    let mut empty: Vec<String> =
        vec![String::new(); GP_COLUMNS.len() + extra.len() + usize::from(ranked)];
    empty[GP_COLUMNS.len() - 1] = UNMATCHED.to_string();
    let mut stats = Stats {
        rows: 0,
        without_address: 0,
        repeated: 0,
    };
    let mut repeats: crate::repeats::Repeats<AskKey, (Vec<Hit>, Option<String>)> =
        crate::repeats::Repeats::new(opts.repeat_cap);
    let mut records = first_row_read
        .map(Ok)
        .into_iter()
        .chain(reader.into_records())
        .filter_map(|record| match record {
            Ok(r) if list => {
                let line = list_line(&r[0]);
                (!line.is_empty()).then(|| Ok(csv::StringRecord::from(vec![line])))
            }
            r => Some(r),
        });
    loop {
        let mut window: Vec<(csv::StringRecord, RowQuery)> = Vec::with_capacity(WINDOW.min(4096));
        for record in records.by_ref() {
            let record = record.map_err(|e| utf8_hint(e, input))?;
            let q = match &reading {
                Reading::Line(cols) => RowQuery::Line(query_text(&record, cols)),
                Reading::Fields(cols) => field_query(&record, cols),
                Reading::Point(lat, lon) => point_query(&record, *lat, *lon),
            };
            window.push((record, q));
            if window.len() == WINDOW {
                break;
            }
        }
        if window.is_empty() {
            break;
        }
        stats.rows += window.len() as u64;
        stats.without_address += window.iter().filter(|(_, q)| q.is_empty()).count() as u64;
        let keys: Vec<Option<AskKey>> = window.iter().map(|(_, q)| ask_key(q)).collect();
        let answers: Vec<(Vec<Hit>, Option<String>)> = repeats.answer(&keys, |rows| {
            pool.install(|| {
                rows.par_iter()
                    .map(|&at| match &window[at].1 {
                        q if q.is_empty() => (Vec::new(), None),
                        RowQuery::Line(line) => aliases::answer(opts.aliases, line, |text| {
                            geocode(&RowQuery::Line(text.to_string()))
                        }),
                        q => (geocode(q), None),
                    })
                    .collect()
            })
        });
        let first_row = stats.rows - window.len() as u64;
        if let Some((cells, _)) = opts.aggregate {
            // counted and dropped: no point of this window is written anywhere
            for (hits, _) in &answers {
                aggregate.add(cells, hits.first());
            }
            continue;
        }
        // under --mask each answer moves; the move and the k count go to their own columns
        let mut moves: Vec<Option<(f64, Option<usize>)>> = vec![None; answers.len()];
        let answers: Vec<(Vec<Hit>, Option<String>)> = match opts.mask {
            None => answers,
            Some((m, idx)) => answers
                .into_iter()
                .enumerate()
                .map(|(i, (mut hits, alias))| {
                    if let Some(h) = hits.first_mut() {
                        let (lat, lon, moved, within) =
                            m.apply(idx, first_row + i as u64, h.lat, h.lon);
                        (h.lat, h.lon) = (lat, lon);
                        h.street.clear();
                        h.housenumber = None;
                        moves[i] = Some((moved, within));
                    }
                    hits.truncate(1);
                    (hits, alias)
                })
                .collect(),
        };
        // the cells of the rows without an answer, on the same threads as the answers: under --strict a dropped row
        // asks the sheet again
        let unanswered: Vec<Vec<(&'static str, String)>> = match opts.extras {
            None => vec![Vec::new(); answers.len()],
            Some((e, idx)) => pool.install(|| {
                window
                    .par_iter()
                    .zip(answers.par_iter())
                    .map(|((_, asked), (hits, _))| match asked_text(asked) {
                        Some(q) if hits.is_empty() => e.cells_without_answer(&q, idx, opts.strict),
                        _ => Vec::new(),
                    })
                    .collect()
            }),
        };
        for (row, (((record, asked), (hits, alias)), filled)) in
            window.iter().zip(answers).zip(unanswered).enumerate()
        {
            debug_assert_eq!(record.len(), width);
            if hits.is_empty() {
                let mut row = empty.clone();
                for (col, cell) in filled {
                    if let Some(at) = head.iter().position(|c| *c == col) {
                        row[at - width] = cell;
                    }
                }
                writer.write_record(record.iter().chain(row.iter().map(String::as_str)))?;
                continue;
            }
            let line = asked_text(asked);
            for (rank, hit) in hits.iter().take(opts.k).enumerate() {
                let cells = hit_cells(hit);
                let rank_cell = (rank + 1).to_string();
                let distance = hit.distance_m.map(|d| d.to_string()).unwrap_or_default();
                let masked = opts.mask.map(|(m, _)| {
                    let (moved, within) = moves[row].unwrap_or((0.0, None));
                    let mut c = vec![format!("{moved:.0}")];
                    if m.k.is_some() {
                        c.push(within.map(|n| n.to_string()).unwrap_or_default());
                    }
                    c
                });
                let extra_cells = opts
                    .extras
                    .map(|(e, idx)| match &line {
                        Some(q) => crate::extras::for_query(q, || e.cells(hit, idx)),
                        None => e.cells(hit, idx),
                    })
                    .unwrap_or_default();
                let tail = cells
                    .iter()
                    .map(String::as_str)
                    .chain(opts.reverse.is_some().then_some(distance.as_str()))
                    .chain(
                        opts.aliases
                            .is_some()
                            .then_some(alias.as_deref().unwrap_or("")),
                    )
                    .chain(extra_cells.iter().map(String::as_str))
                    .chain(masked.iter().flatten().map(String::as_str))
                    .chain(ranked.then_some(rank_cell.as_str()));
                writer.write_record(record.iter().chain(tail))?;
            }
        }
    }
    stats.repeated = repeats.repeated;
    writer.flush()?;
    if let Some((_, min_count)) = opts.aggregate {
        let mut out = writer.into_inner().map_err(|e| anyhow!("{e}"))?;
        aggregate.write(min_count, opts.output_format.default_delimiter(), &mut out)?;
        out.flush()?;
    }
    Ok(stats)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn header(names: &[&str]) -> csv::StringRecord {
        csv::StringRecord::from(names.to_vec())
    }

    /// Only the two licence lines GridPin writes are skipped, and only at the top: a header that starts with "#",
    /// another comment and a licence line below the header stay in the table.
    #[test]
    fn a_table_opens_past_the_licence_lines_and_nothing_else() {
        use std::io::Read;
        let dir = std::env::temp_dir().join(format!("gp-open-table-{}", std::process::id()));
        std::fs::create_dir_all(&dir).unwrap();
        let read = |name: &str, text: &str| {
            let path = dir.join(name);
            std::fs::write(&path, text).unwrap();
            let mut out = String::new();
            open_table(&path).unwrap().read_to_string(&mut out).unwrap();
            out
        };
        let body = "address\n# license: in a cell\n";
        assert_eq!(
            read(
                "both.csv",
                &format!("# license: CC BY 4.0\n# attribution: X\n{body}")
            ),
            body
        );
        assert_eq!(read("one.csv", &format!("# attribution: X\n{body}")), body);
        for kept in [
            "#id,address\n1,a\n",
            "# a note\naddress\n",
            "#license: x\naddress\n",
            body,
        ] {
            assert_eq!(read("kept.csv", kept), kept);
        }
        std::fs::remove_dir_all(&dir).unwrap();
    }

    #[test]
    fn a_tab_separated_field_comes_back_as_it_went() {
        for s in [
            "plain",
            "a\tb",
            "line\nbreak",
            "back\\slash",
            "{\"q\": \"x\\\"y\"}",
            "cr\r",
        ] {
            assert_eq!(tsv_unescape(&tsv_escape(s)), s, "{s:?}");
            assert!(!tsv_escape(s).contains(['\t', '\n', '\r']), "{s:?}");
        }
        assert_eq!(tsv_unescape("a\\'b\\0"), "a'b\0");
    }

    #[test]
    fn input_format_follows_the_extension_and_unknown_ones_stay_jsonl() {
        assert_eq!(
            Format::of_input(None, Path::new("a.CSV")).unwrap(),
            Format::Csv
        );
        assert_eq!(
            Format::of_input(None, Path::new("a.tab")).unwrap(),
            Format::Tsv
        );
        assert_eq!(
            Format::of_input(None, Path::new("a.txt")).unwrap(),
            Format::Jsonl
        );
        assert_eq!(
            Format::of_input(None, Path::new("queries")).unwrap(),
            Format::Jsonl
        );
        assert_eq!(
            Format::of_input(Some("tsv"), Path::new("a.csv")).unwrap(),
            Format::Tsv
        );
        assert!(Format::of_input(Some("xlsx"), Path::new("a.csv")).is_err());
    }

    #[test]
    fn the_address_column_is_found_by_name_without_case_but_not_with_spaces() {
        assert_eq!(
            query_columns(&header(&["id", "ADDRESS"]), None).unwrap(),
            vec![1]
        );
        let err = query_columns(&header(&["id", "Address "]), None)
            .unwrap_err()
            .to_string();
        assert!(err.contains("\"Address \""), "{err}");
        assert!(query_columns(&header(&["address", "q"]), None).is_err());
        assert_eq!(
            query_columns(&header(&["Street", "City", "zip"]), Some("street, city")).unwrap(),
            vec![0, 1]
        );
        assert!(query_columns(&header(&["street"]), Some("street,town")).is_err());
        assert!(query_columns(&header(&["street", "STREET"]), Some("street")).is_err());
    }

    #[test]
    fn a_query_joins_the_non_empty_cells_with_comma_space() {
        let rec = csv::StringRecord::from(vec![" 10 Main St ", "", "Springfield"]);
        assert_eq!(query_text(&rec, &[0, 1, 2]), "10 Main St, Springfield");
        assert_eq!(query_text(&rec, &[1]), "");
    }

    #[test]
    fn field_columns_map_fields_to_headers_and_refuse_what_they_cannot_read() {
        let head = header(&["Id", "Street", "No", "Town", "ZIP"]);
        assert_eq!(
            field_columns(&head, "street=Street, number=no,city=TOWN,postcode=ZIP").unwrap(),
            FieldColumns {
                street: 1,
                number: Some(2),
                city: Some(3),
                region: None,
                postcode: Some(4)
            }
        );
        assert_eq!(
            field_columns(&head, "street").unwrap(),
            FieldColumns {
                street: 1,
                number: None,
                city: None,
                region: None,
                postcode: None
            }
        );
        for (spec, says) in [
            ("city=Town", "needs street"),
            ("street=Street,county=ZIP", "unknown field"),
            ("street=Street,street=Town", "twice"),
            ("street=Nope", "no column"),
        ] {
            let err = field_columns(&head, spec).unwrap_err().to_string();
            assert!(err.contains(says), "{spec}: {err}");
        }
    }

    #[test]
    fn json_fields_answer_to_the_names_of_columns_and_the_listed_name_wins() {
        let get = |v: serde_json::Value, field: &str| json_field(v.as_object().unwrap(), field);
        for key in ["city", "town", "City", "TOWN", " town "] {
            let v = serde_json::json!({ key: " Ville " });
            assert_eq!(get(v, "city").as_deref(), Some("Ville"), "{key}");
        }
        for key in [
            "postcode",
            "zip",
            "zipcode",
            "zip_code",
            "Zip Code",
            "postal_code",
            "PostalCode",
        ] {
            let v = serde_json::json!({ key: 10000 });
            let want = (key != "PostalCode").then_some("10000");
            assert_eq!(get(v, "postcode").as_deref(), want, "{key}");
        }
        // what was read before is read first: the exact name, then its synonyms, then other spellings
        let both =
            serde_json::json!({"number": "2", "HouseNumber": "1", "zip": "1", "postcode": "2"});
        assert_eq!(get(both.clone(), "number").as_deref(), Some("2"));
        assert_eq!(get(both, "postcode").as_deref(), Some("2"));
        let house = serde_json::json!({"number": "2", "housenumber": "1"});
        assert_eq!(get(house, "number").as_deref(), Some("1"));
        // a blank field hides nothing, and neither a list nor a fraction is an address field
        let blank = serde_json::json!({"city": "  ", "town": "Ville", "zip": [1], "zipcode": 1.5});
        assert_eq!(get(blank.clone(), "city").as_deref(), Some("Ville"));
        assert_eq!(get(blank, "postcode"), None);
        let near = serde_json::json!({"address": "1 Rue A", "county": "X", "towns": "X"});
        for field in ["street", "city", "region"] {
            assert_eq!(get(near.clone(), field), None, "{field}");
        }
    }

    #[test]
    fn a_json_region_is_the_first_of_its_names_the_sheet_knows() {
        let region = |v: serde_json::Value| {
            json_region(v.as_object().unwrap(), |_, r| r == "OR" || r == "ON")
        };
        for key in ["region", "state", "province", "State"] {
            assert_eq!(
                region(serde_json::json!({ key: "OR" })).as_deref(),
                Some("OR"),
                "{key}"
            );
        }
        assert_eq!(region(serde_json::json!({"state": "active"})), None);
        let next = serde_json::json!({"region": "EMEA", "state": "active", "province": "ON"});
        assert_eq!(region(next).as_deref(), Some("ON"));
    }

    #[test]
    fn field_columns_read_the_names_address_tables_give_town_state_and_zip() {
        let read = |names: &[&str]| {
            let c = field_columns(&header(names), &names.join(",")).unwrap();
            (c.street, c.number, c.city, c.region, c.postcode)
        };
        // the command of the report: each plain name is a field and a column
        assert_eq!(
            read(&["Street", "City", "State"]),
            (0, None, Some(1), Some(2), None)
        );
        assert_eq!(read(&["Town", "Street"]), (1, None, Some(0), None, None));
        for region in ["region", "State", "PROVINCE"] {
            assert_eq!(
                read(&["street", region]),
                (0, None, None, Some(1), None),
                "{region}"
            );
        }
        for code in [
            "postcode",
            "ZIP",
            "ZipCode",
            "zip_code",
            "Zip Code",
            "postal_code",
            "Postal Code",
        ] {
            assert_eq!(
                read(&["street", code]),
                (0, None, None, None, Some(1)),
                "{code}"
            );
        }
        assert_eq!(
            read(&["street", "HouseNumber"]),
            (0, Some(1), None, None, None)
        );
        // with `=` the name is the field, the column is another one
        let head = header(&["Street", "City", "State", "ST"]);
        let c = field_columns(&head, "street=Street,state=ST").unwrap();
        assert_eq!((c.region, c.city), (Some(3), None));
        // near misses stay refused: an address is not a street, a county is no region
        for name in ["address", "county", "state_code", "zip4", "towns"] {
            let err = field_columns(&header(&["street", name]), &format!("street,{name}"));
            assert!(
                err.unwrap_err().to_string().contains("unknown field"),
                "{name}"
            );
        }
    }

    #[test]
    fn a_refused_list_of_plain_columns_says_how_column_takes_it() {
        let head = header(&["Address", "City", "State", "Province", "Street"]);
        for (spec, why) in [
            ("Address,City,State", "unknown field \"address\""),
            ("City,State", "needs street"),
            ("Street, State, Province", "field \"region\" is given twice"),
        ] {
            let err = field_columns(&head, spec).unwrap_err().to_string();
            assert!(err.contains(why), "{spec}: {err}");
            assert!(err.ends_with(&format!("--column {spec:?}")), "{err}");
            // what it advises is accepted
            assert!(query_columns(&head, Some(spec)).is_ok());
        }
        // no advice where --column would refuse too, or where the caller did pair fields with columns
        for spec in [
            "Address,Nope",
            "street=Address,county=City",
            "Address,city=City",
            "",
        ] {
            let err = field_columns(&head, spec).unwrap_err().to_string();
            assert!(!err.contains("--column "), "{spec}: {err}");
        }
    }

    #[test]
    fn a_row_goes_to_the_engine_as_its_fields_with_empty_cells_left_out() {
        let cols = FieldColumns {
            street: 0,
            number: Some(1),
            city: Some(2),
            region: None,
            postcode: Some(3),
        };
        let rec = csv::StringRecord::from(vec![" Rue A ", " ", "Ville", "10000"]);
        assert_eq!(
            field_query(&rec, &cols),
            RowQuery::Fields {
                street: "Rue A".into(),
                number: None,
                city: "Ville".into(),
                region: None,
                postcode: Some("10000".into())
            }
        );
        let no_street = csv::StringRecord::from(vec!["", "", "Ville", "10000"]);
        assert_eq!(
            field_query(&no_street, &cols),
            RowQuery::Line("10000, Ville".into())
        );
        let blank = csv::StringRecord::from(vec!["", "", "", ""]);
        assert!(field_query(&blank, &cols).is_empty());
    }

    #[test]
    fn a_point_is_read_only_from_cells_that_are_coordinates() {
        let rec = csv::StringRecord::from(vec![" 43.7 ", "7.4", "x", "91", "181"]);
        assert_eq!(point_query(&rec, 0, 1), RowQuery::Point(43.7, 7.4));
        for (lat, lon) in [(2, 1), (0, 2), (3, 1), (0, 4), (0, 9)] {
            assert!(point_query(&rec, lat, lon).is_empty(), "{lat} {lon}");
        }
    }

    #[test]
    fn delimiters_are_one_ascii_character_or_tab() {
        assert_eq!(parse_delimiter(";").unwrap(), b';');
        assert_eq!(parse_delimiter("tab").unwrap(), b'\t');
        assert!(parse_delimiter(";;").is_err());
        assert!(parse_delimiter("§").is_err());
    }
}
