How to read an answer: [`Hit`](crate::query::Hit), precision, confidence and the weak flag.

[`Index::query`](crate::query::Index::query) returns a list of candidates, best first. An address the sheet cannot place
gives an empty list.

| Field | Meaning |
|---|---|
| `lat`, `lon` | the point, WGS 84 |
| `precision` | how far the match went: `house` is a door-level match; `near` is a neighbouring house; `street` and `city` are coarser |
| `confidence` | 0 to 1, comparable across queries |
| `street`, `housenumber`, `commune`, `postcode` | the address of the returned point, as the sheet holds it |
| `flags` | what matched, for explaining an answer |
| `distance_m` | reverse geocoding only: how far the returned address is from the asked point |

Before you use an answer without a person looking at it, check both [`hit_is_weak`](crate::query::hit_is_weak) and
`precision`. A house number that is not on the street still gives a point, for example a neighbouring house with
precision `near`, and such an answer is not always flagged weak:

```rust
# fn main() -> Result<(), Box<dyn std::error::Error>> {
# let dir = std::env::temp_dir().join(format!("gridpin-guide-answers-{}", std::process::id()));
# std::fs::create_dir_all(&dir)?;
# let csv = dir.join("tiny.csv");
# std::fs::write(&csv, "nom_voie_norm,code_insee,nom_commune_norm,code_postal,numero,rep,lon,lat,nom_voie,nom_commune\n\
#     rue de la paix,75102,paris,75002,5,,2.3311,48.8690,Rue de la Paix,Paris\n\
#     rue de la paix,75102,paris,75002,7,,2.3308,48.8693,Rue de la Paix,Paris\n")?;
# let sheet = dir.join("tiny.bin");
# gridpin::builder::build(&csv, &sheet, None, None, None, None, None)?;
use gridpin::query::{hit_is_weak, Index};

let index = Index::open_address(&sheet)?;

let exact = &index.query("5 rue de la Paix, Paris", 1)[0];
assert!(!hit_is_weak(exact));

let missing_number = index.query("999 rue de la Paix, Paris", 1);
assert!(missing_number.iter().all(|hit| hit.precision != "house"));

// The same fields the command-line program and the server print, `weak` included.
let json = serde_json::to_value(exact)?;
assert_eq!(json["precision"], "house");
assert_eq!(json["weak"], false);
# std::fs::remove_dir_all(&dir)?;
# Ok(())
# }
```
