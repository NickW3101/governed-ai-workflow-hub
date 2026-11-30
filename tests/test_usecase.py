
import pytest

from hub.usecase import adoption_roi, score_use_case


def test_strong_case_pilots_now():
    assert score_use_case(5, 4, 4, 2, 2).verdict == "Pilot now"


def test_max_risk_caps_verdict():
    assert score_use_case(5, 5, 5, 1, 5).verdict == "Governance first"


def test_unready_data_caps_verdict():
    assert score_use_case(5, 5, 2, 1, 1).verdict == "Fix the data first"


def test_score_bounds():
    assert score_use_case(5, 5, 5, 1, 1).score == 100
    assert score_use_case(1, 1, 3, 5, 4).verdict == "Park it"
    with pytest.raises(ValueError):
        score_use_case(6, 1, 1, 1, 1)


def test_roi_math():
    r = adoption_roi(users=10, hours_saved_per_week=2, loaded_rate=50, annual_cost=10_000)
    assert r["hours_per_year"] == 920 and r["value"] == 46_000 and r["net"] == 36_000
    assert r["multiple"] == pytest.approx(4.6)

