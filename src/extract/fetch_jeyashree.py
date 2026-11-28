"""Fetch the open-access 2020 verification paper and extract its Table 2.

Source: Jeyashree K et al. Estimation of tuberculosis incidence at subnational level using three methods to
monitor progress towards ending TB in India, 2015-2020. BMJ Open 2022;12:e060197 (PMC9340578, CC BY-NC).
The XML is kept out of the repository; its SHA-256 is recorded in data_raw/jeyashree2022.sha256.

Usage: python -I src/extract/fetch_jeyashree.py            (fetch if data_raw/jeyashree2022.xml is absent)
"""
from __future__ import annotations

import csv
import hashlib
import html
import json
import re
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
URL = "https://www.ebi.ac.uk/europepmc/webservices/rest/PMC9340578/fullTextXML"
XML = ROOT / "data_raw" / "jeyashree2022.xml"
SHA = ROOT / "data_raw" / "jeyashree2022.sha256"
CSV_OUT = ROOT / "data" / "jeyashree2022_table2.csv"
REPORTED = ROOT / "data" / "jeyashree2022_reported.json"
COLUMNS = ["state", "district", "inc_indirect", "inc_direct", "inc_drug", "baseline",
           "dec_indirect_pub", "dec_direct_pub", "dec_drug_pub"]


def fetch() -> bytes:
    if not XML.exists():
        req = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0 (research client)"})
        with urllib.request.urlopen(req, timeout=60) as r:
            XML.write_bytes(r.read())
    data = XML.read_bytes()
    SHA.write_text(f"{hashlib.sha256(data).hexdigest()}  jeyashree2022.xml\n", encoding="utf-8")
    return data


def _text(cell: str) -> str:
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", cell))).strip()


def _num(s: str) -> str:
    s = s.replace("−", "-").replace("–", "-").strip()
    if s in {"", "NA", "-"}:
        return ""
    float(s)  # raises if not numeric
    return s


def parse_table2(xml: str) -> list[dict[str, str]]:
    tables = re.findall(r"<table-wrap.*?</table-wrap>", xml, re.S)
    t2 = next(t for t in tables if "Baseline incidence" in t and "drug data" in t)
    out, state = [], ""
    for tr in re.findall(r"<tr>(.*?)</tr>", t2, re.S)[1:]:
        cells = [_text(c) for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", tr, re.S)]
        if len(cells) == 9:
            state = cells[0]
            cells = cells[1:]
        if len(cells) != 8:
            raise ValueError(f"unexpected row: {cells}")
        out.append(dict(zip(COLUMNS, [state, cells[0]] + [_num(c) for c in cells[1:]])))
    return out


def mismatches(rows: list[dict[str, str]]) -> list[dict]:
    res = []
    for r in rows:
        b = float(r["baseline"])
        for m in ("indirect", "direct", "drug"):
            if r[f"inc_{m}"] == "" or r[f"dec_{m}_pub"] == "":
                continue
            calc = round(100 * (b - float(r[f"inc_{m}"])) / b)
            if abs(calc - float(r[f"dec_{m}_pub"])) > 1:
                res.append({"district": r["district"], "method": m, "published": float(r[f"dec_{m}_pub"]),
                            "recomputed": calc})
    return res


def main() -> None:
    rows = parse_table2(fetch().decode("utf-8"))
    CSV_OUT.parent.mkdir(exist_ok=True)
    with CSV_OUT.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    reported = {
        "districts_awarded": 35, "bronze": 29, "silver": 4, "gold": 1, "tb_free": 1,
        "source": "India TB Report 2023, section on subnational certification, 2020 round (district awards: "
                  "Bronze 29, Silver 4, Gold 1, TB Free 1; 67 district claims); Jeyashree 2022 abstract: 35 "
                  "districts with >= 20% decline, two districts declared TB free (Budgam and Lakshadweep, the "
                  "latter also awarded as a UT).",
        "decline_mismatches": mismatches(rows),
        "n_rows": len(rows),
    }
    REPORTED.write_text(json.dumps(reported, indent=2) + "\n", encoding="utf-8")
    print(f"{len(rows)} rows; {len(reported['decline_mismatches'])} decline mismatches")


if __name__ == "__main__":
    main()
