# gridpin build targets. One country per command: make fr / make nl / make it / make rs / make es
# Tiny end-to-end example + public smoke test: make mc && make smoke
BIN=gridpin/target/release/gridpin
comma := ,
# Private lab targets (quality bench, training, scrapes) live in Makefile.lab,
# which is not part of the public repository. -include keeps the monorepo working.
-include Makefile.lab
RULES=$(if $(wildcard rules),--rules rules,)
MODELS=--model ml/parser_v0.bin --rank ml/rank_v0.bin $(RULES)
GEONAMES_RS=data/geonames_rs.txt
GEONAMES_US=data/geonames_us.txt
GEONAMES_CA=data/geonames_ca.txt
GEONAMES_MX=data/geonames_mx.txt

# All recipes are phony (not files). Without this, a file named like a target (e.g. `smoke`)
# in the working dir makes `make` consider the target up to date and silently skip the recipe — which
# let the release check skip its provenance verification.
.PHONY: home-assistant-venv test-home-assistant spark-venv test-spark orchestrators-venv test-orchestrators test-java test-node-red photos-venv test-photos address-check-venv test-address-check test-libreoffice engine bindings duckdb-ext third-party-licenses fr nl it rs es br us mx au pl nz de de-recovery de-recovery-attempt-3 de-regress de-regress-dirty fr-poi poi mc smoke test test-py test-duckdb test-node langchain-venv test-langchain test-qgis qgis-plugin-zip be cz pt dk ch at no fi http public-bench-contract public-bench

engine:
	cargo build --release --manifest-path gridpin/Cargo.toml
# Target-specific SHELL is inherited by every prerequisite, including engine/bindings.
# The immutable OS sandbox also follows recursive make and children that replace env/PATH.
# Keep the existing build/test recipes intact; the check uses only the already built CLI.
.PHONY: lint-fmt lint-clippy
# Match the pinned CI lint commands for both Rust packages. The lint cache must
# never share the measurement engine target directory. Cargo stays offline.
RUST_LINT_TARGET_DIR ?= $(CURDIR)/gridpin/target/ci-lint
lint-fmt:
	cargo fmt --check --manifest-path gridpin/Cargo.toml && \
	cargo fmt --check --manifest-path duckdb-ext/Cargo.toml && \
	cargo fmt --check --manifest-path gridpin-ffi/Cargo.toml

lint-clippy:
	CARGO_NET_OFFLINE=true CARGO_TARGET_DIR="$(RUST_LINT_TARGET_DIR)" \
		cargo clippy --manifest-path gridpin/Cargo.toml --all-targets --all-features -- -D warnings && \
	CARGO_NET_OFFLINE=true CARGO_TARGET_DIR="$(RUST_LINT_TARGET_DIR)" \
		cargo clippy --manifest-path duckdb-ext/Cargo.toml --all-targets -- -D warnings && \
	CARGO_NET_OFFLINE=true CARGO_TARGET_DIR="$(RUST_LINT_TARGET_DIR)" \
		cargo clippy --manifest-path gridpin-ffi/Cargo.toml --all-targets -- -D warnings

# Everything runnable without private data: Rust unit tests, worker tests, Python
# bindings and DuckDB extension (against the Monaco smoke sheet). The full quality
# full quality check needs private sheets and lives in Makefile.lab.
test: engine
	cargo test --release --manifest-path gridpin/Cargo.toml
	cargo test --release --manifest-path duckdb-ext/Cargo.toml
	cargo test --release --manifest-path gridpin-ffi/Cargo.toml
	$(MAKE) test-py test-duckdb

# Python bindings against the Monaco smoke sheet (build it first: make mc)
test-py: bindings mc
	.venv-py/bin/python -m pytest gridpin/tests/ -q
	# gridpin-mcp: sheet downloads and agent tools; the MCP wiring tests skip without the mcp SDK
	.venv-py/bin/python -m pytest mcp/tests/ -q
	# gridpin-cascade: offline first pass + fallback; standard library only, so it shares .venv-py.
	# The package is not part of every checkout, so its tests run only where it is present.
	$(if $(wildcard integrations/cascade/tests),.venv-py/bin/python -m pytest integrations/cascade/tests/ -q -p no:cacheprovider)

# langchain-gridpin (integrations/langchain) against the Monaco smoke sheet, in its own venv:
# langchain-tests brings pytest plugins (asyncio, socket, recording) that must not load into
# .venv-py. The venv uses the published gridpin engine wheel, as the package's users do.
# -p no:benchmark: pytest-benchmark would leave a .benchmarks/ folder in code/ on every run.
LANGCHAIN_PY := .venv-langchain/bin/python
langchain-venv:
	python3 -m venv .venv-langchain
	$(LANGCHAIN_PY) -m pip install --quiet -r integrations/langchain/requirements-test.txt

test-langchain: mc
	test -x $(LANGCHAIN_PY) || { echo 'Run make langchain-venv first'; exit 1; }
	GRIDPIN_TEST_SHEET=$$PWD/data/mc.bin $(LANGCHAIN_PY) -m pytest integrations/langchain/tests -q -p no:cacheprovider -p no:benchmark

# gridpin-spark (integrations/spark) on local Spark, against the Monaco smoke sheet, in its own venv: pyspark is 600 MB
# and needs Java 17 or newer. The engine wheel comes from this tree (make bindings builds it).
SPARK_PY := .venv-spark/bin/python
spark-venv:
	python3 -m venv .venv-spark
	$(SPARK_PY) -m pip install --quiet -r integrations/spark/requirements-test.txt

test-spark: mc
	test -x $(SPARK_PY) || { echo 'Run make spark-venv first'; exit 1; }
	PYTHONPATH=integrations/spark/src PYSPARK_PYTHON=$$PWD/$(SPARK_PY) $(SPARK_PY) -m pytest integrations/spark/tests -q -p no:cacheprovider

