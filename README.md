# simple-etl-deduper

Tiny ETL pipeline for a CSV:
- normalize fields (trim/case/phone/email)
- validate required columns
- dedupe rows (exact + near-duplicate name matching)

## Run

```bash
cd projects/simple-etl-deduper
python3 main.py data/people_raw.csv out/people_clean.csv --report out/report.txt
```

## Notes

Near-duplicate matching uses a simple token-based Jaccard similarity (good enough for small datasets).

