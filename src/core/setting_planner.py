"""World-setting planning for the Novelist staged workflow."""
from __future__ import annotations

from pathlib import Path

from src.core.base import LLMTask
from src.utils.file_utils import read_text_file, write_text_file


class SettingPlanner(LLMTask):
    """Create the lightweight world-setting artifact."""

    generated_setting_path = Path("intermediate/01_世界设定.txt")
    explicit_setting_paths = (
        Path("input/01_世界设定.txt"),
        Path("input/world_setting.txt"),
    )

    def __init__(self, llm, prompts):
        super().__init__(llm)
        self.prompts = prompts

    def plan(self, user_input: str, *, force: bool = False) -> str:
        # Only explicit user-supplied files are treated as durable inputs.
        # Generated intermediate artifacts are overwritten on normal runs.
        explicit_setting = self._read_first_available(self.explicit_setting_paths)
        if explicit_setting:
            write_text_file(explicit_setting, self.generated_setting_path)
            return explicit_setting

        setting = self.invoke_text(self.prompts.plot_setting, user_input=user_input)
        write_text_file(setting, self.generated_setting_path)
        return setting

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
