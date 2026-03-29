"""Small heuristic filters for lightweight chapter continuity."""
from __future__ import annotations

import re


ABSTRACT_PRESSURE_PATTERNS = [
    re.compile(pattern, re.IGNORECASE)
    for pattern in [
        r"这只是.{0,8}开始",
        r"新的挑战",
        r"更多的.{0,12}(等待|在等)",
        r"故事还没有结束",
        r"冒险.{0,8}开始",
        r"接下来会更难",
        r"未来还有更多",
        r"new challenges await",
        r"this was only the beginning",
        r"the story (?:is|was) not over",
        r"more .* await",
        r"始まりにすぎ",
        r"次の試練",
        r"物語はまだ終わっていない",
        r"さらなる.*待",
    ]
]


SUMMARY_ENDING_PATTERNS = ABSTRACT_PRESSURE_PATTERNS + [
    re.compile(pattern, re.IGNORECASE)
    for pattern in [
        r"(他们|她们|他|她|杰克和亚瑟).{0,10}明白",
        r"(they|he|she) knew",
        r"彼らは.*理解",
    ]
]


def clean_text(value: object) -> str:
    return str(value or "").strip()


def is_abstract_pressure(text: str) -> bool:
    cleaned = clean_text(text)
    if not cleaned:
        return False
    return any(pattern.search(cleaned) for pattern in ABSTRACT_PRESSURE_PATTERNS)


def choose_carry_forward_pressure(*candidates: object) -> str:
    cleaned_candidates = [clean_text(value) for value in candidates if clean_text(value)]
    for candidate in cleaned_candidates:
        if not is_abstract_pressure(candidate):
            return candidate
    return cleaned_candidates[0] if cleaned_candidates else ""


def is_summary_like_ending(text: str) -> bool:
    cleaned = clean_text(text)
    if not cleaned:
        return False
    return any(pattern.search(cleaned) for pattern in SUMMARY_ENDING_PATTERNS)


def trim_summary_ending(text: str) -> str:
    cleaned = clean_text(text)
    if not cleaned:
        return ""

    paragraphs = [part.rstrip() for part in cleaned.split("\n\n") if part.strip()]
    if len(paragraphs) > 1 and is_summary_like_ending(paragraphs[-1]):
        trimmed = "\n\n".join(paragraphs[:-1]).strip()
        if trimmed:
            return trimmed

    sentence_parts = re.split(r"(?<=[。！？!?])", cleaned)
    sentence_parts = [part for part in sentence_parts if part]
    while len(sentence_parts) > 1 and is_summary_like_ending(sentence_parts[-1]):
        sentence_parts.pop()
    return "".join(sentence_parts).strip() or cleaned
