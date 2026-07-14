# Spaceflights — dataset validation demo

A standard [Kedro spaceflights](https://docs.kedro.org/en/stable/tutorial/spaceflights_tutorial.html) project demonstrating **catalog-native dataset validation**: declare a validator on a catalog entry, and the catalog enforces it on every load and save — in `kedro run`, notebooks, and CI alike.

- Proposal & discussion: [kedro-org/kedro#5602](https://github.com/kedro-org/kedro/discussions/5602)
- Implementation branch: [`feat/kep10-dataset-validation`](https://github.com/kedro-org/kedro/tree/feat/kep10-dataset-validation)

## What's different from a stock spaceflights project

Two contracts, declared in [`conf/base/catalog.yml`](conf/base/catalog.yml):

```yaml
companies:
  type: pandas.CSVDataset
  filepath: data/01_raw/companies.csv
  validator: spaceflights_validation_demo.schemas.companies.RawCompaniesSchema

preprocessed_companies:
  type: pandas.ParquetDataset
  filepath: data/02_intermediate/preprocessed_companies.parquet
  validator:
    class: spaceflights_validation_demo.schemas.companies.PreprocessedCompaniesSchema
    on: [save]          # validate the node's output BEFORE it is written
```

The schemas live in [`src/spaceflights_validation_demo/schemas/companies.py`](src/spaceflights_validation_demo/schemas/companies.py) — plain Pandera. The node code is completely unchanged.

## Setup

> Requires the feature branch of Kedro (installed by requirements.txt). Stock Kedro
> will run this project but silently skip validation.

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

## The demo

**1. Green run — both contracts active:**

```bash
kedro run --pipeline data_processing
```

**2. The supplier breaks the file:**

```bash
./demo_break.sh          # appends a duplicate id, a malformed rating, an invalid flag
kedro run --pipeline data_processing
```

The run fails at the I/O boundary, before any node executes, with every failed check reported at once:

```
DataValidationError: Validation failed for dataset 'companies' on load
3 check(s) failed — 4 failure case(s):
  - id: field_uniqueness            — 2 cases (e.g. 3888, 3888)
  - company_rating: str_matches     — 1 case  (e.g. not-a-rating)
  - iata_approved: isin(['t','f'])  — 1 case  (e.g. x)
```

Nothing was written to disk.

**3. The same broken file, validation off** — this is what you get today:

```bash
KEDRO_DATASET_VALIDATION=0 kedro run --pipeline data_processing
# ...ValueError: could not convert string to float: 'not-a-rating'   (deep inside a node)
```

One env var is also the emergency kill switch — no code or config change needed.

**4. Restore:**

```bash
./demo_restore.sh
```

**5. It works outside `kedro run` too** — in `kedro ipython` or a notebook:

```python
catalog.load("companies")                    # validates on load; dtypes coerced by the contract

from kedro.validation import validate_catalog_dataset
validate_catalog_dataset(catalog, "companies")   # returns a result object — never raises
```

## How it works (short version)

Catalog build parses the `validator:` key into a spec — strings only, no imports, zero
build cost. On `catalog.load()`/`catalog.save()` the data passes through a validation
step: datasets without a validator pay a dictionary miss; declared validators resolve
lazily on first use. Failures raise a `DataValidationError` naming the dataset, the
mode, and every failed check (grouped, with capped examples). Save-side validation
runs before the write, so invalid data never lands on disk. Full design in the
[proposal discussion](https://github.com/kedro-org/kedro/discussions/5602).
