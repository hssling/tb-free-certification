import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CSV = ROOT / "data" / "jeyashree2022_table2.csv"
REPORTED = ROOT / "data" / "jeyashree2022_reported.json"


def rows():
    with CSV.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def by_district(name):
    return next(r for r in rows() if r["district"] == name)


def test_row_count_and_columns():
    r = rows()
    assert len(r) == 73
    assert list(r[0].keys()) == ["state", "district", "inc_indirect", "inc_direct", "inc_drug", "baseline",
                                 "dec_indirect_pub", "dec_direct_pub", "dec_drug_pub"]


def test_missing_drug_estimate_is_empty():
    assert by_district("Kiphire")["inc_drug"] == ""


def test_unicode_minus_and_en_dash_parsed_negative():
    assert float(by_district("Tirap")["dec_indirect_pub"]) == -34
    assert float(by_district("Vizianagaram")["dec_direct_pub"]) == -1


def test_state_carried_forward():
    assert by_district("Vizianagaram")["state"] == "Andhra Pradesh"
    assert by_district("Purba Medinipur")["state"] == "West Bengal"


def test_published_declines_match_incidences_or_are_listed():
    rep = json.loads(REPORTED.read_text(encoding="utf-8"))
    listed = {(m["district"], m["method"]) for m in rep["decline_mismatches"]}
    for r in rows():
        b = float(r["baseline"])
        for m in ("indirect", "direct", "drug"):
            if r[f"inc_{m}"] == "":
                continue
            calc = round(100 * (b - float(r[f"inc_{m}"])) / b)
            if abs(calc - float(r[f"dec_{m}_pub"])) > 1:
                assert (r["district"], m) in listed


def test_reported_counts_have_source():
    rep = json.loads(REPORTED.read_text(encoding="utf-8"))
    assert rep["districts_awarded"] == 35
    assert (rep["bronze"], rep["silver"], rep["gold"], rep["tb_free"]) == (29, 4, 1, 1)
    assert rep["source"]
