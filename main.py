from __future__ import annotations

import argparse
import csv
import re
from dataclasses import dataclass
from pathlib import Path


RE_SPACES = re.compile(r"\s+")
RE_NON_DIGIT = re.compile(r"\D+")


def norm_spaces(s: str) -> str:
    return RE_SPACES.sub(" ", s.strip())


def norm_email(s: str) -> str:
    s = norm_spaces(s).lower()
    return s


def norm_phone(s: str) -> str:
    digits = RE_NON_DIGIT.sub("", s)
    # keep last 10 digits if longer (naive but practical for sample data)
    if len(digits) > 10:
        digits = digits[-10:]
    return digits


def tokens(s: str) -> set[str]:
    s = norm_spaces(s).lower()
    return {t for t in re.split(r"[^a-z0-9]+", s) if t}


def jaccard(a: set[str], b: set[str]) -> float:
    if not a and not b:
        return 1.0
    if not a or not b:
        return 0.0
    inter = len(a & b)
    union = len(a | b)
    return inter / union


@dataclass(frozen=True)
class Row:
    name: str
    email: str
    phone: str
    city: str

    def exact_key(self) -> tuple[str, str, str]:
        return (self.email, self.phone, self.name)

    def approx_sig(self) -> tuple[frozenset[str], str]:
        return (frozenset(tokens(self.name)), self.city)


def read_rows(path: Path) -> list[Row]:
    rows: list[Row] = []
    with path.open("r", encoding="utf-8", newline="") as f:
        r = csv.DictReader(f)
        required = {"name", "email", "phone", "city"}
        if not required.issubset(set(r.fieldnames or [])):
            missing = sorted(required - set(r.fieldnames or []))
            raise SystemExit(f"missing columns: {missing}")
        for d in r:
            rows.append(
                Row(
                    name=norm_spaces(d["name"]),
                    email=norm_email(d["email"]),
                    phone=norm_phone(d["phone"]),
                    city=norm_spaces(d["city"]).title(),
                )
            )
    return rows


def dedupe(rows: list[Row], name_sim_threshold: float = 0.8) -> tuple[list[Row], dict[str, int]]:
    kept: list[Row] = []
    stats = {"input": len(rows), "kept": 0, "exact_dupes": 0, "near_dupes": 0}

    seen_exact: set[tuple[str, str, str]] = set()
    # "blocking" by city for cheap near-dup checking
    by_city: dict[str, list[tuple[Row, set[str]]]] = {}

    for row in rows:
        k = row.exact_key()
        if k in seen_exact:
            stats["exact_dupes"] += 1
            continue

        name_toks = tokens(row.name)
        bucket = by_city.setdefault(row.city, [])
        is_near = False
        for other, other_toks in bucket:
            if row.email and other.email and row.email == other.email:
                is_near = True
                break
            if row.phone and other.phone and row.phone == other.phone:
                is_near = True
                break
            if jaccard(name_toks, other_toks) >= name_sim_threshold:
                is_near = True
                break

        if is_near:
            stats["near_dupes"] += 1
            continue

        seen_exact.add(k)
        bucket.append((row, name_toks))
        kept.append(row)

    stats["kept"] = len(kept)
    return kept, stats


def write_rows(path: Path, rows: list[Row]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["name", "email", "phone", "city"])
        for r in rows:
            w.writerow([r.name, r.email, r.phone, r.city])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("input_csv", type=Path)
    ap.add_argument("output_csv", type=Path)
    ap.add_argument("--report", type=Path, default=None)
    ap.add_argument("--name-threshold", type=float, default=0.8)
    args = ap.parse_args()

    rows = read_rows(args.input_csv)
    kept, stats = dedupe(rows, name_sim_threshold=args.name_threshold)
    write_rows(args.output_csv, kept)

    report = "\n".join([f"{k}={v}" for k, v in stats.items()]) + "\n"
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(report, encoding="utf-8")
    print(report, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

