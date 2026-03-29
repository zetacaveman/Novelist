"""High-level orchestrator for the staged v0.2 chapter pipeline.

The design stays close to upstream main branch in the early phases:
input -> world setting -> story outline -> chapter outline.

It then swaps the old Episode/Beat textualization stack for chapter-by-chapter
drafting, with only lightweight local continuity artifacts around each chapter.
"""
from __future__ import annotations
from pathlib import Path
from typing import Any

from src.core.base import LLMTask, OpenAIChatClient
from src.core.chapter_transition import ChapterTransitionManager
from src.core.chapter_planner import ChapterPlanner
from src.core.chapter_writer import ChapterWriter
from src.core.open_loop_updater import ContinuityUpdater
from src.core.outline_planner import OutlinePlanner
from src.core.setting_planner import SettingPlanner
from src.prompts.prompt_loader import load_prompts
from src.utils.config import get_api_base_url, get_api_key, get_language, get_model_name
from src.utils.file_utils import (
    read_input_file,
    read_text_file,
    save_output_file,
    write_text_file,
)


class NovelGenerator:
    """Orchestrates staged planning, chapter drafting, transitions, and merge."""

    chapter_output_dir = Path("output/chapters")
    merged_output_path = Path("output/novel_merged.txt")

    def __init__(self, language: str = None):
        api_key = get_api_key()
        api_base = get_api_base_url()
        model_name = get_model_name()

        self.llm = OpenAIChatClient(
            api_key=api_key,
            base_url=api_base,
            model=model_name,
            temperature=0.8,
        )
        self.language = language if language else get_language()
        self.prompts = load_prompts(self.language)
        self.helper = LLMTask(self.llm)

        self.setting_planner = SettingPlanner(self.llm, self.prompts)
        self.outline_planner = OutlinePlanner(self.llm, self.prompts)
        self.chapter_planner = ChapterPlanner(self.llm, self.prompts)
        self.chapter_writer = ChapterWriter(self.llm, self.prompts)
        self.chapter_transition = ChapterTransitionManager(self.llm, self.prompts)
        self.continuity_updater = ContinuityUpdater(self.llm, self.prompts)

    def run(
        self,
        input_path: str = "input/input.txt",
        output_path: str | None = None,
        *,
        force_book_outline: bool = False,
        force_chapter_outlines: bool = False,
        force_chapters: bool = False,
        stitch_boundaries: bool = False,
    ) -> str:
        user_input = read_input_file(input_path)
        self._progress("read_input", detail=input_path)
        # Normal runs regenerate generated artifacts instead of reusing
        # intermediates or prior chapter drafts. Only explicit input files and
        # merge-existing mode opt into reuse.
        force_book_outline = True
        force_chapter_outlines = True
        force_chapters = True

        try:
            # Stage 1 establishes a compact setting artifact that later stages can
            # repeatedly reuse without carrying the user's raw input everywhere.
            self._progress(
                "world_setting_start",
                detail=self._stage_mode(
                    force=force_book_outline,
                    generated_path=self.setting_planner.generated_setting_path,
                ),
            )
            world_setting = self.setting_planner.plan(user_input, force=force_book_outline)
            self._progress("world_setting_done", detail=str(self.setting_planner.generated_setting_path))
        except Exception as error:
            raise RuntimeError(f"{self._message('world_setting_label')} failed: {error}") from error

        try:
            # Stage 2 turns the premise plus the reusable setting frame into a
            # full-book story plan. This is the global arc source for chapter work.
            self._progress(
                "story_outline_start",
                detail=self._stage_mode(
                    force=force_book_outline,
                    generated_path=self.outline_planner.generated_outline_path,
                ),
            )
            story_outline = self.outline_planner.plan(
                user_input,
                world_setting,
                force=force_book_outline,
            )
            self._progress(
                "story_outline_done",
                detail=str(self.outline_planner.generated_outline_path),
            )
        except Exception as error:
            raise RuntimeError(f"{self._message('story_outline_label')} failed: {error}") from error

        try:
            # Stage 3 produces the durable chapter plan that controls the rest of
            # the run. This is also where chapter-count capping happens.
            self._progress(
                "chapter_plan_start",
                detail=self._stage_mode(
                    force=force_chapter_outlines,
                    generated_path=self.chapter_planner.chapter_outline_path,
                ),
            )
            chapter_outlines = self.chapter_planner.plan(
                story_outline,
                force=force_chapter_outlines,
            )
            self._progress(
                "chapter_plan_done",
                detail=f"{len(chapter_outlines)} chapters -> {self.chapter_planner.chapter_outline_path}",
            )
        except Exception as error:
            raise RuntimeError(f"{self._message('chapter_plan_label')} failed: {error}") from error

        # Open loops and transitions are the only drafting-side memory kept in
        # this repo. Story-state and character-state systems are intentionally out.
        self.continuity_updater.initialize()
        previous_chapter_text = ""
        previous_chapter_transition: dict[str, Any] = {}
        # The writer sees compact summaries rather than full upstream artifacts to
        # keep per-chapter prompt cost bounded.
        setting_summary = self.helper.truncate_text(world_setting, 1200)
        story_outline_summary = self.helper.truncate_text(story_outline, 3000)
        total_chapters = len(chapter_outlines)

        for index, chapter_outline in enumerate(chapter_outlines):
            # Each chapter is freshly generated in the current workflow, then the
            # lightweight continuity artifacts are updated only when another
            # chapter still needs them.
            open_loops = self.continuity_updater.load_open_loops()
            chapter_path = self._chapter_path(index)
            chapter_id = str(chapter_outline.get("chapter_id") or f"chapter_{index + 1:02d}")
            chapter_label = self._chapter_label(index + 1, total_chapters, chapter_outline)
            current_step = self._message("chapter_check")
            has_next_chapter = index < total_chapters - 1

            try:
                # The writer gets only the current chapter plan plus a narrow
                # continuity window from the previous chapter.
                self._progress("chapter_write", detail=chapter_label)
                current_step = self._message("chapter_write")
                chapter_text = self.chapter_writer.write(
                    world_setting_summary=setting_summary,
                    story_outline_summary=story_outline_summary,
                    chapter_outline=chapter_outline,
                    open_loops=open_loops,
                    previous_chapter_text=self._previous_context_for_chapter(
                        previous_chapter_text,
                        chapter_outline,
                    ),
                    previous_chapter_ending=self._chapter_ending_excerpt(previous_chapter_text),
                    previous_chapter_transition=previous_chapter_transition,
                )
                write_text_file(chapter_text, chapter_path)

                if (
                    stitch_boundaries
                    and index > 0
                    and self._should_stitch_boundary(chapter_outline)
                ):
                    # Boundary stitching is now an explicit repair pass, not part
                    # of the default drafting path.
                    self._progress("chapter_stitch", detail=chapter_label)
                    current_step = self._message("chapter_stitch")
                    chapter_text = self.chapter_transition.stitch_boundary(
                        previous_chapter_ending=self._chapter_ending_excerpt(previous_chapter_text),
                        previous_chapter_transition=previous_chapter_transition,
                        current_chapter_outline=chapter_outline,
                        current_chapter_text=chapter_text,
                    )
                    chapter_text = self.chapter_writer.postprocess(chapter_text, chapter_outline)
                    write_text_file(chapter_text, chapter_path)

                if has_next_chapter:
                    self._progress(
                        "chapter_continuity",
                        detail=(
                            f"{chapter_label} -> "
                            f"{self.continuity_updater.open_loops_path.name} + "
                            f"{self.continuity_updater.transition_path.name}"
                        ),
                    )
                    current_step = self._message("chapter_continuity")
                    _, chapter_transition = self.continuity_updater.update(
                        chapter_id=chapter_id,
                        story_outline_summary=story_outline_summary,
                        chapter_outline=chapter_outline,
                        chapter_text=chapter_text,
                    )
                else:
                    chapter_transition = {}

                previous_chapter_text = chapter_text
                previous_chapter_transition = chapter_transition
                self._progress("chapter_done", detail=f"{chapter_label} -> {chapter_path.name}")
            except Exception as error:
                raise RuntimeError(f"{chapter_label} failed during {current_step}: {error}") from error

        self._progress("merge_start", detail=str(output_path or self.merged_output_path))
        try:
            merged_text = self.merge_chapters(chapter_outlines, output_path=output_path)
        except Exception as error:
            raise RuntimeError(f"{self._message('merge_label')} failed: {error}") from error
        self._progress("merge_done", detail=str(output_path or self.merged_output_path))
        return merged_text

    def _previous_context_for_chapter(
        self,
        previous_chapter_text: str,
        chapter_outline: dict[str, Any],
    ) -> str:
        if not previous_chapter_text:
            return "No previous chapter."

        opening_mode = str(chapter_outline.get("opening_mode") or "").strip().lower()
        if opening_mode == "direct_continuation":
            return self.helper.truncate_text(previous_chapter_text, 800)

        if opening_mode in {"", "aftermath", "pov_switch", "scene_cut", "time_skip", "delayed_payoff"}:
            return self._chapter_ending_excerpt(previous_chapter_text)

        return self._chapter_ending_excerpt(previous_chapter_text)

    @staticmethod
    def _should_stitch_boundary(chapter_outline: dict[str, Any]) -> bool:
        opening_mode = str(chapter_outline.get("opening_mode") or "").strip().lower()
        return opening_mode in {"", "direct_continuation", "aftermath"}

    def merge_chapters(
        self,
        chapter_outlines: list[dict[str, Any]],
        *,
        output_path: str | None = None,
    ) -> str:
        parts: list[str] = []
        for index, chapter_outline in enumerate(chapter_outlines):
            chapter_text = read_text_file(self._chapter_path(index))
            heading = self._chapter_heading(index + 1, chapter_outline.get("title", ""))
            parts.append(f"{heading}\n\n{chapter_text.strip()}")

        merged_text = "\n\n".join(parts).strip()
        save_output_file(merged_text, output_path or str(self.merged_output_path))
        return merged_text

    def merge_existing_chapters(
        self,
        chapter_outlines: list[dict[str, Any]],
        *,
        output_path: str | None = None,
    ) -> tuple[str, int]:
        self._progress("merge_existing_start", detail=str(output_path or self.merged_output_path))
        parts: list[str] = []
        merged_count = 0

        for index, chapter_outline in enumerate(chapter_outlines):
            chapter_path = self._chapter_path(index)
            if not chapter_path.exists():
                break

            chapter_text = read_text_file(chapter_path)
            heading = self._chapter_heading(index + 1, chapter_outline.get("title", ""))
            parts.append(f"{heading}\n\n{chapter_text.strip()}")
            merged_count += 1

        if not parts:
            raise FileNotFoundError("没有可合并的现有章节文件。")

        merged_text = "\n\n".join(parts).strip()
        save_output_file(merged_text, output_path or str(self.merged_output_path))
        self._progress("merge_existing_done", detail=f"{merged_count} -> {output_path or self.merged_output_path}")
        return merged_text, merged_count

    def _chapter_path(self, index: int) -> Path:
        self.chapter_output_dir.mkdir(parents=True, exist_ok=True)
        return self.chapter_output_dir / f"chapter_{index + 1:02d}.txt"

    def _chapter_heading(self, chapter_number: int, title: str) -> str:
        title = title.strip()
        if self.language == "zh":
            return f"第{chapter_number:02d}章：{title}" if title else f"第{chapter_number:02d}章"
        if self.language == "ja":
            return f"第{chapter_number:02d}章：{title}" if title else f"第{chapter_number:02d}章"
        return f"Chapter {chapter_number:02d}: {title}" if title else f"Chapter {chapter_number:02d}"

    @staticmethod
    def _chapter_ending_excerpt(chapter_text: str, max_chars: int = 1200) -> str:
        text = chapter_text.strip()
        if not text:
            return ""

        paragraphs = [part.strip() for part in text.split("\n\n") if part.strip()]
        excerpt = "\n\n".join(paragraphs[-3:]) if paragraphs else text
        if len(excerpt) <= max_chars:
            return excerpt
        return excerpt[-max_chars:].lstrip()

    def _progress(self, key: str, *, detail: str = "") -> None:
        prefix = self._message(key)
        if detail:
            print(f"{prefix}: {detail}")
        else:
            print(prefix)

    def _chapter_label(self, number: int, total: int, chapter_outline: dict[str, Any]) -> str:
        title = str(chapter_outline.get("title") or "").strip()
        if self.language == "zh":
            return f"第{number:02d}/{total:02d}章 {title}".strip()
        if self.language == "ja":
            return f"第{number:02d}/{total:02d}章 {title}".strip()
        return f"Chapter {number:02d}/{total:02d} {title}".strip()

    def _stage_mode(
        self,
        *,
        force: bool,
        generated_path: Path,
        explicit_path: Path | None = None,
    ) -> str:
        if force:
            return self._message("mode_regenerate")
        if explicit_path is not None and explicit_path.exists():
            return f"{self._message('mode_use_input')} {explicit_path}"
        return self._message("mode_generate")

    def _message(self, key: str) -> str:
        messages = {
            "zh": {
                "read_input": "[输入] 读取需求",
                "world_setting_label": "世界设定阶段",
                "world_setting_start": "[1/6] 世界设定",
                "world_setting_done": "[1/6] 世界设定完成",
                "story_outline_label": "故事大纲阶段",
                "story_outline_start": "[2/6] 故事大纲",
                "story_outline_done": "[2/6] 故事大纲完成",
                "chapter_plan_label": "章节大纲阶段",
                "chapter_plan_start": "[3/6] 章节大纲",
                "chapter_plan_done": "[3/6] 章节大纲完成",
                "chapter_check": "检查章节状态",
                "chapter_reuse": "[4/6] 复用已有章节",
                "chapter_write": "[4/6] 生成章节",
                "chapter_stitch": "[4/6] 平滑章节边界",
                "chapter_continuity": "[5/6] 更新 continuity",
                "chapter_done": "[5/6] 章节完成",
                "merge_label": "合并阶段",
                "merge_start": "[6/6] 合并全文",
                "merge_done": "[6/6] 合并完成",
                "merge_existing_start": "[合并] 使用现有章节",
                "merge_existing_done": "[合并] 已输出合并文件",
                "mode_regenerate": "强制重新生成",
                "mode_use_input": "使用输入文件",
                "mode_reuse": "复用已有文件",
                "mode_generate": "需要生成",
            },
            "ja": {
                "read_input": "[入力] 要求を読み込み",
                "world_setting_label": "世界設定段階",
                "world_setting_start": "[1/6] 世界設定",
                "world_setting_done": "[1/6] 世界設定完了",
                "story_outline_label": "物語アウトライン段階",
                "story_outline_start": "[2/6] 物語アウトライン",
                "story_outline_done": "[2/6] 物語アウトライン完了",
                "chapter_plan_label": "章計画段階",
                "chapter_plan_start": "[3/6] 章アウトライン",
                "chapter_plan_done": "[3/6] 章アウトライン完了",
                "chapter_check": "章状態の確認",
                "chapter_reuse": "[4/6] 既存章を再利用",
                "chapter_write": "[4/6] 章を執筆",
                "chapter_stitch": "[4/6] 章境界を調整",
                "chapter_continuity": "[5/6] continuity を更新",
                "chapter_done": "[5/6] 章完了",
                "merge_label": "結合段階",
                "merge_start": "[6/6] 全文を結合",
                "merge_done": "[6/6] 結合完了",
                "merge_existing_start": "[結合] 既存章を使用",
                "merge_existing_done": "[結合] 結合ファイルを出力",
                "mode_regenerate": "強制再生成",
                "mode_use_input": "入力ファイルを使用",
                "mode_reuse": "既存ファイルを再利用",
                "mode_generate": "生成が必要",
            },
            "en": {
                "read_input": "[Input] Reading request",
                "world_setting_label": "World setting stage",
                "world_setting_start": "[1/6] World setting",
                "world_setting_done": "[1/6] World setting done",
                "story_outline_label": "Story outline stage",
                "story_outline_start": "[2/6] Story outline",
                "story_outline_done": "[2/6] Story outline done",
                "chapter_plan_label": "Chapter planning stage",
                "chapter_plan_start": "[3/6] Chapter outlines",
                "chapter_plan_done": "[3/6] Chapter outlines done",
                "chapter_check": "checking chapter status",
                "chapter_reuse": "[4/6] Reusing chapter",
                "chapter_write": "[4/6] Writing chapter",
                "chapter_stitch": "[4/6] Stitching chapter boundary",
                "chapter_continuity": "[5/6] Updating continuity",
                "chapter_done": "[5/6] Chapter done",
                "merge_label": "Merge stage",
                "merge_start": "[6/6] Merging novel",
                "merge_done": "[6/6] Merge done",
                "merge_existing_start": "[Merge] Using existing chapters",
                "merge_existing_done": "[Merge] Wrote merged file",
                "mode_regenerate": "force regenerate",
                "mode_use_input": "using input file",
                "mode_reuse": "reusing existing file",
                "mode_generate": "will generate",
            },
        }
        language_messages = messages.get(self.language, messages["en"])
        return language_messages.get(key, key)
