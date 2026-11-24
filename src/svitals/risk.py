"""R1: group patients into Low, Medium and High risk from their chronic conditions and clinical history."""

CONDITION_POINTS = {"hypertension": 1, "diabetes": 1, "arrhythmia": 2}


def risk_points(conditions, age, admissions_last_year):
    """Points for the conditions (hypertension 1, diabetes 1, arrhythmia 2), age 65 or over (+1), and one point for each
    hospital admission in the last 12 months (at most 2). These weights are my own assumption, not clinical guidance."""
    pts = sum(CONDITION_POINTS.get(c.lower(), 0) for c in set(conditions))
    pts += 1 if age >= 65 else 0
    pts += min(max(int(admissions_last_year), 0), 2)
    return pts


def risk_level(conditions, age, admissions_last_year):
    """1 = Low (0 to 1 points), 2 = Medium (2 to 3 points), 3 = High (4 or more)."""
    pts = risk_points(conditions, age, admissions_last_year)
    return 1 if pts <= 1 else 2 if pts <= 3 else 3
