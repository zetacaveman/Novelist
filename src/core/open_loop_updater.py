"""Lightweight continuity updates for Novelist v0.2."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from src.core.base import LLMTask
from src.core.continuity_rules import choose_carry_forward_pressure
from src.utils.file_utils import load_json_file, save_json_file


class ContinuityUpdater(LLMTask):
    """Maintain the lightweight drafting continuity artifacts after each chapter."""

    open_loops_path = Path("intermediate/open_loops.json")
    transition_path = Path("intermediate/chapter_transitions.json")
    legacy_handoff_path = Path("intermediate/chapter_handoffs.json")
    transition_version = 4

    def __init__(self, llm, prompts):
        super().__init__(llm)
        self.prompts = prompts

    def initialize(self) -> None:
        # Continuity artifacts are disposable generated state, so each fresh run
        # resets both files before chapter drafting begins.
        save_json_file(self._normalize_open_loops({}), self.open_loops_path)
        save_json_file({}, self.transition_path)

    def load_open_loops(self) -> dict[str, list[str]]:
        return self._normalize_open_loops(load_json_file(self.open_loops_path, default={}))

    def load_transitions(self) -> dict[str, dict[str, Any]]:
        source_path = self.transition_path if self.transition_path.exists() else self.legacy_handoff_path
        data = load_json_file(source_path, default={})
        if not isinstance(data, dict):
            return {}
        return {
            str(chapter_id): self._normalize_transition(payload)
            for chapter_id, payload in data.items()
            if isinstance(payload, dict)
        }

    def update(
        self,
        *,
        chapter_id: str,
        story_outline_summary: str,
        chapter_outline: dict[str, Any],
        chapter_text: str,
    ) -> tuple[dict[str, list[str]], dict[str, Any]]:
        # Both open loops and adjacent-chapter transition state are extracted
        # from the same chapter text, so they share one post-chapter LLM call.
        open_loops = self.load_open_loops()
        payload = self.invoke_json(
            self.prompts.update_continuity,
            open_loops=json.dumps(open_loops, ensure_ascii=False, indent=2),
            story_outline_summary=story_outline_summary,
            chapter_outline=json.dumps(chapter_outline, ensure_ascii=False, indent=2),
            chapter_text=chapter_text,
        )
        if not isinstance(payload, dict):
            payload = {}

        next_open_loops = self._normalize_open_loops(payload.get("open_loops"))
        transition = self._normalize_transition(payload.get("chapter_transition"))
        transition["transition_version"] = self.transition_version

        all_transitions = self.load_transitions()
        all_transitions[chapter_id] = transition

        save_json_file(next_open_loops, self.open_loops_path)
        save_json_file(all_transitions, self.transition_path)
        return next_open_loops, transition

    def _normalize_open_loops(self, data: Any) -> dict[str, list[str]]:
        if not isinstance(data, dict):
            data = {}
        return {
            "unresolved_plot_threads": self._coerce_list(
                data.get("unresolved_plot_threads")
            ),
            "unresolved_conflicts": self._coerce_list(data.get("unresolved_conflicts")),
            "promises_or_payoffs": self._coerce_list(data.get("promises_or_payoffs")),
        }

    def _normalize_transition(self, data: Any) -> dict[str, Any]:
        if not isinstance(data, dict):
            data = {}
        return {
            "location": str(data.get("location") or "").strip(),
            "time_state": str(data.get("time_state") or "").strip(),
            "active_characters": self._coerce_list(data.get("active_characters")),
            "dominant_emotion": str(data.get("dominant_emotion") or "").strip(),
            "immediate_goal": str(data.get("immediate_goal") or "").strip(),
            "open_micro_threads": self._coerce_list(data.get("open_micro_threads")),
            "carryover_objects": self._coerce_list(data.get("carryover_objects")),
            "next_scene_impulse": str(data.get("next_scene_impulse") or "").strip(),
            "closing_state": str(data.get("closing_state") or "").strip(),
            "carry_forward_pressure": choose_carry_forward_pressure(
                data.get("carry_forward_pressure") or data.get("ending_hook"),
                data.get("next_scene_impulse"),
                self._coerce_list(data.get("open_micro_threads"))[0]
                if self._coerce_list(data.get("open_micro_threads"))
                else "",
                data.get("closing_state"),
                data.get("immediate_goal"),
            ),
            "last_resolved_beat": str(data.get("last_resolved_beat") or "").strip(),
            "must_not_repeat_next": self._coerce_list(data.get("must_not_repeat_next")),
            "transition_version": int(
                data.get("transition_version")
                or data.get("continuity_version")
                or self.transition_version
            ),
        }

    @staticmethod
    def _coerce_list(value: Any) -> list[str]:
        if value is None:
            return []
        if isinstance(value, list):
            return [str(item).strip() for item in value if str(item).strip()]
        text = str(value).strip()
        return [text] if text else []


OpenLoopUpdater = ContinuityUpdater
