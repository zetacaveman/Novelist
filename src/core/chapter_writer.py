"""Chapter drafting for the Novelist v0.2 workflow."""
from __future__ import annotations

import json
import re
from typing import Any

from src.core.base import LLMTask
from src.core.continuity_rules import trim_summary_ending


class ChapterWriter(LLMTask):
    """Draft a chapter from outline and lightweight continuity context."""

    def __init__(self, llm, prompts):
        super().__init__(llm)
        self.prompts = prompts

    def write(
        self,
        *,
        world_setting_summary: str,
        story_outline_summary: str,
        chapter_outline: dict[str, Any],
        open_loops: dict[str, Any],
        previous_chapter_text: str,
        previous_chapter_ending: str,
        previous_chapter_transition: dict[str, Any],
    ) -> str:
        text = self.invoke_text(
            self.prompts.write_chapter,
            world_setting_summary=world_setting_summary,
            story_outline_summary=story_outline_summary,
            chapter_outline=json.dumps(chapter_outline, ensure_ascii=False, indent=2),
            open_loops=json.dumps(open_loops, ensure_ascii=False, indent=2),
            previous_chapter_text=previous_chapter_text or "None.",
            previous_chapter_ending=previous_chapter_ending or "No previous chapter ending.",
            previous_chapter_transition=json.dumps(
                previous_chapter_transition or {},
                ensure_ascii=False,
                indent=2,
            ),
        )
        return self.postprocess(text, chapter_outline)

    def postprocess(self, text: str, chapter_outline: dict[str, Any]) -> str:
        cleaned = self._strip_heading(text)
        if str(chapter_outline.get("chapter_role") or "").strip().lower() != "epilogue":
            cleaned = trim_summary_ending(cleaned)
        return cleaned

    @staticmethod
    def _strip_heading(text: str) -> str:
        lines = text.strip().splitlines()
        if not lines:
            return ""
        first_line = lines[0].strip()
        if re.match(
            r"^(?:#+\s*)?(?:第[0-9一二三四五六七八九十百]+章|章节[0-9一二三四五六七八九十百]+|Chapter\s+\d+)",
            first_line,
            re.IGNORECASE,
        ):
            lines = lines[1:]
            while lines and not lines[0].strip():
                lines = lines[1:]
        return "\n".join(lines).strip()
