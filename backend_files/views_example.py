"""EXAMPLE views for the AI features (Django REST Framework).

Adapt the names (Clinic, PEPRecord, ...) to your own models. The chat and bite
views need no database at all. The scan view only returns pre-filled fields; saving
the record is done by your own "confirm" endpoint (see the comments at the bottom).
"""
import logging
import os
import tempfile

from rest_framework.parsers import MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from ai.bite import analyze_bite
from ai.chat import chatbot_reply
from ai.ocr import INVALID_MSG, extract_fields, read_card

# from yourapp.models import Clinic, PEPRecord, PEPDose      # <- your own models

log = logging.getLogger(__name__)

MAX_IMAGE_BYTES = 8 * 1024 * 1024
ALLOWED_TYPES = {"image/jpeg": ".jpg", "image/png": ".png"}
AI_BUSY = "The AI service is busy. Please try again in a moment."


def _get_image(request):
    f = request.FILES.get("image")
    if not f or f.size > MAX_IMAGE_BYTES or f.content_type not in ALLOWED_TYPES:
        return None
    return f


def _to_temp_file(f):
    """The AI needs a file path. A temp file is used so nothing is stored by accident."""
    with tempfile.NamedTemporaryFile(suffix=ALLOWED_TYPES[f.content_type], delete=False) as tmp:
        for chunk in f.chunks():
            tmp.write(chunk)
    return tmp.name


class ChatView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_scope = "chat"

    def post(self, request):
        try:
            reply = chatbot_reply(request.data.get("history", []), request.data.get("message", ""))
        except Exception:
            log.exception("chatbot failed")
            return Response({"reply": AI_BUSY}, status=503)
        return Response({"reply": reply})


class ScanCardView(APIView):
    parser_classes = [MultiPartParser]
    permission_classes = [IsAuthenticated]
    throttle_scope = "scan"

    def post(self, request):
        f = _get_image(request)
        if f is None:
            return Response({"message": "Upload a JPG or PNG under 8 MB."}, status=400)

        clinics = {}   # {"Project 6 Health Center": 12, ...}   e.g. dict(Clinic.objects.values_list("name", "id"))
        path = _to_temp_file(f)
        try:
            status, fields = extract_fields(read_card(path), clinics)
        except Exception:
            # AI is down or crashed: do not block the user, they fill the form manually
            log.exception("card scan failed")
            return Response({"status": "unavailable", "fields": {}, "message": AI_BUSY})
        finally:
            os.unlink(path)

        if status == "invalid":
            # Selfie, random photo, etc. Nothing was saved.
            return Response({"status": "invalid", "message": INVALID_MSG}, status=422)

        # Admins must be able to see the card, so keep the image with the user's record, e.g.:
        #   f.seek(0)
        #   record = PEPRecord.objects.create(user=request.user, card_image=f, ai_fields=fields)
        #   (ai_fields is a JSONField that stores `fields`; it is needed later by field_sources)
        # and return record.id so the confirm endpoint knows which record to update.
        return Response({"status": status, "fields": fields})
        # status "ok": pre-fill the form with fields[...]["value"]; empty ones are answered by the user.
        # status "unreadable": show an empty form.


class BiteCheckView(APIView):
    parser_classes = [MultiPartParser]
    permission_classes = [IsAuthenticated]
    throttle_scope = "bite"

    def post(self, request):
        f = _get_image(request)
        if f is None:
            return Response({"message": "Upload a JPG or PNG under 8 MB."}, status=400)
        path = _to_temp_file(f)
        try:
            return Response(analyze_bite(path))
        except Exception:
            log.exception("bite check failed")
            return Response({"status": "unavailable", "message": AI_BUSY}, status=503)
        finally:
            os.unlink(path)     # wound photos are deleted right after the check


# Example for your existing "confirm" endpoint (the user pressed "Start PEP tracker"):
#
#   from ai.ocr import field_sources
#   from ai.schedule import due_dates
#
#   submitted = {"clinic": ..., "first_dose_date": ..., "vaccine_brand": ...,
#                "exposure_category": ..., "rig_given": ...}          # what the user confirmed
#   record.field_sources = field_sources(submitted, record.ai_fields)  # {"clinic": "ai", "rig_given": "user", ...}
#   record.save()
#   for d in due_dates(first_dose_date, schedule):                      # schedule: "ID" | "IM" | "BOOSTER"
#       PEPDose.objects.create(record=record, day=d["day"], due_date=d["due_date"])
#
# In the admin, show only the fields whose source is "user" as "needs verification".
