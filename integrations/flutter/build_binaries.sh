#!/bin/sh
# Build the engine binaries the package ships: libgridpin_ffi.so per Android ABI and gridpin_ffi.xcframework for iOS.
#   sh integrations/flutter/build_binaries.sh android    (needs the Android NDK and cargo-ndk; Linux or macOS)
#   sh integrations/flutter/build_binaries.sh ios        (needs full Xcode; macOS)
#   sh integrations/flutter/build_binaries.sh macos      (the host library for `flutter test`; prints its path)
# Run from code/. The C interface is gridpin-ffi/include/gridpin.h; the engine is built without its cdylib, which
# Android does not need and iOS cannot link without the system files of iOS.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
code=$(cd "$here/../.." && pwd)
target=${CARGO_TARGET_DIR:-$code/gridpin-ffi/target}
case "${1:-}" in
  android)
    for abi in arm64-v8a armeabi-v7a x86_64; do
      (cd "$code/gridpin-ffi" && cargo ndk -t "$abi" --platform 24 rustc --release --lib --crate-type cdylib)
    done
    for pair in arm64-v8a:aarch64-linux-android armeabi-v7a:armv7-linux-androideabi x86_64:x86_64-linux-android; do
      abi=${pair%%:*}
      triple=${pair#*:}
      mkdir -p "$here/android/src/main/jniLibs/$abi"
      cp "$target/$triple/release/libgridpin_ffi.so" "$here/android/src/main/jniLibs/$abi/"
    done
    ;;
  ios)
    out="$here/ios/Frameworks/gridpin_ffi.xcframework"
    if [ -e "$out" ]; then
      echo "build_binaries.sh: $out exists; move it away first (xcodebuild does not overwrite)" >&2
      exit 1
    fi
    for t in aarch64-apple-ios aarch64-apple-ios-sim; do
      (cd "$code/gridpin-ffi" && cargo build --release --lib --target "$t")
    done
    xcodebuild -create-xcframework \
      -library "$target/aarch64-apple-ios/release/libgridpin_ffi.a" -headers "$code/gridpin-ffi/include" \
      -library "$target/aarch64-apple-ios-sim/release/libgridpin_ffi.a" -headers "$code/gridpin-ffi/include" \
      -output "$out"
    ;;
  macos)
    (cd "$code/gridpin-ffi" && cargo rustc --release --lib --crate-type cdylib)
    echo "$target/release/libgridpin_ffi.dylib"
    ;;
  *)
    echo "usage: build_binaries.sh android|ios|macos" >&2
    exit 2
    ;;
esac