# gridpin-orchestrators (integrations/orchestrators): the step runs for real in Airflow, Dagster and Prefect, each in its
# own venv (their pins clash; about 290, 160 and 210 MB), on the Monaco smoke sheet, compared byte for byte with the CLI.
# The engine wheel comes from this tree (make bindings builds it; gridpin.files is new in 0.10).
ORCHESTRATORS := apache-airflow dagster prefect
orchestrators-venv: bindings
	for p in $(ORCHESTRATORS); do \
	  python3 -m venv .venv-orch-$$p && .venv-orch-$$p/bin/python -m pip install --quiet pytest $$p && \
	  .venv-orch-$$p/bin/python -m pip install --quiet --force-reinstall --no-deps gridpin/target/wheels-dev/gridpin-*.whl || exit 1; \
	  if [ "$(UNAME_S)" = Darwin ]; then .venv-orch-$$p/bin/python .github/macho_align.py \
	    "$$(.venv-orch-$$p/bin/python -c 'import sysconfig; print(sysconfig.get_paths()["platlib"])')"/gridpin/_gridpin.abi3.so; fi; \
	done

test-orchestrators: mc engine
	for p in $(ORCHESTRATORS); do \
	  test -x .venv-orch-$$p/bin/python || { echo 'Run make orchestrators-venv first'; exit 1; }; \
	  PYTHONPATH=integrations/orchestrators/src GRIDPIN_TEST_SHEET=$$PWD/data/mc.bin GRIDPIN_TEST_BIN=$$PWD/gridpin/target/release/gridpin \
	    .venv-orch-$$p/bin/python -m pytest integrations/orchestrators/tests -q -p no:cacheprovider || exit 1; \
	done

# GridPin for Java (integrations/java): the wrapper over gridpin-ffi with the FFM API of JDK 22+, built here and checked
# against the CLI on the Monaco smoke sheet (needs java and javac 22 or later on PATH).
test-java: mc engine
	python3 integrations/java/test/run.py

# @gridpin/node-red-gridpin (integrations/node-red): the node in a real Node-RED runtime against gridpin serve on the
# Monaco smoke sheet. Node-RED and the test helper (about 130 MB) go to the package's own node_modules.
test-node-red: mc engine
	cd integrations/node-red && npm install --no-fund --silent && \
	  export GRIDPIN_TEST_BIN=$$PWD/../../gridpin/target/release/gridpin GRIDPIN_TEST_SHEET=$$PWD/../../data/mc.bin && \
	  node --test test/gridpin.test.mjs && npx mocha test/runtime.spec.cjs

# GridPin for Home Assistant (integrations/home-assistant): the form and the sensor in a real Home Assistant core against
# gridpin serve on the Monaco smoke sheet. The core needs Python 3.14 (HA_PYTHON) and takes about 600 MB in its own venv.
HA_PYTHON ?= python3.14
home-assistant-venv:
	$(HA_PYTHON) -m venv .venv-ha
	.venv-ha/bin/python -m pip install --quiet pytest-homeassistant-custom-component==0.13.375
test-home-assistant: mc engine
	test -x .venv-ha/bin/python || { echo 'Run make home-assistant-venv first'; exit 1; }
	GRIDPIN_TEST_SHEET=$$PWD/data/mc.bin GRIDPIN_TEST_BIN=$$PWD/gridpin/target/release/gridpin \
	  .venv-ha/bin/python -m pytest -q -p no:cacheprovider -o asyncio_mode=auto --rootdir integrations/home-assistant/tests \
	  integrations/home-assistant/tests/ha_core_checks.py

# gridpin-photos (integrations/photos): captions of place for a folder of photos, in its own venv (exifread, the engine
# wheel of this tree from make bindings), against the Monaco smoke sheet.
PHOTOS_PY := .venv-photos/bin/python
photos-venv: bindings
	python3 -m venv .venv-photos
	$(PHOTOS_PY) -m pip install --quiet -r integrations/photos/requirements-test.txt
	$(PHOTOS_PY) -m pip install --quiet --force-reinstall --no-deps gridpin/target/wheels-dev/gridpin-*.whl
ifeq ($(UNAME_S),Darwin)
	$(PHOTOS_PY) .github/macho_align.py "$$($(PHOTOS_PY) -c 'import sysconfig; print(sysconfig.get_paths()["platlib"])')"/gridpin/_gridpin.abi3.so
endif

test-photos: mc
	test -x $(PHOTOS_PY) || { echo 'Run make photos-venv first'; exit 1; }
	PYTHONPATH=integrations/photos/src $(PHOTOS_PY) -m pytest integrations/photos/tests -q -p no:cacheprovider

# offline-address-check (integrations/address-check): does an address exist, offline; in its own venv (the
# engine wheel of this tree from make bindings), against the Monaco smoke sheet.
ADDRESS_CHECK_PY := .venv-address-check/bin/python
address-check-venv: bindings
	python3 -m venv .venv-address-check
	$(ADDRESS_CHECK_PY) -m pip install --quiet -r integrations/address-check/requirements-test.txt
	$(ADDRESS_CHECK_PY) -m pip install --quiet --force-reinstall --no-deps gridpin/target/wheels-dev/gridpin-*.whl
ifeq ($(UNAME_S),Darwin)
	$(ADDRESS_CHECK_PY) .github/macho_align.py "$$($(ADDRESS_CHECK_PY) -c 'import sysconfig; print(sysconfig.get_paths()["platlib"])')"/gridpin/_gridpin.abi3.so
endif

test-address-check: mc
	test -x $(ADDRESS_CHECK_PY) || { echo 'Run make address-check-venv first'; exit 1; }
	PYTHONPATH=integrations/address-check/src $(ADDRESS_CHECK_PY) -m pytest integrations/address-check/tests -q -p no:cacheprovider

# GridPin in LibreOffice Calc (integrations/libreoffice): the macro inside a real headless LibreOffice, a throwaway
# profile, gridpin serve on the Monaco smoke sheet (SOFFICE names soffice when it is not in /Applications).
test-libreoffice: mc engine
	python3 integrations/libreoffice/test/run.py

# GridPin Geocoder for QGIS (integrations/qgis): tests inside the official QGIS images
# (LTR and current release, pinned tags in the script), against the Monaco smoke sheet.
test-qgis: mc
	bash integrations/qgis/tests/run_in_docker.sh

# The archive uploaded to plugins.qgis.org: the plugin folder only, no caches.
qgis-plugin-zip:
	cd integrations/qgis && zip -qrX -FS gridpin_geocoder.zip gridpin_geocoder -x '*/__pycache__/*' '*.pyc' '*/.DS_Store'
	@ls -l integrations/qgis/gridpin_geocoder.zip

# Node.js package (integrations/node): the Node-API glue over gridpin-ffi, against the Monaco smoke sheet;
# its answers are compared with the CLI built by `engine`.
test-node: engine mc
	sh integrations/node/build.sh
	cd integrations/node && GRIDPIN_TEST_SHEET=$(CURDIR)/data/mc.bin node --test

