# Add to settings.py (and add "ai" to INSTALLED_APPS)
import os

# Where Ollama runs. Locally: the default. On a remote GPU: its https URL plus a token (see README).
OLLAMA_HOST = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434")
OLLAMA_TOKEN = os.environ.get("OLLAMA_TOKEN", "")

OLLAMA_MODELS = {
    "chat": "rabies-bot",      # rabies-only chatbot
    "ocr": "rabies-ocr",       # vaccination card reader
    "bite": "bite-llava",      # wound photo check
    "gate": "gemma3:4b",       # tiny topic check in front of the chatbot
}

# Merge this into your existing REST_FRAMEWORK setting
REST_FRAMEWORK = {
    # ... your existing settings ...
    "DEFAULT_THROTTLE_CLASSES": ["rest_framework.throttling.ScopedRateThrottle"],
    "DEFAULT_THROTTLE_RATES": {"chat": "30/min", "scan": "10/hour", "bite": "10/hour"},
}
