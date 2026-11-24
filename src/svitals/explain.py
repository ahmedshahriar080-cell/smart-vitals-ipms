"""Why did this reading raise an alert? Shows the clinician which vitals are outside the safe ranges, using the same
points rule that made the labels, plus the model's confidence. The clinician decides; this only helps."""
from .labels import score_reading
from .vitals import NAMES, UNITS


def reasons(vitals, diabetic, p_critical=None, limit=3):
    """A list of short sentences, the vitals worth the most points first."""
    scored = score_reading(vitals, diabetic)
    items = sorted(((pts, name) for name, pts in scored["per_vital"].items() if pts > 0), reverse=True)
    out = [f"{NAMES[n]} {vitals[n]:g} {UNITS[n]} ({pts} point{'s' if pts > 1 else ''})" for pts, n in items[:limit]]
    if not out:
        out.append("No single vital is far outside its range: the model saw a combination or a trend")
    if p_critical is not None:
        out.append(f"Model confidence for Critical: {p_critical:.0%}")
    return out
