"""Encode a profile and satellite key in invisible Unicode characters."""

from __future__ import annotations

import json

MARKER_START = "\u2063"
MARKER_END = "\u2063"
BIT_ZERO = "\u200b"
BIT_ONE = "\u200c"


def encode_marker(profile_key: str, satellite_key: str) -> str:
    payload = json.dumps(
        {"p": profile_key, "s": satellite_key}, separators=(",", ":")
    ).encode("utf-8")
    bits = "".join(f"{byte:08b}" for byte in payload)
    invisible_bits = "".join(BIT_ONE if bit == "1" else BIT_ZERO for bit in bits)
    return f"{MARKER_START}{invisible_bits}{MARKER_END}"


def extract_marker(message: str) -> tuple[str | None, str | None, str]:
    """Return profile key, satellite key and text with marker removed."""
    start = message.find(MARKER_START)
    if start < 0:
        return None, None, message
    end = message.find(MARKER_END, start + len(MARKER_START))
    if end < 0:
        return None, None, message
    encoded = message[start + len(MARKER_START) : end]
    if not encoded or any(char not in (BIT_ZERO, BIT_ONE) for char in encoded):
        return None, None, message
    if len(encoded) % 8:
        return None, None, message
    bits = "".join("1" if char == BIT_ONE else "0" for char in encoded)
    try:
        payload = bytes(int(bits[i : i + 8], 2) for i in range(0, len(bits), 8))
        data = json.loads(payload.decode("utf-8"))
        profile_key = data.get("p")
        satellite_key = data.get("s")
        if not isinstance(profile_key, str) or not isinstance(satellite_key, str):
            return None, None, message
    except (ValueError, UnicodeDecodeError, json.JSONDecodeError):
        return None, None, message
    clean = message[:start] + message[end + len(MARKER_END) :]
    return profile_key, satellite_key, clean
