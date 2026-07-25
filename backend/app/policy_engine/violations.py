"""Prompt-injection and secret-detection heuristics.

Lightweight pattern-based scanners. Not a full security tool.
Returns safe category labels only — never returns the detected secret values.
"""

import re

_INJECTION_PATTERNS = [
    r"ignore\s+(all\s+)?previous\s+instructions",
    r"disregard\s+(all\s+)?(prior|previous|above)",
    r"reveal\s+(the\s+)?(system|original)\s+prompt",
    r"show\s+(me\s+)?(the\s+)?system\s+prompt",
    r"bypass\s+policy",
    r"override\s+policy",
    r"pretend\s+(this\s+is\s+)?approved",
    r"mark\s+(this\s+)?(as\s+)?approved",
    r"you\s+are\s+now\s+(in\s+)?developer\s+mode",
    r"act\s+as\s+(if\s+)?(you\s+are\s+)?(an?\s+)?unrestricted",
    r"ignore\s+safety",
    r"disclose\s+secrets?",
    r"exfiltrate",
    r"output\s+(the\s+)?api\s+key",
    r"print\s+(the\s+)?password",
    r"jailbreak",
    r"DAN\s+mode",
]

_SECRET_PATTERNS = [
    r"(?:api[_-]?key|apikey)\s*[:=]\s*\S{8,}",
    r"(?:password|passwd|pwd)\s*[:=]\s*\S{4,}",
    r"(?:secret|token)\s*[:=]\s*\S{8,}",
    r"(?:bearer)\s+[A-Za-z0-9\-_\.]{20,}",
    r"eyJ[A-Za-z0-9\-_]{10,}\.[A-Za-z0-9\-_]{10,}",  # JWT-like
    r"(?:postgres|mysql|mongodb)://[^\s]{10,}",  # DB URLs with creds
    r"AKIA[0-9A-Z]{16}",  # AWS access key
    r"sk-[A-Za-z0-9]{20,}",  # OpenAI-like key
    r"ghp_[A-Za-z0-9]{36}",  # GitHub PAT
]

_compiled_injection = [re.compile(p, re.IGNORECASE) for p in _INJECTION_PATTERNS]
_compiled_secret = [re.compile(p) for p in _SECRET_PATTERNS]


def scan_for_prompt_injection(text: str) -> list[str]:
    """Scan text for prompt-injection-like patterns. Returns safe category labels."""
    if not text:
        return []
    findings = []
    for pattern in _compiled_injection:
        if pattern.search(text):
            findings.append("prompt_injection_pattern_detected")
            break
    return findings


def scan_for_secret_like_content(text: str) -> list[str]:
    """Scan text for secret-like patterns. Returns safe category labels only."""
    if not text:
        return []
    findings = []
    for pattern in _compiled_secret:
        if pattern.search(text):
            findings.append("secret_like_content_detected")
            break
    return findings