# DuckDB extension against the Monaco smoke sheet
test-duckdb: bindings mc
	test -s duckdb-ext/gridpin_ext.duckdb_extension || { echo 'Run make duckdb-ext first'; exit 1; }
	GRIDPIN_TEST_SHEET=$$PWD/data/mc.bin $(DUCKDB_PYTHON) -m pytest duckdb-ext/test/test_extension.py -q

# Rebuild the Python binding after engine changes. Rebuild the DuckDB extension
# explicitly with duckdb-ext; only an explicit request starts that source build.
# Prerequisite for Python: a venv with maturin at .venv-py/.
# Platform-aware: the library name and DuckDB platform differ per OS
# (a hardcoded .dylib/osx_arm64 made this target unrunnable on the Linux CI).
UNAME_S := $(shell uname -s)
ifeq ($(UNAME_S),Darwin)
  EXT_LIB := libgridpin_ext.dylib
  DUCKDB_PLATFORM := osx_arm64
else ifeq ($(UNAME_S),Linux)
  EXT_LIB := libgridpin_ext.so
  DUCKDB_PLATFORM := linux_amd64
else
  EXT_LIB := gridpin_ext.dll
  DUCKDB_PLATFORM := windows_amd64
endif
# Extension version comes from its Cargo.toml — the single source;
# -dv v1.2.0 is the C_STRUCT ABI floor (stable since DuckDB 1.2.0), not the dep version.
EXT_VERSION := $(shell grep -m1 '^version' duckdb-ext/Cargo.toml | sed 's/.*"\(.*\)"/\1/')
# A built wheel, installed: `maturin develop` installs a mixed Rust/Python package as a link to this
# checkout's python/ folder, and .venv-py may be shared by several checkouts of the repository.
# The wheel name carries version and platform, so a rebuild overwrites the previous file.
bindings: engine
	cd gridpin && ../.venv-py/bin/maturin build --release -o target/wheels-dev
	.venv-py/bin/python -m pip install --quiet --force-reinstall --no-deps gridpin/target/wheels-dev/gridpin-*.whl
ifeq ($(UNAME_S),Darwin)
	# Some macOS linkers leave the string table misaligned and dyld refuses the module (see the script).
	.venv-py/bin/python .github/macho_align.py "$$(.venv-py/bin/python -c 'import sysconfig; print(sysconfig.get_paths()["platlib"])')"/gridpin/_gridpin.abi3.so
endif

# CPP ABI requires DuckDB v1.5.5 sources and the same runtime version.
# Supply an existing source checkout/archive; this target never downloads it.
DUCKDB_SOURCE_DIR ?= $(CURDIR)/duckdb-ext/duckdb
DUCKDB_BUILD_DIR ?= $(CURDIR)/duckdb-ext/build/release
DUCKDB_CMAKE_FLAGS ?=
DUCKDB_BUILD_JOBS ?= 4
DUCKDB_PYTHON ?= .venv-py/bin/python
duckdb-ext:
	test -f "$(DUCKDB_SOURCE_DIR)/CMakeLists.txt" || { echo 'Set DUCKDB_SOURCE_DIR to DuckDB v1.5.5 sources'; exit 1; }
	cmake -S "$(DUCKDB_SOURCE_DIR)" -B "$(DUCKDB_BUILD_DIR)" -DCMAKE_BUILD_TYPE=Release -DBUILD_UNITTESTS=OFF -DBUILD_SHELL=ON -DOVERRIDE_GIT_DESCRIBE=v1.5.5 -DDUCKDB_EXTENSION_CONFIGS="$(CURDIR)/duckdb-ext/extension_config.cmake" $(DUCKDB_CMAKE_FLAGS)
	cmake --build "$(DUCKDB_BUILD_DIR)" --target gridpin_ext_loadable_extension --parallel $(DUCKDB_BUILD_JOBS)
	cp "$(DUCKDB_BUILD_DIR)/extension/gridpin_ext/gridpin_ext.duckdb_extension" duckdb-ext/gridpin_ext.duckdb_extension

# License texts of the Rust libraries compiled into the wheel, the CLI archives (gridpin) and the
# DuckDB extension (duckdb-ext) and the npm package's native module (gridpin-ffi). Regenerate and commit after every Cargo.lock change: the release
# workflow refuses a THIRDPARTY.yml that no longer matches its lockfile. The generator must see the
# same features as the build: pyo3 is optional behind `python` (the wheel's [tool.maturin]
# features), and without it six compiled-in libraries go missing. The CLI links a subset of the
# same list. Needs: cargo install cargo-bundle-licenses --version 4.2.0 --locked
third-party-licenses:
	cd gridpin && cargo bundle-licenses --features python --format yaml --output THIRDPARTY.yml
	cd duckdb-ext && cargo bundle-licenses --format yaml --output THIRDPARTY.yml
	cd gridpin-ffi && cargo bundle-licenses --format yaml --output THIRDPARTY.yml
	python3 .github/thirdparty_licenses.py gridpin duckdb-ext gridpin-ffi

fr: engine
	nice -n 19 python3 prep/normalize.py
	nice -n 19 python3 prep/export_build.py
	GRIDPIN_REQUIRE_META=1 nice -n 19 $(BIN) build data/build_input.csv.gz data/france.bin $(MODELS) --meta data/fr_manifest.json

nl: engine
	nice -n 19 python3 prep/overture.py NL
	nice -n 19 python3 prep/export_build.py data/nl_norm.parquet data/build_nl.csv.gz
	GRIDPIN_REQUIRE_META=1 nice -n 19 $(BIN) build data/build_nl.csv.gz data/nl.bin $(MODELS) --meta data/nl_manifest.json

it: engine
	nice -n 19 python3 prep/overture.py IT
	nice -n 19 python3 prep/export_build.py data/it_norm.parquet data/build_it.csv.gz
	GRIDPIN_REQUIRE_META=1 nice -n 19 $(BIN) build data/build_it.csv.gz data/it.bin $(MODELS) --meta data/it_manifest.json

# Build from the accepted Spanish extract; source acquisition is a separate phase.
es: RULES=$(if $(wildcard rules),--rules rules/es,)
es: engine
	test -s data/es_norm.parquet
	$(if $(wildcard rules),python3 prep/es_rules.py,)
	nice -n 19 python3 prep/export_build.py data/es_norm.parquet data/build_es.csv.gz
	GRIDPIN_REQUIRE_META=1 nice -n 19 $(BIN) build data/build_es.csv.gz data/es.bin $(MODELS) --meta data/es_manifest.json

