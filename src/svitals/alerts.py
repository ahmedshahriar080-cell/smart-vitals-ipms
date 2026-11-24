"""R4 and alarm-fatigue control: when does a Critical reading become an alert?

Policy (my design, tested in notebook 03):
  * an alert needs `confirm_n` Critical readings in a row (default 2), or one very sure reading (P(Critical) >= sure_p);
  * one alert per episode: after an alert, no new alert until the patient has had `reset_after` non-Critical readings in a row.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class AlertPolicy:
    confirm_n: int = 2
    sure_p: float = 0.90
    reset_after: int = 10


def new_state():
    return {"consec_critical": 0, "episode_open": False, "noncritical_streak": 0}


def update_alert_state(state, status, p_critical, policy=AlertPolicy()):
    """Feed one classified reading (in time order). Returns (new_state, fire_alert)."""
    s = dict(state)
    fire = False
    if status == "Critical":
        s["consec_critical"] += 1
        s["noncritical_streak"] = 0
        sure = p_critical is not None and p_critical >= policy.sure_p
        if not s["episode_open"] and (s["consec_critical"] >= policy.confirm_n or sure):
            s["episode_open"] = True
            fire = True
    else:
        s["consec_critical"] = 0
        s["noncritical_streak"] += 1
        if s["episode_open"] and s["noncritical_streak"] >= policy.reset_after:
            s["episode_open"] = False
    return s, fire
