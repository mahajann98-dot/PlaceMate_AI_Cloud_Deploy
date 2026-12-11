"""Secure student authentication helper for PlaceMate AI (Cloud Deploy Edition).

Uses per-user salted PBKDF2-HMAC-SHA256 password hashing (never plain-text),
email format validation, and user-isolated session state management.
"""

from __future__ import annotations

import hashlib
import hmac
import re
import secrets
from typing import Any, Tuple

import streamlit as st

from utils.db_helper import create_user_record, get_user_by_email

EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")
PBKDF2_ITERATIONS = 200_000


def is_valid_email(email: str) -> bool:
    """Validate email address format."""
    return bool(EMAIL_REGEX.fullmatch(email.strip()))


def hash_password(password: str, salt_hex: str | None = None) -> Tuple[str, str]:
    """Hash a password with PBKDF2-HMAC-SHA256 and a random 16-byte salt."""
    salt = salt_hex or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        bytes.fromhex(salt),
        PBKDF2_ITERATIONS,
    ).hex()
    return digest, salt


def verify_password(password: str, salt_hex: str, expected_hash: str) -> bool:
    """Constant-time verification of a password against stored hash & salt."""
    computed, _ = hash_password(password, salt_hex)
    return hmac.compare_digest(computed, expected_hash)


def register_user(email: str, password: str, confirm_password: str) -> Tuple[bool, dict[str, Any] | str]:
    """Validate registration inputs, create account, and return (True, user_dict) or (False, error)."""
    clean_email = email.strip().lower()
    if not is_valid_email(clean_email):
        return False, "Please enter a valid email address."
    if len(password) < 8:
        return False, "Password must be at least 8 characters long."
    if password != confirm_password:
        return False, "Passwords do not match."

    existing = get_user_by_email(clean_email)
    if existing:
        return False, "An account with this email already exists. Please sign in."

    pw_hash, pw_salt = hash_password(password)
    user_id = create_user_record(clean_email, pw_hash, pw_salt)
    return True, {
        "id": user_id,
        "email": clean_email,
        "theme_mode": "Light",
        "profile_completed": False,
    }


def authenticate_user(email: str, password: str) -> Tuple[bool, dict[str, Any] | str]:
    """Verify student credentials and return (True, user_dict) or (False, error)."""
    clean_email = email.strip().lower()
    if not is_valid_email(clean_email) or not password:
        return False, "Please enter a valid email and password."

    user = get_user_by_email(clean_email)
    if not user or not verify_password(password, user["password_salt"], user["password_hash"]):
        return False, "Invalid email or password."

    return True, {
        "id": int(user["id"]),
        "email": user["email"],
        "theme_mode": user.get("theme_mode", "Light"),
        "profile_completed": bool(user.get("profile_completed", 0)),
    }


def logout_user() -> None:
    """Clear authenticated user and per-user cached session state cleanly."""
    keys_to_clear = [
        "auth_user",
        "theme_mode",
        "latest_resume_analysis",
        "latest_job_match",
        "mock_interview_state",
        "latest_answer_evaluation",
        "gd_topic_pack",
        "gd_session_state",
        "readiness_ai_cache",
        "coach_strategy_cache",
        "mobile_menu_open",
    ]
    for k in keys_to_clear:
        st.session_state.pop(k, None)