# Brazil: Overture 2026-08-19.0, whole country, one sheet. The extraction
# streams from S3 in two passes (prep/overture.py BR) and never holds the 74M rows.
br: RULES=$(if $(wildcard rules),--rules rules/br,)
br: engine
	nice -n 19 python3 prep/overture.py BR
	$(if $(wildcard rules),python3 prep/br_rules.py,)
	GRIDPIN_MEM=8GB nice -n 19 python3 prep/export_build.py data/br_norm.parquet data/build_br.csv.gz
	GRIDPIN_REQUIRE_META=1 nice -n 19 $(BIN) build data/build_br.csv.gz data/br.bin $(MODELS) --meta data/br_manifest.json

# United States: Overture 2026-09-23.1, only the 20 datasets with an explicit right
# to redistribute (prep/overture.py US_GREEN_DATASETS), 50 states + DC, one sheet marked as partial
# coverage. Streamed from S3 like BR; verbatim repeats are merged locally (us_stats: rows_duplicate).
# Rows without a city (about 4.7 M) get the nearest populated place of their state from GeoNames
# (CC BY 4.0) in a zero pass (us_stats: rows_nocity_src, umbrella_filled, umbrella_cross_state).
# Interpolation layer: TIGER/Line ADDRFEAT address ranges of the Census Bureau
# (public domain) become marked range points outside the ZIPs the point sources cover
# (prep/us_tiger.py); the city of a range is the USPS place of its ZIP (GeoNames postal codes,
# CC BY 4.0). `make tiger-fetch` downloads the 3 227 county files (2.7 GB) into TIGER_DIR.
TIGER_YEAR?=2025
TIGER_DIR?=data/tiger_addrfeat
GEONAMES_POSTAL_US=data/geonames_postal_us.txt
tiger-fetch:
	mkdir -p $(TIGER_DIR)
	curl -s https://www2.census.gov/geo/tiger/TIGER$(TIGER_YEAR)/ADDRFEAT/ \
	  | grep -o 'tl_$(TIGER_YEAR)_[0-9]\{5\}_addrfeat\.zip' | sort -u \
	  | xargs -P 4 -I{} sh -c 'test -s $(TIGER_DIR)/{} || curl -s -f -o $(TIGER_DIR)/{}.part https://www2.census.gov/geo/tiger/TIGER$(TIGER_YEAR)/ADDRFEAT/{} && mv $(TIGER_DIR)/{}.part $(TIGER_DIR)/{}'
	ls $(TIGER_DIR)/tl_$(TIGER_YEAR)_*_addrfeat.zip | wc -l

us: RULES=$(if $(wildcard rules),--rules rules/us,)
us: engine
	test -f $(GEONAMES_US) || python3 prep/fetch_zip.py https://download.geonames.org/export/dump/US.zip US.txt $(GEONAMES_US)
	test -f $(GEONAMES_POSTAL_US) || python3 prep/fetch_zip.py https://download.geonames.org/export/zip/US.zip US.txt $(GEONAMES_POSTAL_US)
	nice -n 19 python3 prep/overture.py US $(GEONAMES_US)
	$(if $(wildcard rules),python3 prep/us_rules.py,)
	GRIDPIN_MEM=8GB nice -n 19 python3 prep/us_tiger.py $(TIGER_DIR) $(GEONAMES_POSTAL_US) data/us_norm.parquet data/us_tiger.parquet --manifest data/us_manifest.json
	GRIDPIN_MEM=8GB nice -n 19 python3 prep/export_build.py data/us_norm.parquet,data/us_tiger.parquet data/build_us.csv.gz
	GRIDPIN_REQUIRE_META=1 nice -n 19 $(BIN) build data/build_us.csv.gz data/us.bin $(MODELS) --meta data/us_manifest.json

ca: RULES=$(if $(wildcard rules),--rules rules/ca,)
ca: engine
	test -f $(GEONAMES_CA) || python3 prep/fetch_zip.py https://download.geonames.org/export/dump/CA.zip CA.txt $(GEONAMES_CA)
	nice -n 19 python3 prep/overture.py CA $(GEONAMES_CA)
	$(if $(wildcard rules),python3 prep/ca_rules.py,)
	GRIDPIN_MEM=6GB nice -n 19 python3 prep/export_build.py data/ca_norm.parquet data/build_ca.csv.gz
	GRIDPIN_REQUIRE_META=1 nice -n 19 $(BIN) build data/build_ca.csv.gz data/ca.bin $(MODELS) --meta data/ca_manifest.json

# Mexico: Overture 2026-10-21.0, the INEGI dataset mx/countrywide; the municipality is the
# commune and the ISO 3166-2:MX code the state; rows without a municipality get the GeoNames umbrella city.
mx: RULES=$(if $(wildcard rules),--rules rules/mx,)
mx: engine
	test -f $(GEONAMES_MX) || python3 prep/fetch_zip.py https://download.geonames.org/export/dump/MX.zip MX.txt $(GEONAMES_MX)
	nice -n 19 python3 prep/overture.py MX $(GEONAMES_MX)
	$(if $(wildcard rules),python3 prep/mx_rules.py,)
	GRIDPIN_MEM=6GB nice -n 19 python3 prep/export_build.py data/mx_norm.parquet data/build_mx.csv.gz
	GRIDPIN_REQUIRE_META=1 nice -n 19 $(BIN) build data/build_mx.csv.gz data/mx.bin $(MODELS) --meta data/mx_manifest.json

# Australia: Overture 2026-10-21.0, the G-NAF dataset au/countrywide; every row has a locality and a
# state, so no GeoNames umbrella (the rule pack's place table comes from eval/reference/au).
au: RULES=$(if $(wildcard rules),--rules rules/au,)
au: engine
	nice -n 19 python3 prep/overture.py AU
	$(if $(wildcard rules),python3 prep/au_rules.py,)
	GRIDPIN_MEM=6GB nice -n 19 python3 prep/export_build.py data/au_norm.parquet data/build_au.csv.gz
	GRIDPIN_REQUIRE_META=1 nice -n 19 $(BIN) build data/build_au.csv.gz data/au.bin $(MODELS) --meta data/au_manifest.json

