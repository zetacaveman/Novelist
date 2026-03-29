"""File utilities used by the generation pipeline."""
import json
from pathlib import Path
from typing import Any


def read_text_file(path: str | Path) -> str:
    """Read a UTF-8 text file and return stripped content."""
    file_path = Path(path)
    if not file_path.exists():
        raise FileNotFoundError(f"文件不存在: {file_path}")

    with file_path.open("r", encoding="utf-8") as handle:
        return handle.read().strip()


def write_text_file(content: str, path: str | Path) -> str:
    """Write a UTF-8 text file, creating parent directories when needed."""
    file_path = Path(path)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    with file_path.open("w", encoding="utf-8") as handle:
        handle.write(content)
    return str(file_path)


def load_json_file(path: str | Path, default: Any = None) -> Any:
    """Load JSON if the file exists, otherwise return the provided default."""
    file_path = Path(path)
    if not file_path.exists():
        return default

    with file_path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def save_json_file(data: Any, path: str | Path) -> str:
    """Save JSON with stable formatting."""
    file_path = Path(path)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    with file_path.open("w", encoding="utf-8") as handle:
        json.dump(data, handle, ensure_ascii=False, indent=2)
    return str(file_path)


def read_input_file(input_path: str = "input/input.txt") -> str:
    """Read the user input file."""
    return read_text_file(input_path)


def save_output_file(content: str, output_path: str = "output/novel_merged.txt") -> str:
    """Save final output text."""
    return write_text_file(content, output_path)


def save_intermediate_file(content: str, filename: str) -> str:
    """Save an intermediate text artifact."""
    return write_text_file(content, Path("intermediate") / filename)
