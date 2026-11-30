
"""AI use-case scorer and adoption ROI model (same math as the browser demo)."""
from __future__ import annotations

from dataclasses import dataclass

FACTORS = (
    ("impact", "Business impact", 0.30, +1),
    ("reach", "People reached", 0.20, +1),
    ("data", "Data readiness", 0.20, +1),
    ("effort", "Implementation effort", 0.15, -1),
    ("risk", "Risk if it goes wrong", 0.15, -1),
)


@dataclass
class Score:
    score: int
    verdict: str
    why: str


def score_use_case(impact: int, reach: int, data: int, effort: int, risk: int) -> Score:
    vals = dict(impact=impact, reach=reach, data=data, effort=effort, risk=risk)
    for k, v in vals.items():
        if not 1 <= v <= 5:
            raise ValueError(f"{k} must be 1 to 5")
    raw = sum((vals[k] if d > 0 else 6 - vals[k]) * w for k, _, w, d in FACTORS)
    s = round(raw / 5 * 100)
    if risk == 5:
        return Score(s, "Governance first", "Maximum risk caps the verdict: route it through governance review before any pilot.")
    if data <= 2:
        return Score(s, "Fix the data first", f"Data readiness of {data}/5 caps the verdict. A pilot on unready data teaches the field to distrust the tool.")
    if s >= 70:
        return Score(s, "Pilot now", "Strong value against manageable effort and risk. Assign a champion, run a 4-week pilot, report on telemetry.")
    if s >= 45:
        return Score(s, "Queue for next wave", "Worth doing, not first. Revisit after the current pilot proves the adoption motion.")
    return Score(s, "Park it", "Low return for the effort and risk today. Log it so the idea is honored, then move on.")


def adoption_roi(users: int, hours_saved_per_week: float, loaded_rate: float, annual_cost: float,
                 working_weeks: int = 46) -> dict:
    """Gross annual value of time saved versus tool cost. Inputs are assumptions you defend in the room."""
    hours_year = users * hours_saved_per_week * working_weeks
    value = hours_year * loaded_rate
    return {"hours_per_year": hours_year, "value": value, "net": value - annual_cost,
            "multiple": (value / annual_cost) if annual_cost else float("inf")}

