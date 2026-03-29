"""Story-outline planning for the Novelist staged workflow."""
from __future__ import annotations

from pathlib import Path

from src.core.base import LLMTask
from src.utils.file_utils import read_text_file, write_text_file


class OutlinePlanner(LLMTask):
    """Create the story-outline artifact."""

    generated_outline_path = Path("intermediate/02_故事大纲.txt")
    legacy_generated_outline_path = Path("intermediate/book_outline.txt")
    explicit_outline_paths = (
        Path("input/02_故事大纲.txt"),
        Path("input/book_outline.txt"),
    )
    seed_outline_paths = (
        Path("input/02_故事大纲_seed.txt"),
        Path("input/book_outline_seed.txt"),
    )

    def __init__(self, llm, prompts):
        super().__init__(llm)
        self.prompts = prompts

    def plan(self, user_input: str, world_setting: str, *, force: bool = False) -> str:
        # Only explicit input files are durable. Generated intermediate outlines
        # are overwritten on normal runs.
        explicit_outline = self._read_first_available(self.explicit_outline_paths)
        if explicit_outline:
            self._write_outline(explicit_outline)
            return explicit_outline

        outline_seed = self._read_first_available(self.seed_outline_paths) or "No outline seed provided."
        outline = self.invoke_text(
            self.prompts.plot_book,
            user_input=user_input,
            world_setting=world_setting,
            provided_outline=outline_seed,
        )
        self._write_outline(outline)
        return outline

    def _write_outline(self, outline: str) -> None:
        # Keep the legacy filename in sync so older tooling and already-generated
        # runs do not break while the staged names settle.
        write_text_file(outline, self.generated_outline_path)
        write_text_file(outline, self.legacy_generated_outline_path)

    def _read_first_available(self, paths: tuple[Path, ...]) -> str:
        for path in paths:
            content = self._read_optional(path)
            if content:
                return content
        return ""

    @staticmethod
    def _read_optional(path: Path) -> str:
        if not path.exists():
            return ""
        return read_text_file(path)
