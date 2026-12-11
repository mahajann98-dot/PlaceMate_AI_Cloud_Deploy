"""Google Gemini AI helper module for PlaceMate AI.

Uses the official `google-genai` SDK and loads `GEMINI_API_KEY` securely
from `.env` via `python-dotenv`. Does not make automatic API calls on startup.
Includes configurable exponential-backoff retries (with SDK retries disabled
to avoid duplicate retry layers) and verified model fallback.
"""

from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Any, Callable, Optional, Type

from dotenv import load_dotenv
from google import genai
from google.genai import errors, types
from pydantic import BaseModel

ENV_PATH = Path(__file__).resolve().parent.parent / ".env"
PARENT_ENV_PATH = Path(__file__).resolve().parent.parent.parent / ".env"

# Configurable primary and fallback models (all verified available for generateContent)
DEFAULT_MODEL = "gemini-3.5-flash-lite"
DEFAULT_FALLBACK_MODELS = ["gemini-3.5-flash", "gemini-3.1-flash-lite"]

RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}
MAX_RETRY_ATTEMPTS = 3
BASE_BACKOFF_SECONDS = 1.5


class GeminiConfigError(Exception):
    """Raised when the Gemini API key is missing or invalid."""


def _get_secret_or_env(name: str, default: str = "") -> str:
    """Read a setting from Streamlit Secrets first (cloud), then `.env` / OS env (local)."""
    try:
        import streamlit as st

        if name in st.secrets:
            val = str(st.secrets[name]).strip()
            if val:
                return val
    except Exception:
        pass

    if ENV_PATH.exists():
        load_dotenv(dotenv_path=ENV_PATH, override=True)
    elif PARENT_ENV_PATH.exists():
        load_dotenv(dotenv_path=PARENT_ENV_PATH, override=False)
    return os.getenv(name, default).strip()


def _load_api_key() -> str:
    """Return GEMINI_API_KEY from Streamlit Secrets or `.env`, or an empty string."""
    key = _get_secret_or_env("GEMINI_API_KEY", "")
    if key in {"your_gemini_api_key_here", "your_actual_key_here"}:
        return ""
    return key


def get_configured_models(
    primary_model: Optional[str] = None,
    fallback_models: Optional[list[str]] = None,
) -> list[str]:
    """Return an ordered, deduplicated list of models to try (primary first, then fallbacks)."""
    primary = (primary_model or _get_secret_or_env("GEMINI_MODEL", "") or DEFAULT_MODEL).strip()

    if fallback_models is not None:
        fallbacks = fallback_models
    else:
        env_fallbacks = _get_secret_or_env("GEMINI_FALLBACK_MODELS", "")
        fallbacks = (
            [m.strip() for m in env_fallbacks.split(",") if m.strip()]
            if env_fallbacks
            else list(DEFAULT_FALLBACK_MODELS)
        )

    ordered: list[str] = []
    for name in [primary, *fallbacks]:
        if name and name not in ordered:
            ordered.append(name)
    return ordered


def get_api_key_status() -> dict[str, object]:
    """Check whether GEMINI_API_KEY is set without exposing the secret or calling the API."""
    key = _load_api_key()
    if not key:
        return {
            "configured": False,
            "message": "GEMINI_API_KEY is not set yet. Add it in Streamlit Cloud Secrets (or local .env) to enable AI features.",
        }
    return {
        "configured": True,
        "message": "GEMINI_API_KEY is configured securely and ready for AI modules.",
    }


def get_gemini_client() -> genai.Client:
    """Create and return an authenticated Google GenAI client.

    Disables the SDK's built-in 5x retry loop (`attempts=1`) so our
    application-level retry/fallback logic runs cleanly without duplicate layers.
    """
    api_key = _load_api_key()
    if not api_key:
        raise GeminiConfigError(
            "Missing GEMINI_API_KEY. Please add your free Google Gemini API key to the .env file."
        )
    http_options = types.HttpOptions(
        timeout=60_000,
        retry_options=types.HttpRetryOptions(attempts=1),
    )
    return genai.Client(api_key=api_key, http_options=http_options)