# Poland: Overture 2026-10-21.0, the 16 voivodeship datasets of PRG; every row has a place and a
# gmina, and a village without streets keeps its place name as the street (prep/overture.py); no GeoNames umbrella
# (the rule pack's place table comes from eval/reference/pl).
nz: RULES=$(if $(wildcard rules),--rules rules/nz,)
nz: engine
	nice -n 19 python3 prep/overture.py NZ
	$(if $(wildcard rules),python3 prep/nz_rules.py,)
	GRIDPIN_MEM=6GB nice -n 19 python3 prep/export_build.py data/nz_norm.parquet data/build_nz.csv.gz
	GRIDPIN_REQUIRE_META=1 nice -n 19 $(BIN) build data/build_nz.csv.gz data/nz.bin $(MODELS) --meta data/nz_manifest.json

# Belgium: Overture 2026-11-18.0 (BeST, three datasets) joined to the BOSA files of 2026-11-25 by record id
# (prep/be_best.py, ANSWERS §425); the place layout is GRIDPIN_BE_LAYOUT (z by default, docs/state/be-plan.md §5.1).
be: RULES=$(if $(wildcard rules),--rules rules/be,)
be: engine
	nice -n 19 python3 prep/overture.py BE
	GRIDPIN_MEM=6GB nice -n 19 python3 prep/export_build.py data/be_norm.parquet data/build_be.csv.gz
	$(if $(wildcard rules),nice -n 19 python3 prep/known_houses.py BE data/build_be.csv.gz eval/reference/be/known_houses.tsv.gz,)
	$(if $(wildcard rules),python3 prep/be_village_aliases.py data/build_be.csv.gz eval/reference/be/geonames-postal-BE.zip eval/reference/be/village_aliases.tsv.gz,)
	$(if $(wildcard rules),python3 prep/be_rules.py,)
	GRIDPIN_REQUIRE_META=1 nice -n 19 $(BIN) build data/build_be.csv.gz data/be.bin $(MODELS) --meta data/be_manifest.json

cz: RULES=$(if $(wildcard rules),--rules rules/cz,)
# The ČÚZK address file is the second input (prep/cz_ruian.py); GRIDPIN_CZ_LAYOUT picks the house-number layout.
cz: engine
	nice -n 19 python3 prep/overture.py CZ
	GRIDPIN_MEM=3GB nice -n 19 python3 prep/export_build.py data/cz_norm.parquet data/build_cz.csv.gz
	$(if $(wildcard rules),python3 prep/cz_rules.py,)
	GRIDPIN_REQUIRE_META=1 nice -n 19 $(BIN) build data/build_cz.csv.gz data/cz.bin $(MODELS) --meta data/cz_manifest.json

pt: RULES=$(if $(wildcard rules),--rules rules/pt,)
# CAOP 2025 of DGT is the second input (prep/pt_bnm.py); GRIDPIN_PT_LAYOUT picks the street-key layout (a, b, k, n2);
# the released sheet is layout b, so the recipe names it (prep/pt_bnm.py alone defaults to a).
pt: engine
	GRIDPIN_PT_LAYOUT=$${GRIDPIN_PT_LAYOUT:-b} nice -n 19 python3 prep/overture.py PT
	GRIDPIN_MEM=3GB nice -n 19 python3 prep/export_build.py data/pt_norm.parquet data/build_pt.csv.gz
	$(if $(wildcard rules),python3 prep/pt_rules.py,)
	GRIDPIN_REQUIRE_META=1 nice -n 19 $(BIN) build data/build_pt.csv.gz data/pt.bin $(MODELS) --meta data/pt_manifest.json

dk: RULES=$(if $(wildcard rules),--rules rules/dk,)
# Denmark is built from the address register DAR itself (data/dk_dar, not Overture); GRIDPIN_DK_LAYOUT picks the layout.
dk: engine
	nice -n 19 python3 prep/dk_dar.py
	GRIDPIN_MEM=3GB nice -n 19 python3 prep/export_build.py data/dk_norm.parquet data/build_dk.csv.gz
	$(if $(wildcard rules),python3 prep/unfolded_words.py data/build_dk.csv.gz eval/reference/dk/unfolded_words.tsv.gz --letters ø=oe$(comma)æ=ae --letters ø=o$(comma)æ=ae,)
	$(if $(wildcard rules),python3 prep/dk_rules.py,)
	GRIDPIN_REQUIRE_META=1 nice -n 19 $(BIN) build data/build_dk.csv.gz data/dk.bin $(MODELS) --meta data/dk_manifest.json

ch: RULES=$(if $(wildcard rules),--rules rules/ch,)
# Switzerland is built from the official address register itself (data/ch_gebadr, not Overture); GRIDPIN_CH_LAYOUT picks the layout.
ch: engine
	nice -n 19 python3 prep/ch_gebadr.py
	GRIDPIN_MEM=3GB nice -n 19 python3 prep/export_build.py data/ch_norm.parquet data/build_ch.csv.gz
	$(if $(wildcard rules),python3 prep/unfolded_words.py data/build_ch.csv.gz eval/reference/ch/unfolded_words.tsv.gz --shown ü=ue$(comma)ä=ae$(comma)ö=oe,)
	$(if $(wildcard rules),nice -n 19 python3 prep/ch_town_parts.py,)
	$(if $(wildcard rules),python3 prep/ch_rules.py,)
	GRIDPIN_REQUIRE_META=1 nice -n 19 $(BIN) build data/build_ch.csv.gz data/ch.bin $(MODELS) --meta data/ch_manifest.json

at: RULES=$(if $(wildcard rules),--rules rules/at,)
# Austria is built from the official address register itself (data/at_adrreg, not Overture); GRIDPIN_AT_LAYOUT picks the layout.
at: engine
	nice -n 19 python3 prep/at_adrreg.py
	GRIDPIN_MEM=3GB nice -n 19 python3 prep/export_build.py data/at_norm.parquet data/build_at.csv.gz
	$(if $(wildcard rules),python3 prep/unfolded_words.py data/build_at.csv.gz eval/reference/at/unfolded_words.tsv.gz --shown ü=ue$(comma)ä=ae$(comma)ö=oe,)
	$(if $(wildcard rules),nice -n 19 python3 prep/at_town_parts.py,)
	$(if $(wildcard rules),python3 prep/at_rules.py,)
	GRIDPIN_REQUIRE_META=1 nice -n 19 $(BIN) build data/build_at.csv.gz data/at.bin $(MODELS) --meta data/at_manifest.json

