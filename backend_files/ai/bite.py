"""Wound photo check with the bite-llava model."""
import json

from .client import client, model_name

CLINIC_NOTE = "If an animal broke your skin (bite or scratch), please go to an animal bite center."

MESSAGES = {
    "HIGHLY_LIKELY_ANIMAL_BITE": (
        "This looks like it could be an animal bite. Wash the wound with soap and running water "
        "for 15 minutes and go to an animal bite center today."
    ),
    "LESS_LIKELY_ANIMAL_BITE": "We are not sure this is an animal bite. " + CLINIC_NOTE,
    "NOT_ANIMAL_BITE": "This does not look like an animal bite, but a photo cannot confirm it. " + CLINIC_NOTE,
}
UNREADABLE_MSG = "We could not read that photo. Please upload a clear photo of the wound."


def analyze_bite(path):
    """Returns {"status": "ok"|"invalid"|"unreadable", "label": ..., "message": ...}."""
    r = client().chat(
        model=model_name("bite"),
        messages=[{"role": "user", "content": "Analyze this wound image.", "images": [path]}],
        format="json",
        options={"temperature": 0},
    )
    try:
        data = json.loads(r["message"]["content"])
    except (json.JSONDecodeError, KeyError, TypeError):
        return {"status": "unreadable", "message": UNREADABLE_MSG}
    if not isinstance(data, dict):
        return {"status": "unreadable", "message": UNREADABLE_MSG}
    if data.get("is_valid_image") is False:
        return {"status": "invalid", "message": UNREADABLE_MSG}

    label = data.get("final_classification")
    if data.get("is_road_rash") is True:        # the model's own hard rule
        label = "NOT_ANIMAL_BITE"
    if label not in MESSAGES:
        label = "LESS_LIKELY_ANIMAL_BITE"
    return {"status": "ok", "label": label, "message": MESSAGES[label]}
