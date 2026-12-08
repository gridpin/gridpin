Country files: where the data comes from and how to get it.

The crate holds the engine, not the data. Each country is one memory-mapped file that you download once.

```text
cargo install gridpin
gridpin sheets list
gridpin sheets fetch fr
```

`gridpin sheets fetch` checks the file against the signed release and prints its path; give that path to
[`Index::open_address`](crate::query::Index::open_address). The countries, their sources, licences and limits are listed
at <https://gridpin.dev/countries>. A sheet needs an engine of its release or newer: update the crate together with the
file.

An optional places file (`<cc>_poi.bin`) answers names of places when the address answer is weak:

```rust,no_run
# fn main() -> Result<(), Box<dyn std::error::Error>> {
use gridpin::query::{query_cascade, Index};
use std::path::Path;

let addresses = Index::open_address(Path::new("france.bin"))?;
let places = Index::open_poi(Path::new("fr_poi.bin"))?;
let found = query_cascade(&addresses, Some(&places), "Musée du Louvre, Paris", 1);
if let Some(hit) = found.first() {
    println!("{} {}", hit.lat, hit.lon);
}
# Ok(())
# }
```
