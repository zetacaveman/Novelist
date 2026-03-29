"""Chapter outline planning for the Novelist v0.2 workflow."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from src.core.base import LLMTask
from src.core.continuity_rules import choose_carry_forward_pressure
from src.utils.file_utils import save_json_file


class ChapterPlanner(LLMTask):
    """Create stable chapter outline JSON."""

    chapter_outline_path = Path("intermediate/03_章节大纲.json")
    legacy_chapter_outline_path = Path("intermediate/chapter_outlines.json")
    preferred_chapter_count = 5
    max_chapter_count = 5
    opening_modes = {
        "direct_continuation",
        "aftermath",
        "pov_switch",
        "scene_cut",
        "time_skip",
        "delayed_payoff",
    }
    required_keys = {
        "chapter_id",
        "title",
        "goal",
        "beats",
        "characters",
        "organizations",
        "notes",
        "chapter_role",
        "pov",
        "opening_mode",
        "time_relation_to_previous",
        "location_relation_to_previous",
        "hook_from_previous",
        "opening_anchor",
        "must_not_repeat",
        "ending_hook",
        "carry_forward_pressure",
        "opening_state",
        "closing_state",
        "transition_in",
        "transition_out",
    }

    def __init__(self, llm, prompts):
        super().__init__(llm)
        self.prompts = prompts

    def plan(self, story_outline: str, *, force: bool = False) -> list[dict[str, Any]]:
        planned = self.invoke_json(self.prompts.plot_chapters, story_outline=story_outline)
        chapters = self.normalize(planned)
        self._save_chapters(chapters)
        return chapters

    def normalize(self, payload: Any) -> list[dict[str, Any]]:
        if isinstance(payload, dict):
            payload = (
                payload.get("chapters")
                or payload.get("chapter_outlines")
                or payload.get("items")
                or []
            )

        if not isinstance(payload, list):
            raise ValueError("chapter_outlines.json 必须是 JSON 数组或包含 chapters 数组的对象")

        normalized: list[dict[str, Any]] = []
        for index, item in enumerate(payload, start=1):
            if not isinstance(item, dict):
                continue

            extras = {
                key: value
                for key, value in item.items()
                if key not in self.required_keys
            }

            chapter = {
                "chapter_id": self._normalize_chapter_id(item.get("chapter_id"), index),
                "title": self._coerce_string(item.get("title"), f"Chapter {index}"),
                "goal": self._coerce_string(item.get("goal"), ""),
                "beats": self._coerce_list(item.get("beats")),
                "characters": self._coerce_list(item.get("characters")),
                "organizations": self._coerce_list(item.get("organizations")),
                "notes": self._coerce_list(item.get("notes")),
                "chapter_role": self._coerce_string(item.get("chapter_role"), ""),
                "pov": self._coerce_string(item.get("pov"), ""),
                "opening_mode": self._normalize_opening_mode(item.get("opening_mode")),
                "time_relation_to_previous": self._coerce_string(
                    item.get("time_relation_to_previous"),
                    "",
                ),
                "location_relation_to_previous": self._coerce_string(
                    item.get("location_relation_to_previous"),
                    "",
                ),
                "hook_from_previous": self._coerce_string(item.get("hook_from_previous"), ""),
                "opening_anchor": self._coerce_string(item.get("opening_anchor"), ""),
                "must_not_repeat": self._coerce_list(item.get("must_not_repeat")),
                "carry_forward_pressure": choose_carry_forward_pressure(
                    item.get("carry_forward_pressure") or item.get("ending_hook"),
                    item.get("transition_out"),
                    item.get("closing_state"),
                ),
                "opening_state": self._coerce_string(item.get("opening_state"), ""),
                "closing_state": self._coerce_string(item.get("closing_state"), ""),
                "transition_in": self._coerce_string(item.get("transition_in"), ""),
                "transition_out": self._coerce_string(item.get("transition_out"), ""),
            }
            chapter.update(extras)
            normalized.append(chapter)

        if not normalized:
            raise ValueError("未能生成有效的章节大纲")

        return self._limit_chapters(normalized)

    def _save_chapters(self, chapters: list[dict[str, Any]]) -> None:
        save_json_file(chapters, self.chapter_outline_path)
        save_json_file(chapters, self.legacy_chapter_outline_path)

    def _limit_chapters(self, chapters: list[dict[str, Any]]) -> list[dict[str, Any]]:
        if len(chapters) <= self.max_chapter_count:
            return self._renumber_chapters(chapters)

        return self._renumber_chapters(self._compress_to_limit(chapters))

    def _compress_to_limit(self, chapters: list[dict[str, Any]]) -> list[dict[str, Any]]:
        if self.max_chapter_count <= 2:
            return chapters[: self.max_chapter_count]

        first = dict(chapters[0])
        last = dict(chapters[-1])
        middle = chapters[1:-1]
        slot_count = self.max_chapter_count - 2

        compressed = [first]
        for group in self._partition_middle(middle, slot_count):
            compressed.append(self._merge_chapter_group(group))
        compressed.append(last)
        return compressed

    @staticmethod
    def _partition_middle(
        chapters: list[dict[str, Any]],
        slot_count: int,
    ) -> list[list[dict[str, Any]]]:
        groups: list[list[dict[str, Any]]] = []
        total = len(chapters)
        for index in range(slot_count):
            start = total * index // slot_count
            end = total * (index + 1) // slot_count
            if start < end:
                groups.append(chapters[start:end])
        return groups

    def _merge_chapter_group(self, group: list[dict[str, Any]]) -> dict[str, Any]:
        if len(group) == 1:
            return dict(group[0])

        first = group[0]
        last = group[-1]
        titles = [self._coerce_string(item.get("title"), "") for item in group]
        goals = [self._coerce_string(item.get("goal"), "") for item in group]
        notes = self._unique_strings(
            note
            for item in group
            for note in self._coerce_list(item.get("notes"))
        )
        notes.append(
            f"Compressed debug plan from {len(group)} original chapters to stay within the chapter cap."
        )

        return {
            "chapter_id": "",
            "title": self._join_texts(titles, separator=" / "),
            "goal": self._join_texts(goals, separator=" -> "),
            "beats": self._unique_strings(
                beat
                for item in group
                for beat in self._coerce_list(item.get("beats"))
            ),
            "characters": self._unique_strings(
                name
                for item in group
                for name in self._coerce_list(item.get("characters"))
            ),
            "organizations": self._unique_strings(
                name
                for item in group
                for name in self._coerce_list(item.get("organizations"))
            ),
            "notes": notes,
            "chapter_role": "serial_progression",
            "pov": self._join_texts(
                [self._coerce_string(item.get("pov"), "") for item in group],
                separator=" / ",
            ),
            "opening_mode": self._normalize_opening_mode(first.get("opening_mode")) or "aftermath",
            "time_relation_to_previous": self._coerce_string(
                first.get("time_relation_to_previous"),
                "",
            ),
            "location_relation_to_previous": self._coerce_string(
                first.get("location_relation_to_previous"),
                "",
            ),
            "hook_from_previous": self._coerce_string(first.get("hook_from_previous"), ""),
            "opening_anchor": self._coerce_string(
                first.get("opening_anchor"),
                self._coerce_string(first.get("goal"), ""),
            ),
            "must_not_repeat": self._coerce_list(last.get("must_not_repeat")),
            "carry_forward_pressure": choose_carry_forward_pressure(
                last.get("carry_forward_pressure") or last.get("ending_hook"),
                last.get("transition_out"),
                last.get("closing_state"),
                self._coerce_list(last.get("beats"))[-1] if self._coerce_list(last.get("beats")) else "",
            ),
            "opening_state": self._coerce_string(first.get("opening_state"), ""),
            "closing_state": self._coerce_string(last.get("closing_state"), ""),
            "transition_in": self._coerce_string(first.get("transition_in"), ""),
            "transition_out": self._coerce_string(last.get("transition_out"), ""),
        }

    def _renumber_chapters(self, chapters: list[dict[str, Any]]) -> list[dict[str, Any]]:
        renumbered: list[dict[str, Any]] = []
        total = len(chapters)
        for index, chapter in enumerate(chapters, start=1):
            item = dict(chapter)
            item["chapter_id"] = f"chapter_{index:02d}"
            item["title"] = self._coerce_string(item.get("title"), f"Chapter {index}")
            if not item.get("chapter_role"):
                if index == 1:
                    item["chapter_role"] = "introduction"
                elif index == total:
                    item["chapter_role"] = "epilogue"
                else:
                    item["chapter_role"] = "serial_progression"
            if not item.get("opening_mode") and index > 1:
                item["opening_mode"] = "aftermath"
            if not item.get("opening_anchor") and item.get("beats"):
                item["opening_anchor"] = item["beats"][0]
            if not item.get("must_not_repeat") and index < total and item.get("beats"):
                item["must_not_repeat"] = [item["beats"][-1]]
            if item["chapter_role"] != "epilogue":
                item["carry_forward_pressure"] = choose_carry_forward_pressure(
                    item.get("carry_forward_pressure"),
                    item.get("transition_out"),
                    item.get("closing_state"),
                    item["beats"][-1] if item.get("beats") else "",
                    item.get("opening_anchor"),
                )
            else:
                item["carry_forward_pressure"] = self._coerce_string(
                    item.get("carry_forward_pressure"),
                    "",
                )
            # The cap is easier to debug if the planner makes the intro/epilogue
            # expectation explicit instead of leaving it implicit in the prompt.
            if index == 1 and not item["notes"]:
                item["notes"] = ["Use this chapter as the introduction."]
            if index == total and total > 1 and not any(
                "epilogue" in note.lower() for note in item["notes"]
            ):
                item["notes"] = [*item["notes"], "Use this chapter as the epilogue."]
            renumbered.append(item)
        return renumbered

    @staticmethod
    def _normalize_chapter_id(value: Any, index: int) -> str:
        if isinstance(value, str):
            cleaned = value.strip().lower()
            if re.fullmatch(r"chapter_\d{2}", cleaned):
                return cleaned
            if re.fullmatch(r"\d+", cleaned):
                return f"chapter_{int(cleaned):02d}"
        return f"chapter_{index:02d}"

    @staticmethod
    def _coerce_string(value: Any, default: str) -> str:
        if value is None:
            return default
        text = str(value).strip()
        return text or default

    @staticmethod
    def _coerce_list(value: Any) -> list[str]:
        if value is None:
            return []
        if isinstance(value, list):
            return [str(item).strip() for item in value if str(item).strip()]
        if isinstance(value, str):
            text = value.strip()
            if not text:
                return []
            pieces = [part.strip(" -") for part in re.split(r"\n+|;\s*", text) if part.strip()]
            return pieces or [text]
        return [str(value).strip()]

    @staticmethod
    def _unique_strings(values: Any) -> list[str]:
        seen: set[str] = set()
        ordered: list[str] = []
        for value in values:
            text = str(value).strip()
            if not text or text in seen:
                continue
            seen.add(text)
            ordered.append(text)
        return ordered

    @classmethod
    def _join_texts(cls, values: list[str], *, separator: str) -> str:
        parts = cls._unique_strings(values)
        return separator.join(parts)

    def _normalize_opening_mode(self, value: Any) -> str:
        text = self._coerce_string(value, "").lower()
        return text if text in self.opening_modes else ""
