"""Debug a single v0.2 prompt stage and save prompt/response pairs.

Usage examples:
  python -m src.debug_layer --stage setting
  python -m src.debug_layer --stage story
  python -m src.debug_layer --stage chapters
  python -m src.debug_layer --stage write --chapter 1
  python -m src.debug_layer --stage continuity --chapter 1
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.core.novel_generator import NovelGenerator
from src.utils.config import get_language
from src.utils.file_utils import load_json_file, read_input_file, read_text_file

INTERMEDIATE = PROJECT_ROOT / "intermediate"
OUTPUT = PROJECT_ROOT / "output" / "chapters"
DEBUG_DIR = PROJECT_ROOT / "debug"


def save_debug(name: str, content: str) -> None:
    DEBUG_DIR.mkdir(parents=True, exist_ok=True)
    path = DEBUG_DIR / f"{name}.txt"
    path.write_text(content, encoding="utf-8")
    print(f"已保存: {path}")


def chapter_outline_at(chapter_number: int) -> dict:
    chapter_path = INTERMEDIATE / "03_章节大纲.json"
    if not chapter_path.exists():
        chapter_path = INTERMEDIATE / "chapter_outlines.json"
    chapter_outlines = load_json_file(chapter_path, default=[])
    if not isinstance(chapter_outlines, list) or chapter_number < 1 or chapter_number > len(chapter_outlines):
        raise ValueError(
            f"{chapter_path.name} 中没有第 {chapter_number} 章"
        )
    return chapter_outlines[chapter_number - 1]


def chapter_text_at(chapter_number: int) -> str:
    path = OUTPUT / f"chapter_{chapter_number:02d}.txt"
    return read_text_file(path)


def json_text(path: Path, default: dict | list) -> str:
    data = load_json_file(path, default=default)
    return json.dumps(data, ensure_ascii=False, indent=2)


def main() -> None:
    parser = argparse.ArgumentParser(description="Debug a single v0.2 prompt stage")
    parser.add_argument(
        "--stage",
        required=True,
        choices=[
            "book",
            "setting",
            "story",
            "chapters",
            "write",
            "continuity",
            "transition",
            "stitch",
            "open_loops",
        ],
    )
    parser.add_argument("--chapter", type=int, default=1, help="1-based chapter number")
    parser.add_argument("--lang", default=None, help="Language code")
    args = parser.parse_args()

    generator = NovelGenerator(language=args.lang or get_language())
    stage = args.stage
    user_input = read_input_file()
    setting_path = INTERMEDIATE / "01_世界设定.txt"
    story_path = INTERMEDIATE / "02_故事大纲.txt"
    if not story_path.exists():
        story_path = INTERMEDIATE / "book_outline.txt"
    world_setting = read_text_file(setting_path) if setting_path.exists() else ""
    story_outline = read_text_file(story_path) if story_path.exists() else ""
    setting_summary = generator.helper.truncate_text(world_setting, 1200) if world_setting else ""
    story_summary = generator.helper.truncate_text(story_outline, 3000) if story_outline else ""

    if stage == "setting":
        template = generator.prompts.plot_setting
        kwargs = {
            "user_input": user_input,
        }
    elif stage == "story" or stage == "book":
        template = generator.prompts.plot_book
        kwargs = {
            "world_setting": world_setting or "No world setting provided.",
            "user_input": user_input,
            "provided_outline": "No outline seed provided.",
        }
    elif stage == "chapters":
        if not story_outline:
            raise FileNotFoundError(f"缺少 {story_path}")
        template = generator.prompts.plot_chapters
        kwargs = {"story_outline": story_outline}
    elif stage == "write":
        chapter_outline = chapter_outline_at(args.chapter)
        previous_text = ""
        previous_transition_path = INTERMEDIATE / "chapter_transitions.json"
        if not previous_transition_path.exists():
            previous_transition_path = INTERMEDIATE / "chapter_handoffs.json"
        previous_transitions = load_json_file(previous_transition_path, default={})
        previous_transition = {}
        if args.chapter > 1:
            previous_text = chapter_text_at(args.chapter - 1)
            if isinstance(previous_transitions, dict):
                previous_transition = previous_transitions.get(f"chapter_{args.chapter - 1:02d}", {})
        template = generator.prompts.write_chapter
        kwargs = {
            "world_setting_summary": setting_summary,
            "story_outline_summary": story_summary,
            "chapter_outline": json.dumps(chapter_outline, ensure_ascii=False, indent=2),
            "open_loops": json_text(PROJECT_ROOT / "intermediate/open_loops.json", {}),
            "previous_chapter_text": previous_text or "No previous chapter.",
            "previous_chapter_ending": generator._chapter_ending_excerpt(previous_text),
            "previous_chapter_transition": json.dumps(previous_transition, ensure_ascii=False, indent=2),
        }
    elif stage in {"continuity", "transition", "open_loops"}:
        chapter_outline = chapter_outline_at(args.chapter)
        chapter_text = chapter_text_at(args.chapter)
        template = generator.prompts.update_continuity
        kwargs = {
            "open_loops": json_text(PROJECT_ROOT / "intermediate/open_loops.json", {}),
            "story_outline_summary": story_summary,
            "chapter_outline": json.dumps(chapter_outline, ensure_ascii=False, indent=2),
            "chapter_text": chapter_text,
        }
    elif stage == "stitch":
        if args.chapter <= 1:
            raise ValueError("stitch stage requires chapter >= 2")
        chapter_outline = chapter_outline_at(args.chapter)
        previous_text = chapter_text_at(args.chapter - 1)
        transition_path = INTERMEDIATE / "chapter_transitions.json"
        if not transition_path.exists():
            transition_path = INTERMEDIATE / "chapter_handoffs.json"
        previous_transitions = load_json_file(transition_path, default={})
        previous_transition = {}
        if isinstance(previous_transitions, dict):
            previous_transition = previous_transitions.get(f"chapter_{args.chapter - 1:02d}", {})
        template = generator.prompts.stitch_chapter_boundary
        kwargs = {
            "previous_chapter_ending": generator._chapter_ending_excerpt(previous_text),
            "previous_chapter_transition": json.dumps(previous_transition, ensure_ascii=False, indent=2),
            "current_chapter_outline": json.dumps(chapter_outline, ensure_ascii=False, indent=2),
            "current_chapter_text": chapter_text_at(args.chapter),
        }

    prompt_text = template.format(**kwargs)
    save_debug(f"{stage}_prompt", prompt_text)

    content = generator.llm.invoke(prompt_text)
    save_debug(f"{stage}_response", str(content))
    print("完成。")


if __name__ == "__main__":
    main()
