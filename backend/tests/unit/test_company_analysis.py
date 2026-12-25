from datetime import date

from careerlens.company_analysis import analysis, validation_report


def test_analysis_counts_and_hides_no_rows():
    assert analysis([])["count"] == 0


def test_analysis_handles_single_class_filtered_slice():
    result = analysis([("one", "fictional", "clear planning", date(2024, 1, 1))])
    assert result["count"] == 1
    assert result["distribution"] == {"positive": 1}
    assert result["themes"] == []


def test_analysis_produces_dates_distribution_and_themes():
    rows = [
        (str(i), "fictional", f"team {tone} planning", date(2024, 1, i + 1))
        for i, tone in enumerate(("clear", "confusing", "routine") * 4)
    ]
    result = analysis(rows)
    assert result["count"] == 12
    assert result["starts"] == "2024-01-01"
    assert result["ends"] == "2024-01-12"
    assert sum(result["distribution"].values()) == 12
    assert result["themes"]


def test_frozen_grouped_validation_report():
    result = validation_report()
    assert result["train_count"] > 0
    assert result["validation_count"] > 0
    assert "macro avg" in result["metrics"]