def _friendly_error_message(status: Optional[int]) -> str:
    """Map an HTTP status code to a friendly message without technical stack traces."""
    if status == 503:
        return "Google Gemini is currently experiencing high demand (503). Please try again in a moment."
    if status == 429:
        return "Gemini free-tier rate limit reached (429). Please wait a moment and try again."
    if status in (500, 502, 504):
        return f"Google Gemini had a temporary server error ({status}). Please try again shortly."
    return "Unable to complete the AI request right now. Please try again shortly."


def _generate_with_retry_and_fallback(
    prompt: str,
    config: types.GenerateContentConfig,
    primary_model: Optional[str] = None,
    fallback_models: Optional[list[str]] = None,
    max_retries: int = MAX_RETRY_ATTEMPTS,
    base_delay: float = BASE_BACKOFF_SECONDS,
    status_callback: Optional[Callable[[str], None]] = None,
) -> Any:
    """Call Gemini with exponential backoff (up to `max_retries`) and model fallback."""
    client = get_gemini_client()
    models_to_try = get_configured_models(primary_model, fallback_models)
    last_error_msg = "Unable to complete the AI request right now. Please try again shortly."

    for model_idx, model_name in enumerate(models_to_try):
        if model_idx > 0 and status_callback:
            status_callback(
                f"Primary model is busy. Switching to fallback model `{model_name}`..."
            )

        for attempt in range(max_retries + 1):
            try:
                return client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config=config,
                )
            except errors.APIError as exc:
                status = getattr(exc, "code", None)
                if status in (400, 401, 403):
                    raise GeminiConfigError(
                        "Your GEMINI_API_KEY appears invalid or unauthorized. Please verify it in .env."
                    ) from exc

                last_error_msg = _friendly_error_message(status)
                is_retryable = status in RETRYABLE_STATUS_CODES

                # If model is not found (404), skip straight to next fallback model
                if status == 404:
                    last_error_msg = f"Model `{model_name}` is unavailable."
                    break

                if is_retryable and attempt < max_retries:
                    delay = base_delay * (2 ** attempt)
                    if status_callback:
                        status_callback(
                            f"Gemini returned {status} on `{model_name}`. "
                            f"Retrying in {delay:.1f}s (retry {attempt + 1} of {max_retries})..."
                        )
                    time.sleep(delay)
                    continue
                break
            except Exception:
                # Temporary network/connection error
                last_error_msg = (
                    "Temporary network error while contacting Google Gemini. "
                    "Please check your internet connection."
                )
                if attempt < max_retries:
                    delay = base_delay * (2 ** attempt)
                    if status_callback:
                        status_callback(
                            f"Temporary network issue. Retrying in {delay:.1f}s "
                            f"(retry {attempt + 1} of {max_retries})..."
                        )
                    time.sleep(delay)
                    continue
                break

    raise RuntimeError(last_error_msg)


def generate_ai_response(
    prompt: str,
    system_instruction: Optional[str] = None,
    model: Optional[str] = None,
    temperature: float = 0.4,
    status_callback: Optional[Callable[[str], None]] = None,
) -> str:
    """Generate text using Google Gemini with automatic retries and model fallback."""
    config = types.GenerateContentConfig(
        system_instruction=system_instruction,
        temperature=temperature,
    )
    response = _generate_with_retry_and_fallback(
        prompt=prompt,
        config=config,
        primary_model=model,
        status_callback=status_callback,
    )
    return (response.text or "").strip()


def generate_structured_json(
    prompt: str,
    response_schema: Type[BaseModel],
    system_instruction: Optional[str] = None,
    model: Optional[str] = None,
    temperature: float = 0.2,
    status_callback: Optional[Callable[[str], None]] = None,
) -> dict[str, Any]:
    """Generate a structured JSON response validated against a Pydantic model."""
    config = types.GenerateContentConfig(
        system_instruction=system_instruction,
        temperature=temperature,
        response_mime_type="application/json",
        response_schema=response_schema,
    )
    response = _generate_with_retry_and_fallback(
        prompt=prompt,
        config=config,
        primary_model=model,
        status_callback=status_callback,
    )

    raw_text = (response.text or "").strip()
    if not raw_text:
        raise RuntimeError("Gemini returned an empty response. Please try again.")

    try:
        parsed = response_schema.model_validate_json(raw_text)
        return parsed.model_dump()
    except Exception:
        try:
            return json.loads(raw_text)
        except json.JSONDecodeError as exc:
            raise RuntimeError("Could not parse structured AI response. Please try again.") from exc
