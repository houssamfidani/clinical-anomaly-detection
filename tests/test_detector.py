import pandas as pd
import pytest

from detector import Schema, find_anomalies


def test_unseen_category_identifies_the_original_cell():
    expert = pd.DataFrame({"stage": ["II"]})
    extracted = pd.DataFrame({"stage": [" II ", " VII "]}, index=[5, 5])
    original = extracted.copy()

    report = find_anomalies(expert, extracted, Schema({"stage": "category"}))

    assert report.to_dict("records") == [
        {
            "row": 2,
            "variable": "stage",
            "value": " VII ",
            "reason": "Category absent from expert data",
        }
    ]
    pd.testing.assert_frame_equal(extracted, original)


def test_missing_required_stage():
    schema = Schema({"stage": "category"}, required=("stage",))
    expert = pd.DataFrame({"stage": ["II"]})
    extracted = pd.DataFrame({"stage": [" "]})

    report = find_anomalies(expert, extracted, schema)

    assert report["reason"].tolist() == ["Missing required value"]


def test_invalid_and_out_of_range_years():
    expert = pd.DataFrame({"year": [2018, 2024]})
    extracted = pd.DataFrame({"year": ["2018.5", "800", "2024", " "]})

    report = find_anomalies(expert, extracted, Schema({"year": "year"}))

    assert report["row"].tolist() == [1, 2]
    assert report["reason"].tolist() == ["Invalid year", "Outside expert range [2018, 2024]"]


def test_treatment_before_diagnosis():
    schema = Schema({"dx": "year", "tx": "year"}, chronology=(("dx", "tx"),))
    expert = pd.DataFrame({"dx": [2000, 2020], "tx": [2000, 2020]})
    extracted = pd.DataFrame({"dx": [2020, 2020, None], "tx": [2001, 2020, 2020]})

    report = find_anomalies(expert, extracted, schema)

    assert report["row"].tolist() == [1]
    assert report["reason"].tolist() == ["Inconsistent: before dx"]


def test_invalid_expert_year():
    expert = pd.DataFrame({"year": ["bad"]})
    with pytest.raises(ValueError, match="Expert column"):
        find_anomalies(expert, pd.DataFrame({"year": [2020]}), Schema({"year": "year"}))


def test_missing_column():
    expert = pd.DataFrame({"year": [2020]})
    with pytest.raises(ValueError, match="Missing columns: .*'year'"):
        find_anomalies(expert, pd.DataFrame(), Schema({"year": "year"}))
