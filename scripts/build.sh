#!/bin/sh
# Builds the shared library itto_stt loads: target/release/libtinyasr.so (Linux) / .dylib (macOS).
set -e
cd "$(dirname "$0")/.."
cargo rustc --release --features c-api --crate-type cdylib "$@"
ls -l target/release/libtinyasr.* 2>/dev/null | grep -E '\.(so|dylib)$' || true
