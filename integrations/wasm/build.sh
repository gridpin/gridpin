#!/bin/sh
# Build gridpin_wasm.wasm (no wasm-bindgen; `rustup target add wasm32-unknown-unknown` once).
# Panic locations keep source paths in the binary: remap them so no build machine path ships.
set -eu
cd "$(dirname "$0")"
root=$(cd ../.. && pwd)
cargo_home=${CARGO_HOME:-$HOME/.cargo}
# rustc applies the last matching prefix, so the broad one comes first.
RUSTFLAGS="${RUSTFLAGS:-} --remap-path-prefix=$HOME=~ --remap-path-prefix=$cargo_home/registry/src=crates --remap-path-prefix=$root=gridpin" \
  cargo build --release --target wasm32-unknown-unknown
cp target/wasm32-unknown-unknown/release/gridpin_wasm.wasm .
if strings gridpin_wasm.wasm | grep -qE "$HOME|/Users/|/home/"; then
  echo "build.sh: a path of this machine is still inside gridpin_wasm.wasm" >&2
  exit 1
fi
ls -l gridpin_wasm.wasm
