"""Vaccination card reader.

read_card(path)                  -> raw dict from the rabies-ocr model
extract_fields(raw, clinics)     -> (status, fields)
field_sources(submitted, fields) -> which fields count as "ai" and which as "user"

status is one of:
  "ok"          card read; use `fields` to pre-fill the form
  "invalid"     not a vaccination card (selfie, random photo...): show INVALID_MSG
  "unreadable"  the AI gave no usable answer: let the user fill everything manually

fields[name] = {"value": ..., "trusted": bool}
  trusted=True   the AI read it and it passed a check. Safe to save as an "ai" answer.
  trusted=False  only a suggestion. The user must confirm it, so it is saved as a "user" answer.
  value=None     nothing found. The user answers it manually.
"""
import json
from datetime import date
from difflib import get_close_matches

from .client import client, model_name

INVALID_MSG = "Please upload a valid vaccination card."
BRANDS = ["SPEEDA", "VERORAB", "RABIPUR", "ABHAYRAB", "VAXIRAB"]
FIELDS = ("clinic", "first_dose_date", "vaccine_brand", "exposure_category", "rig_given")
_EMPTY = {"", "null", "none", "n/a", "unknown"}


def _clean(value):
    """The model sometimes writes the word "null" instead of an empty value."""
    if value is None:
        return None
    text = str(value).strip()
    return None if text.lower() in _EMPTY else text


def read_card(path):
    r = client().chat(
        model=model_name("ocr"),
        messages=[{"role": "user", "content": "Read this vaccination card.", "images": [path]}],
        format="json",
        options={"temperature": 0},
    )
    try:
        data = json.loads(r["message"]["content"])
    except (json.JSONDecodeError, KeyError, TypeError):
        return {}
    return data if isinstance(data, dict) else {}


def extract_fields(raw, clinics):
    """clinics = {"Project 6 Health Center": 12, ...}  (name -> id in your database)."""
    if not raw:
        return "unreadable", {}
    if raw.get("image_type") != "vaccination_card":
        return "invalid", {}

    fields = {name: {"value": None, "trusted": False} for name in FIELDS}

    # Date of first dose (Day 0): trusted when it is a real date that is not in the future
    day0 = _clean(raw.get("day0_date"))
    try:
        parsed = date.fromisoformat(day0) if day0 else None
    except ValueError:
        parsed = None
    if parsed:
        fields["first_dose_date"] = {
            "value": parsed.isoformat(),
            "trusted": date(2015, 1, 1) < parsed <= date.today(),
        }

    # Vaccine brand: trusted only when it matches a known brand
    brand = (_clean(raw.get("vaccine_brand")) or "").upper()
    hit = get_close_matches(brand, BRANDS, n=1, cutoff=0.8)
    if hit:
        fields["vaccine_brand"] = {"value": hit[0], "trusted": True}

    # Where vaccinated: trusted only when it matches a clinic in your own table
    place = (_clean(raw.get("where_vaccinated")) or "").lower()
    by_name = {name.lower(): clinic_id for name, clinic_id in clinics.items()}
    hit = get_close_matches(place, list(by_name), n=1, cutoff=0.75)
    if hit:
        fields["clinic"] = {"value": by_name[hit[0]], "trusted": True}

    # Ticks and circles are the weakest area of a small model: suggestions only
    category = (_clean(raw.get("exposure_category")) or "").upper()
    if category in ("II", "III"):
        fields["exposure_category"] = {"value": category, "trusted": False}
    rig = (_clean(raw.get("rig_given")) or "").lower()
    if rig in ("yes", "no"):
        fields["rig_given"] = {"value": rig == "yes", "trusted": False}

    return "ok", fields


def field_sources(submitted, ai_fields):
    """Decide who answered each field, so admins only verify the user's answers.

    submitted = what the user confirmed in the form, e.g. {"clinic": 12, "first_dose_date": "2026-08-19", ...}
    ai_fields = the `fields` dict returned by extract_fields for the same upload

    A field is "ai" only if the AI found it, it was trusted, and the user left it unchanged.
    Everything else (typed by the user, or changed from the AI's suggestion) is "user".
    """
    sources = {}
    for name, value in submitted.items():
        ai = ai_fields.get(name) or {}
        same = str(ai.get("value")).lower() == str(value).lower()
        sources[name] = "ai" if ai.get("trusted") and same else "user"
    return sources
