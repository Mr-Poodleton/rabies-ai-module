"""The only place that talks to Ollama.

To move the models to another host (remote GPU, hosted API, ...) change this file
and the OLLAMA_* settings. The rest of the app does not need to change.
"""
import ollama
from django.conf import settings


def client():
    token = getattr(settings, "OLLAMA_TOKEN", "")
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    return ollama.Client(host=settings.OLLAMA_HOST, headers=headers, timeout=180)


def model_name(kind):
    """kind is one of: "chat", "ocr", "bite", "gate" (see OLLAMA_MODELS in settings)."""
    return settings.OLLAMA_MODELS[kind]
