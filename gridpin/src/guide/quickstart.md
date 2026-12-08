Quick start in Rust: forward and reverse geocoding from one file, offline.

The library reads a country file (a *sheet*) from disk and answers in the same process: no server, no database, no
API key, and no address leaves the machine.

```toml
[dependencies]
gridpin = "0.12"
```

Download a sheet once with the command-line program (`cargo install gridpin`, then `gridpin sheets fetch fr`), or take it
from <https://gridpin.dev/docs#delivery>. Then open it and ask:

```rust
# fn main() -> Result<(), Box<dyn std::error::Error>> {
# // A two-house sheet built on the spot, so that this example runs without a download.
# let dir = std::env::temp_dir().join(format!("gridpin-guide-quickstart-{}", std::process::id()));
# std::fs::create_dir_all(&dir)?;
# let csv = dir.join("tiny.csv");
# std::fs::write(&csv, "nom_voie_norm,code_insee,nom_commune_norm,code_postal,numero,rep,lon,lat,nom_voie,nom_commune\n\
#     rue de la paix,75102,paris,75002,5,,2.3311,48.8690,Rue de la Paix,Paris\n\
#     rue de la paix,75102,paris,75002,7,,2.3308,48.8693,Rue de la Paix,Paris\n")?;
# let sheet = dir.join("tiny.bin");
# gridpin::builder::build(&csv, &sheet, None, None, None, None, None)?;
use gridpin::query::Index;

let index = Index::open_address(&sheet)?; // "france.bin" in your program

let found = index.query("5 rue de la Paix, Paris", 1);
let best = &found[0];
assert_eq!(best.street, "Rue de la Paix");
assert_eq!(best.housenumber.as_deref(), Some("5"));
assert_eq!(best.precision, "house");

let nearest = index.reverse(48.8693, 2.3308, 1)?;
assert_eq!(nearest[0].housenumber.as_deref(), Some("7"));
# std::fs::remove_dir_all(&dir)?;
# Ok(())
# }
```

Next: [how to read an answer](crate::guide::answers), [country files](crate::guide::country_files), [common tasks](crate::guide::tasks).