no: RULES=$(if $(wildcard rules),--rules rules/no,)
# Norway is built from the address file of the cadastre itself (data/no_matrikkel, not Overture); GRIDPIN_NO_LAYOUT picks the layout.
# "å" folds in the keys and "ø", "æ", "ŋ", "ŧ" stay, so the words without them come from four passes, merged with the rules.
no: engine
	nice -n 19 python3 prep/no_matrikkel.py
	GRIDPIN_MEM=3GB nice -n 19 python3 prep/export_build.py data/no_norm.parquet data/build_no.csv.gz
	$(if $(wildcard rules),python3 prep/unfolded_words.py data/build_no.csv.gz data/no_words_letters.tsv.gz --letters ø=oe$(comma)æ=ae$(comma)ŋ=n$(comma)ŧ=t --letters ø=o$(comma)æ=ae$(comma)ŋ=n$(comma)ŧ=t,)
	$(if $(wildcard rules),python3 prep/unfolded_words.py data/build_no.csv.gz data/no_words_shown.tsv.gz --shown å=aa,)
	$(if $(wildcard rules),python3 prep/unfolded_words.py data/build_no.csv.gz data/no_words_all_oe.tsv.gz --shown å=aa$(comma)ø=oe$(comma)æ=ae,)
	$(if $(wildcard rules),python3 prep/unfolded_words.py data/build_no.csv.gz data/no_words_all_o.tsv.gz --shown å=aa$(comma)ø=o$(comma)æ=ae,)
	$(if $(wildcard rules),python3 prep/no_rules.py --merge data/no_words_letters.tsv.gz data/no_words_shown.tsv.gz data/no_words_all_oe.tsv.gz data/no_words_all_o.tsv.gz,)
	$(if $(wildcard rules),python3 prep/no_ascii_aliases.py data/build_no.csv.gz eval/reference/no/ascii_aliases.tsv.gz && python3 prep/no_rules.py,)
	GRIDPIN_REQUIRE_META=1 nice -n 19 $(BIN) build data/build_no.csv.gz data/no.bin $(MODELS) --meta data/no_manifest.json

fi: RULES=$(if $(wildcard rules),--rules rules/fi,)
# Finland is built from the building addresses of the Ryhti register (data/fi_ryhti, not Overture); GRIDPIN_FI_LAYOUT picks the layout.
fi: engine
	nice -n 19 python3 prep/fi_ryhti.py
	GRIDPIN_MEM=3GB nice -n 19 python3 prep/export_build.py data/fi_norm.parquet data/build_fi.csv.gz
	$(if $(wildcard rules),python3 prep/unfolded_words.py data/build_fi.csv.gz eval/reference/fi/unfolded_words.tsv.gz --shown ä=ae$(comma)ö=oe$(comma)å=aa,)
	$(if $(wildcard rules),GRIDPIN_MEM=2GB nice -n 19 python3 prep/known_houses.py FI data/build_fi.csv.gz eval/reference/fi/known_houses.tsv.gz,)
	$(if $(wildcard rules),python3 prep/fi_rules.py,)
	GRIDPIN_REQUIRE_META=1 nice -n 19 $(BIN) build data/build_fi.csv.gz data/fi.bin $(MODELS) --meta data/fi_manifest.json

pl: RULES=$(if $(wildcard rules),--rules rules/pl,)
# The known houses (Overture places at a house) are read from the build input, so the rule pack follows it.
pl: engine
	nice -n 19 python3 prep/overture.py PL
	GRIDPIN_MEM=6GB nice -n 19 python3 prep/export_build.py data/pl_norm.parquet data/build_pl.csv.gz
	$(if $(wildcard rules),nice -n 19 python3 prep/known_houses.py PL data/build_pl.csv.gz eval/reference/pl/known_houses.tsv.gz,)
	$(if $(wildcard rules),python3 prep/unfolded_words.py data/build_pl.csv.gz eval/reference/pl/unfolded_words.tsv.gz,)
	$(if $(wildcard rules),python3 prep/pl_rules.py,)
	GRIDPIN_REQUIRE_META=1 nice -n 19 $(BIN) build data/build_pl.csv.gz data/pl.bin $(MODELS) --meta data/pl_manifest.json

rs: engine
	test -f $(GEONAMES_RS) || python3 prep/fetch_zip.py https://download.geonames.org/export/dump/RS.zip RS.txt $(GEONAMES_RS)
	nice -n 19 python3 prep/overture.py RS $(GEONAMES_RS)
	nice -n 19 python3 prep/export_build.py data/rs_norm.parquet data/build_rs.csv.gz
	GRIDPIN_REQUIRE_META=1 nice -n 19 $(BIN) build data/build_rs.csv.gz data/rs.bin $(MODELS) --meta data/rs_manifest.json

# Germany is intentionally not wired as three independently repeatable recipes.  Its
# release pin, shared cross-worktree lock, irrevocable receipt, local-toolchain
# preflight, run-scoped scratch and continuous disk checks live in one orchestrator.
# The target is one-shot: a receipt from an attempted run is never bypassed here.
DE_EXPECTED_SHA ?= $(shell git rev-parse --verify HEAD)
de: engine
	.venv-py/bin/python prep/de_build.py --expected-sha "$(DE_EXPECTED_SHA)"

# The ordinary target stays permanently blocked by attempt #1.  This distinct
# surface can consume only the fixed, owner-authorized attempt #2; there is no
# general attempt number, force, resume, or cleanup.
de-recovery: engine
	.venv-py/bin/python prep/de_build.py --recovery-attempt-2 --expected-sha "$(DE_EXPECTED_SHA)"

# A second fixed surface exists only for the separately authorized attempt #3.
# It has its own immutable receipt/auth/snapshot anchors and no attempt #4 form.
de-recovery-attempt-3: engine
	.venv-py/bin/python prep/de_build.py --recovery-attempt-3 --expected-sha "$(DE_EXPECTED_SHA)"

