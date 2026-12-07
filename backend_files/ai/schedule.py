"""Dose dates for the PEP tracker, computed from the date of the first dose (Day 0)."""
from datetime import timedelta

SCHEDULES = {
    "ID": [0, 3, 7],                  # Intradermal
    "IM": [0, 3, 7, 14, 28],          # Intramuscular
    "BOOSTER": [0, 3],                # Previously vaccinated
}


def due_dates(first_dose, schedule):
    """first_dose: datetime.date. schedule: "ID", "IM" or "BOOSTER"."""
    return [{"day": d, "due_date": first_dose + timedelta(days=d)} for d in SCHEDULES[schedule]]
