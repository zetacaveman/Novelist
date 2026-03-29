"""Chapter-boundary stitching helpers."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from src.core.base import LLMTask


class ChapterTransitionManager(LLMTask):
    """Repair adjacent-chapter boundaries when explicit stitching is requested."""

    transition_path = Path("intermediate/chapter_transitions.json")
    legacy_handoff_path = Path("intermediate/chapter_handoffs.json")

    def __init__(self, llm, prompts):
        super().__init__(llm)
        self.prompts = prompts

    def stitch_boundary(
        self,
        *,
        previous_chapter_ending: str,
        previous_chapter_transition: dict[str, Any],
        current_chapter_outline: dict[str, Any],
        current_chapter_text: str,
    ) -> str:
        if not previous_chapter_ending.strip() or not current_chapter_text.strip():
            return current_chapter_text

        # Stitching is intentionally narrow: only smooth the boundary into the
        # current chapter, not the whole chapter body or earlier chapters.
        revised_text = self.invoke_text(
            self.prompts.stitch_chapter_boundary,
            previous_chapter_ending=previous_chapter_ending,
            previous_chapter_transition=json.dumps(
                previous_chapter_transition or {},
                ensure_ascii=False,
                indent=2,
            ),
            current_chapter_outline=json.dumps(
                current_chapter_outline,
                ensure_ascii=False,
                indent=2,
            ),
            current_chapter_text=current_chapter_text,
        ).strip()
        return revised_text or current_chapter_text