# Repeatable, offline product regression guard over the frozen Germany 5k.
# The output directory is content-addressed by track, HEAD, and shipping-sheet
# hash.  A repeated run is fail-closed unless the caller explicitly sets
# DE_REGRESS_FORCE=1; the manifest records that overwrite event.
# Since 0.10.0 the baseline is measured on the release sheet with Bavaria.
DE_REGRESS_INDEX ?= data/de_next.bin
DE_REGRESS_BASELINE ?= eval/de_regress_baseline.json
DE_REGRESS_OUTPUT_ROOT ?= eval/work/de_regress
DE_REGRESS_TIMEOUT ?= 3600
DE_REGRESS_FORCE_ARG = $(if $(filter 1,$(DE_REGRESS_FORCE)),--force,)
de-regress: engine
	.venv-py/bin/python eval/de_5k_regress.py --track clean --gridpin-bin "$(BIN)" \
		--index "$(DE_REGRESS_INDEX)" --baseline "$(DE_REGRESS_BASELINE)" \
		--output-root "$(DE_REGRESS_OUTPUT_ROOT)" --timeout "$(DE_REGRESS_TIMEOUT)" \
		$(DE_REGRESS_FORCE_ARG) $(DASHBOARD_AFTER_MEASUREMENT)

de-regress-dirty: engine
	.venv-py/bin/python eval/de_5k_regress.py --track dirty --gridpin-bin "$(BIN)" \
		--index "$(DE_REGRESS_INDEX)" --baseline "$(DE_REGRESS_BASELINE)" \
		--output-root "$(DE_REGRESS_OUTPUT_ROOT)" --timeout "$(DE_REGRESS_TIMEOUT)" \
		$(DE_REGRESS_FORCE_ARG) $(DASHBOARD_AFTER_MEASUREMENT)

# Run before engine/rule commits, using the already built candidate (no rebuild).
WIKIDATA4_BIN ?= $(BIN)
WIKIDATA4_BASELINE ?= eval/wikidata4_regress_baseline.json
WIKIDATA4_CORPUS_ROOT ?= eval/wikidata4
WIKIDATA4_INDEX_DIR ?= data
WIKIDATA4_OUTPUT_ROOT ?= eval/work/wikidata4_regress
WIKIDATA4_TIMEOUT ?= 3600
WIKIDATA4_HEAD_ARG = $(if $(WIKIDATA4_EXPECTED_HEAD),--expected-head "$(WIKIDATA4_EXPECTED_HEAD)",)
WIKIDATA4_ENGINE_ARG = $(if $(WIKIDATA4_EXPECTED_ENGINE_SHA256),--expected-engine-sha256 "$(WIKIDATA4_EXPECTED_ENGINE_SHA256)",)
.PHONY: wikidata4-regress
wikidata4-regress:
	.venv-py/bin/python eval/wikidata4_regress.py --gridpin-bin "$(WIKIDATA4_BIN)" \
		--baseline "$(WIKIDATA4_BASELINE)" --corpus-root "$(WIKIDATA4_CORPUS_ROOT)" \
		--index-dir "$(WIKIDATA4_INDEX_DIR)" --output-root "$(WIKIDATA4_OUTPUT_ROOT)" \
		--timeout "$(WIKIDATA4_TIMEOUT)" $(WIKIDATA4_HEAD_ARG) $(WIKIDATA4_ENGINE_ARG) $(DASHBOARD_AFTER_MEASUREMENT)

# Five-country guard, sequential even under make -j; use the existing engine.
.PHONY: cross-regress
cross-regress:
	$(MAKE) -o engine de-regress
	$(MAKE) -o engine wikidata4-regress

# POI layer (opt-in, a SEPARATE file — never mixed into the address index).
# The engine cascades when you pass it: --poi <file> / Geocoder(poi=...) / gridpin_load_poi.
fr-poi: engine
	nice -n 19 python3 prep/overture_places_layer.py FR
	nice -n 19 python3 prep/export_build.py data/fr_poi_norm.parquet data/build_frpoi.csv.gz
	GRIDPIN_REQUIRE_META=1 nice -n 19 $(BIN) build data/build_frpoi.csv.gz data/fr_poi.bin $(MODELS) --meta data/frpoi_manifest.json

# The same layer for any country: make poi COUNTRY=us [POI_RELEASE=2026-10-21.0] -> data/us_poi.bin
POI_RELEASE ?= 2026-10-21.0
POI_MEM ?= 6GB
poi: engine
	@test -n "$(COUNTRY)" || { echo "usage: make poi COUNTRY=<two-letter country code>"; exit 2; }
	# the US layer groups ~10M places: DuckDB's default 3GB cannot hold that grouping (it does not spill)
	GRIDPIN_MEM=$(POI_MEM) nice -n 19 python3 prep/overture_places_layer.py $(COUNTRY) --release $(POI_RELEASE)
	nice -n 19 python3 prep/export_build.py data/$(COUNTRY)_poi_norm.parquet data/build_$(COUNTRY)poi.csv.gz
	GRIDPIN_REQUIRE_META=1 nice -n 19 $(BIN) build data/build_$(COUNTRY)poi.csv.gz data/$(COUNTRY)_poi.bin $(MODELS) --meta data/$(COUNTRY)poi_manifest.json

# The world sheet of towns, as a release ships it: make world-places [POI_RELEASE=2026-10-21.0]
# -> data/world_places.bin (`country = world`, the rules section like the countries' place layers) and the builder's
# input data/world_places.input.csv, whose hash the passport names (for the signed snapshot of the inputs)
WORLD_LICENSE ?= ODbL-1.0 (Overture Maps divisions $(POI_RELEASE), from OpenStreetMap)
world-places: engine
	GRIDPIN_MEM=$(POI_MEM) nice -n 19 python3 prep/overture_world_places.py data/divisions_places__$(POI_RELEASE).parquet data/world_places.csv
	printf '{"country": "world"}\n' > data/world_places.meta.json
	GRIDPIN_REQUIRE_META=1 nice -n 19 $(BIN) build --places data/world_places.csv data/world_places.bin --first-wins \
		--license "$(WORLD_LICENSE)" $(RULES) --meta data/world_places.meta.json --keep-input data/world_places.input.csv

# Public smoke: a tiny country built from scratch — pipeline + engine on built-in defaults
mc: engine
	mkdir -p data
	# The smoke input is pinned to a versioned fixture, not a floating geofabrik `-latest`.
	# A `-latest` download let the SAME commit build from DIFFERENT bytes on different days
	# (geofabrik regenerates monaco daily), so a green smoke could not be reproduced. The fixture
	# is the retained europe/monaco extract; the checksum fails the build closed if the committed
	# bytes are ever altered or a partial checkout truncates them.
	cp eval/smoke/fixtures/monaco.osm.pbf data/monaco-latest.osm.pbf
	echo "58c25f4f88ae1321bf4fe45b0baf2c67cd1c4fe0441f8fde794c1074db46819a  data/monaco-latest.osm.pbf" | shasum -a 256 -c -
	nice -n 19 python3 prep/osm.py MC data/monaco-latest.osm.pbf
	nice -n 19 python3 prep/export_build.py data/mc_norm.parquet data/build_mc.csv.gz
	GRIDPIN_REQUIRE_META=1 nice -n 19 $(BIN) build data/build_mc.csv.gz data/mc.bin --meta data/mc_manifest.json

