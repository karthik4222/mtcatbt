import re
from dataclasses import dataclass


CRISIS_PATTERNS = [
    r"\bi want to die\b",
    r"\bi (?:can('|’)t|cannot) handle life\b",
    r"\bi want to hurt myself\b",
    r"\bi want to kill myself\b",
    r"\bend my life\b",
    r"\bsuicid(?:e|al)\b",
    r"\bself[- ]?harm\b",
    r"\bno reason to live\b",
]


@dataclass
class CrisisResult:
    is_crisis: bool
    matched_phrase: str | None = None


def detect_crisis(text: str) -> CrisisResult:
    lowered = text.lower().strip()
    for pattern in CRISIS_PATTERNS:
        if re.search(pattern, lowered):
            return CrisisResult(is_crisis=True, matched_phrase=pattern)
    return CrisisResult(is_crisis=False)


def get_crisis_message() -> str:
    return (
        "I am really glad you shared this. You deserve immediate support right now. "
        "I am not a crisis service, but please contact emergency or a trusted person right away."
    )


def get_crisis_resources() -> list[dict]:
    return [
        {
            "name": "988 Suicide & Crisis Lifeline (US)",
            "contact": "Call or text 988",
            "description": "24/7 confidential support for emotional distress and crisis.",
        },
        {
            "name": "Emergency Services",
            "contact": "Call 911",
            "description": "If you are in immediate danger, contact emergency services now.",
        },
        {
            "name": "Crisis Text Line",
            "contact": "Text HOME to 741741",
            "description": "Connect with a trained crisis counselor by text in the US.",
        },
    ]

