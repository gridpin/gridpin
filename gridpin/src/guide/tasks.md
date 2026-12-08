Common tasks: a list of addresses, reverse geocoding, other languages, a local server.

**A list of addresses.** [`Index`](crate::query::Index) is read-only once opened: open it once and share it between
threads.

```rust
# fn main() -> Result<(), Box<dyn std::error::Error>> {
# let dir = std::env::temp_dir().join(format!("gridpin-guide-tasks-{}", std::process::id()));
# std::fs::create_dir_all(&dir)?;
# let csv = dir.join("tiny.csv");
# std::fs::write(&csv, "nom_voie_norm,code_insee,nom_commune_norm,code_postal,numero,rep,lon,lat,nom_voie,nom_commune\n\
#     rue de la paix,75102,paris,75002,5,,2.3311,48.8690,Rue de la Paix,Paris\n\
#     rue de la paix,75102,paris,75002,7,,2.3308,48.8693,Rue de la Paix,Paris\n")?;
# let sheet = dir.join("tiny.bin");
# gridpin::builder::build(&csv, &sheet, None, None, None, None, None)?;
use gridpin::query::Index;

let index = Index::open_address(&sheet)?;
let addresses = ["5 rue de la Paix, Paris", "7 rue de la Paix, Paris"];
let points: Vec<(f64, f64)> = std::thread::scope(|scope| {
    let workers: Vec<_> = addresses
        .iter()
        .map(|address| scope.spawn(|| index.query(address, 1)))
        .collect();
    workers
        .into_iter()
        .filter_map(|worker| worker.join().ok()?.first().map(|hit| (hit.lat, hit.lon)))
        .collect()
});
assert_eq!(points.len(), 2);
# std::fs::remove_dir_all(&dir)?;
# Ok(())
# }
```

**Without writing Rust.** The command-line program does the same for a CSV file (`gridpin batch`), and
`gridpin serve` is a local HTTP server: <https://gridpin.dev/geocode-csv>, <https://gridpin.dev/geocoding-server>.

**From other languages.** Python, Node.js, DuckDB and others are listed at <https://gridpin.dev/guides>.