smoke: mc
	python3 eval/smoke/run.py $(BIN) data/mc.bin

# Photon-compatible loopback facade for interoperability tools such as
# geocoder-tester. One process serves one country sheet and has no dependencies
# beyond Python's standard library and the GridPin CLI.
http: engine
	test -n "$(INDEX)" || (echo "INDEX=/absolute/path/to/country.bin is required" >&2; exit 2)
	test -n "$(COUNTRY)" || (echo "COUNTRY=FR (or IT/NL/RS) is required" >&2; exit 2)
	python3 examples/gridpin_http.py --bin "$(BIN)" --index "$(INDEX)" --country "$(COUNTRY)"

# Offline observers for the public benchmark. This is safe for CI: it uses
# synthetic rows and a temporary fake CLI, never Wikidata or competitor APIs.
public-bench-contract:
	python3 eval/smoke/test_http_adapter_contract.py
	python3 eval/smoke/test_public_benchmark_contract.py
	python3 eval/smoke/test_public_benchmark_leaks.py

# Manual release comparison. It is intentionally excluded from CI. Truth,
# binary, sheets, endpoint status captures and the fresh result path are all
# externally supplied artifacts; this target never downloads or overwrites them.
PUBLIC_BENCH_CONTACT ?=
TRUTH ?=
RESULT ?=
GRIDPIN_BIN ?= $(BIN)
SHEET_FR ?=
SHEET_IT ?=
SHEET_NL ?=
SHEET_RS ?=
COMPETITOR ?=
PHOTON_URL ?=
PHOTON_STATUS_EVIDENCE ?=
PHOTON_NOT_RUN_REASON ?=
NOMINATIM_URL ?=
NOMINATIM_STATUS_EVIDENCE ?=
NOMINATIM_NOT_RUN_REASON ?=
ALLOW_PUBLIC_NOMINATIM ?=
PUBLIC_BENCH_PAUSE ?= 1.1
PUBLIC_BENCH_TIMEOUT ?= 30
PUBLIC_BENCH_WORK ?= public-bench-work/cache
PUBLIC_BENCH_SERVICE_ARGS = \
	$(if $(filter photon,$(COMPETITOR)),--competitor photon --photon-url "$(PHOTON_URL)" --photon-status-evidence "$(PHOTON_STATUS_EVIDENCE)") \
	$(if $(filter nominatim,$(COMPETITOR)),--competitor nominatim --nominatim-url "$(NOMINATIM_URL)" --nominatim-status-evidence "$(NOMINATIM_STATUS_EVIDENCE)") \
	$(if $(strip $(PHOTON_NOT_RUN_REASON)),--photon-not-run-reason "$(PHOTON_NOT_RUN_REASON)") \
	$(if $(strip $(NOMINATIM_NOT_RUN_REASON)),--nominatim-not-run-reason "$(NOMINATIM_NOT_RUN_REASON)") \
	$(if $(filter 1,$(ALLOW_PUBLIC_NOMINATIM)),--allow-public-services)
public-bench: public-bench-contract
	test -n "$(PUBLIC_BENCH_CONTACT)" || (echo "PUBLIC_BENCH_CONTACT is required" >&2; exit 2)
	test -f "$(TRUTH)" && test -f "$(TRUTH).manifest.json" || (echo "TRUTH and its .manifest.json sidecar are required" >&2; exit 2)
	test -n "$(RESULT)" && test ! -e "$(RESULT)" || (echo "RESULT must be a fresh, non-existing path" >&2; exit 2)
	test -x "$(GRIDPIN_BIN)" || (echo "GRIDPIN_BIN must name an executable GridPin binary" >&2; exit 2)
	test -f "$(SHEET_FR)" && test -f "$(SHEET_IT)" && test -f "$(SHEET_NL)" && test -f "$(SHEET_RS)" || (echo "all four SHEET_CC files are required" >&2; exit 2)
	test -n "$(COMPETITOR)" && test -z "$(filter-out photon nominatim,$(COMPETITOR))" || (echo "COMPETITOR must select photon, nominatim, or both" >&2; exit 2)
	$(if $(filter photon,$(COMPETITOR)),test -n "$(PHOTON_URL)" && test -f "$(PHOTON_STATUS_EVIDENCE)" || (echo "selected Photon requires PHOTON_URL and PHOTON_STATUS_EVIDENCE" >&2; exit 2),:)
	$(if $(filter nominatim,$(COMPETITOR)),test -n "$(NOMINATIM_URL)" && test -f "$(NOMINATIM_STATUS_EVIDENCE)" || (echo "selected Nominatim requires NOMINATIM_URL and NOMINATIM_STATUS_EVIDENCE" >&2; exit 2),:)
	$(if $(filter photon,$(COMPETITOR)),:,$(if $(strip $(PHOTON_NOT_RUN_REASON)),:,(echo "unselected Photon requires PHOTON_NOT_RUN_REASON" >&2; exit 2)))
	$(if $(filter nominatim,$(COMPETITOR)),:,$(if $(strip $(NOMINATIM_NOT_RUN_REASON)),:,(echo "unselected Nominatim requires NOMINATIM_NOT_RUN_REASON" >&2; exit 2)))
	python3 examples/public_benchmark.py run --truth "$(TRUTH)" \
		--gridpin-bin "$(GRIDPIN_BIN)" --sheet "FR=$(SHEET_FR)" --sheet "IT=$(SHEET_IT)" \
		--sheet "NL=$(SHEET_NL)" --sheet "RS=$(SHEET_RS)" \
		$(PUBLIC_BENCH_SERVICE_ARGS) \
		--user-agent "GridPin-public-benchmark/1.0 ($(PUBLIC_BENCH_CONTACT))" \
		--pause "$(PUBLIC_BENCH_PAUSE)" --timeout "$(PUBLIC_BENCH_TIMEOUT)" \
		--work "$(PUBLIC_BENCH_WORK)" --output "$(RESULT)"
