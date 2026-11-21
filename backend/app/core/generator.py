"""
High-entropy cryptographic product code and serial number generation.

Specification:
- Alphabet: Crockford Base32 omitting ambiguous symbols ('0', 'O', '1', 'I'):
  "23456789ABCDEFGHJKLMNPQRSTUVWXYZ" (32 symbols -> 5 bits per character).
- Length: 16 characters partitioned into 4 groups of 4 separated by hyphens.
- Format: XXXX-XXXX-XXXX-XXXX (e.g. K9B2-7R4W-N8M3-ZP5Q)
- Entropy Calculation:
  - 16 characters * 5 bits = 80 bits of true cryptographic entropy.
  - Search space: 32^16 = 1,208,925,819,614,629,174,706,176 combinations (~1.2e24).
  - Guessing probability: < 1e-20 for an active batch of 10,000 units.
- Serial number: Human-readable unique serial formatted as SN-{batch_number}-{sequence:06d}.
"""

import re
import secrets
from typing import Optional

CROCKFORD_BASE32 = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"
CODE_RAW_LENGTH = 16
CHUNK_SIZE = 4


def generate_product_code() -> str:
    """
    Generate a cryptographically secure random product code.

    Returns:
        Formatted string of 16 characters in 4 groups separated by hyphens.
        Example: 'K9B2-7R4W-N8M3-ZP5Q'
    """
    raw_chars = [secrets.choice(CROCKFORD_BASE32) for _ in range(CODE_RAW_LENGTH)]
    chunks = [
        "".join(raw_chars[i : i + CHUNK_SIZE])
        for i in range(0, CODE_RAW_LENGTH, CHUNK_SIZE)
    ]
    return "-".join(chunks)


def normalize_code(code: str) -> str:
    """
    Normalize user or scanner input by stripping whitespace and hyphens,
    and converting to uppercase.

    Example:
        ' k9b2-7r4w-n8m3-zp5q ' -> 'K9B27R4WN8M3ZP5Q'
    """
    if not code:
        return ""
    # Strip whitespace, hyphens, and convert to uppercase
    cleaned = re.sub(r"[\s\-]+", "", code).upper()
    return cleaned


def is_valid_code_format(code: str) -> bool:
    """Check whether a raw or formatted string contains 16 valid Crockford Base32 symbols."""
    normalized = normalize_code(code)
    if len(normalized) != CODE_RAW_LENGTH:
        return False
    return all(c in CROCKFORD_BASE32 for c in normalized)


def generate_serial_number(batch_number: str, sequence_num: int) -> str:
    """
    Generate a deterministic, unique human-readable serial number for factory packaging.

    Example:
        'SN-BATCH-2026-001-000001'
    """
    clean_batch = batch_number.strip().upper()
    return f"SN-{clean_batch}-{sequence_num:06d}"
