"""Prompt loader for the Novelist v0.2 workflow."""
import importlib
from dataclasses import dataclass

from src.utils.config import DEFAULT_LANGUAGE, SUPPORTED_LANGUAGES, get_language


@dataclass(frozen=True)
class Prompts:
    """Task-based prompts for the chapter drafting pipeline."""

    plot_setting: str
    plot_book: str
    plot_chapters: str
    write_chapter: str
    update_continuity: str
    stitch_chapter_boundary: str


def load_prompts(language: str = None) -> Prompts:
    """Load prompts for the requested language."""
    if language is None:
        language = get_language()

    if language not in SUPPORTED_LANGUAGES:
        print(f"警告: 不支持的语言 '{language}'，使用默认语言 '{DEFAULT_LANGUAGE}'")
        language = DEFAULT_LANGUAGE

    try:
        prompt_module = importlib.import_module(f"src.prompts.{language}.prompts")
        return Prompts(
            plot_setting=prompt_module.PLOT_SETTING_PROMPT,
            plot_book=prompt_module.PLOT_BOOK_PROMPT,
            plot_chapters=prompt_module.PLOT_CHAPTERS_PROMPT,
            write_chapter=prompt_module.WRITE_CHAPTER_PROMPT,
            update_continuity=prompt_module.UPDATE_CONTINUITY_PROMPT,
            stitch_chapter_boundary=prompt_module.STITCH_CHAPTER_BOUNDARY_PROMPT,
        )
    except ImportError as error:
        raise ValueError(
            f"无法加载语言 '{language}' 的提示词: {error}. "
            f"请确保 src/prompts/{language}/prompts.py 文件存在。"
        ) from error
    except AttributeError as error:
        raise ValueError(
            f"提示词模块缺少必需的提示词模板: {error}. "
            "请确保提示词模块包含 v0.2 所需的全部任务提示词。"
        ) from error
