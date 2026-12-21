# BioGAT-Rehab · Skeleton data validation

A Python toolkit for checking skeleton recordings before rehabilitation movement research. It validates the structure of two dataset formats, reports duplicate sequences, and makes malformed input fail a batch run. The graph model remains proposed work.

## Reproduce the checks

Use an isolated Python 3.12 environment. A CPU is sufficient for the tests.

```bash
python -m pip install torch==2.12.0 --index-url https://download.pytorch.org/whl/cpu
python -m pip install numpy pyyaml tensorboard pytest
python -m pytest -q
```

The 35 tests cover both file grammars, missing values, duplicates, labels, configuration, seeded tensors across independent processes and logging. The original full research dependencies remain in `requirements.txt`. They are unnecessary for the parser demonstration.

## Data flow

```mermaid
flowchart LR
    Files[Authorized skeleton sequences] --> Index[Manifest with file hashes]
    Index --> Parse[Frame and joint parser]
    Parse --> Checks[Shape, finite values and duplicate checks]
    Checks --> Report[JSON report and process exit status]
```

For the [documented conversions](docs/data_formats.md), KIMORE uses 25 joints with eight fields per joint. UI-PRMD uses 22 joints with nine fields. The parser expects one body per frame. It rejects truncated rows, wrong counts and trailing data.

With authorized converted files under `data/raw/kimore/` and `data/raw/ui-prmd/`, run `python scripts/build_manifest.py`, then `python scripts/run_validation.py`. Inspect `data/validation_report.json`. An empty manifest, malformed recording, duplicate sequence or failed check produces a nonzero exit status. Absent label checks remain explicitly skipped. A skipped label check provides no evidence of label quality.

The review used generated fixtures only. The original recordings and labels were not redistributed. No GATv2 model was trained or evaluated. Verify the source permissions and conversion details before using the data.

## Subject-disjoint evaluation

After a successful validation run, use `python scripts/split_manifest.py --seed 42`. The command creates `data/split.csv` without overwriting an existing output. It assigns the same normalized subject ID within one dataset to a single fold. Per dataset, approximately 15% of subjects go to validation, 15% to test and the rest to training. Each dataset needs at least three distinct subjects.

The [splitter](src/biogat/data/split.py) rejects duplicate sequence hashes, invalid IDs and duplicate paths. Dataset and subject ID together identify a participant. Confirm that identifiers represent the same individuals across sessions and check for people appearing in both datasets before relying on this partition. The partition balances subject counts only. It cannot guarantee a balanced clinical label distribution.

[Four tests](tests/test_split.py) cover overlap, row ordering, duplicate recordings, insufficient subjects and overwrite protection. The next useful experiment is an independently labeled baseline on held-out subjects.

No new license has been granted.
