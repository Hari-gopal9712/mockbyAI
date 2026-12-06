import re
from typing import List
from pydantic import BaseModel, Field

FILLER_PATTERNS = [
    "um",
    "uh",
    "like",
    "basically",
    "actually",
    "literally",
    "you know",
    "kind of",
    "sort of",
    "i mean",
]

STRUCTURE_CUES = [
    "first",
    "second",
    "finally",
    "for example",
    "situation",
    "task",
    "action",
    "result",
    "outcome",
    "learned",
    "because",
    "therefore",
    "specifically",
    "in summary",
]


class CommunicationMetricsSchema(BaseModel):
    word_count: int
    sentence_count: int
    filler_word_count: int
    detected_fillers: List[str] = Field(default_factory=list)
    has_structure_cues: bool
    conciseness_label: str
    delivery_tip: str


def analyze_communication_delivery(answer_text: str) -> CommunicationMetricsSchema:
    """Analyze clarity, filler words, and structural cues in a candidate's answer."""
    clean = (answer_text or "").strip()
    words = re.findall(r"[a-zA-Z0-9_+'-]+", clean)
    word_count = len(words)
    sentences = [s.strip() for s in re.split(r"[.!?]+", clean) if s.strip()]
    sentence_count = len(sentences) if sentences else (1 if word_count > 0 else 0)

    low = clean.lower()
    detected_fillers: List[str] = []
    filler_count = 0
    for phrase in FILLER_PATTERNS:
        matches = re.findall(r"\b" + re.escape(phrase) + r"\b", low)
        if matches:
            filler_count += len(matches)
            detected_fillers.append(f"{phrase} ({len(matches)})")

    has_structure_cues = any(
        re.search(r"\b" + re.escape(cue) + r"\b", low) for cue in STRUCTURE_CUES
    )

    if word_count < 20:
        conciseness_label = "Too Brief"
    elif word_count <= 140:
        conciseness_label = "Well-Paced"
    else:
        conciseness_label = "Detailed / Long"

    if word_count < 20:
        delivery_tip = (
            "Expand your response to 45–110 words using a clear Point → Reason → Example structure."
        )
    elif filler_count >= 3:
        delivery_tip = (
            "Pause briefly instead of using filler words ('like', 'basically', 'actually') to sound more confident."
        )
    elif not has_structure_cues:
        delivery_tip = (
            "Use transition markers ('First...', 'For example...', 'As a result...') so interviewers can follow easily."
        )
    elif sentence_count <= 1 and word_count > 45:
        delivery_tip = "Break long thoughts into 2–4 crisp sentences for better spoken clarity."
    else:
        delivery_tip = "Clear pacing and structure. Keep leading with the key outcome first."

    return CommunicationMetricsSchema(
        word_count=word_count,
        sentence_count=sentence_count,
        filler_word_count=filler_count,
        detected_fillers=detected_fillers,
        has_structure_cues=has_structure_cues,
        conciseness_label=conciseness_label,
        delivery_tip=delivery_tip,
    )
