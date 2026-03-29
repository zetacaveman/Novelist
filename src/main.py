"""CLI entrypoint for Novelist v0.2."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from openai import APIConnectionError, RateLimitError

# Add project root to Python path.
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.utils.config import get_language
from src.utils.file_utils import load_json_file


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Novelist v0.2 chapter drafting pipeline")
    parser.add_argument("--language", default=None, help="Language code: zh, en, ja")
    parser.add_argument("--input-path", default="input/input.txt", help="Path to the main input file")
    parser.add_argument(
        "--output-path",
        default="output/novel_merged.txt",
        help="Path to the merged novel output",
    )
    parser.add_argument(
        "--force-book-outline",
        action="store_true",
        help="Compatibility flag. Normal runs already regenerate staged setting/story artifacts.",
    )
    parser.add_argument(
        "--force-chapter-outlines",
        action="store_true",
        help="Compatibility flag. Normal runs already regenerate intermediate/03_章节大纲.json.",
    )
    parser.add_argument(
        "--force-chapters",
        action="store_true",
        help="Compatibility flag. Normal runs already regenerate chapter drafts.",
    )
    parser.add_argument(
        "--stitch-boundaries",
        action="store_true",
        help="Run the optional boundary-repair pass after chapter drafting",
    )
    parser.add_argument(
        "--merge-existing",
        action="store_true",
        help="Merge existing chapter files without making new model API calls",
    )
    return parser


def main() -> None:
    args = build_parser().parse_args()
    language = args.language or get_language()

    try:
        from src.core.novel_generator import NovelGenerator

        generator = NovelGenerator(language=language)

        if args.merge_existing:
            chapter_outlines = load_json_file("intermediate/03_章节大纲.json", default=None)
            if chapter_outlines is None:
                chapter_outlines = load_json_file("intermediate/chapter_outlines.json", default=[])
            if not isinstance(chapter_outlines, list) or not chapter_outlines:
                raise FileNotFoundError("缺少 intermediate/03_章节大纲.json，无法合并现有章节。")
            _, merged_count = generator.merge_existing_chapters(
                chapter_outlines,
                output_path=args.output_path,
            )
            print(f"Merged {merged_count} existing chapters to {args.output_path}")
            return

        generator.run(
            input_path=args.input_path,
            output_path=args.output_path,
            force_book_outline=args.force_book_outline,
            force_chapter_outlines=args.force_chapter_outlines,
            force_chapters=args.force_chapters,
            stitch_boundaries=args.stitch_boundaries,
        )
        print(f"Merged novel saved to {args.output_path}")

    except ValueError as error:
        print(f"配置错误: {error}")
        print("请确保在 .env 文件中配置了 OPENAI_API_KEY 或 DEEPSEEK_API_KEY")
        sys.exit(1)
    except FileNotFoundError as error:
        print(f"文件错误: {error}")
        sys.exit(1)
    except RateLimitError as error:
        error_text = str(error)
        if "insufficient_quota" in error_text:
            print("OpenAI API 配额不足。这不是 conda/base 环境问题，而是当前 API 账户额度不足。")
            print("可行做法：补充 OpenAI 配额、切换到可用的 API key/提供商，或改用更便宜的模型后再运行。")
            print("如果你只是想查看已生成内容，可运行: python -m src.main --merge-existing")
        else:
            print("模型 API 达到速率限制，请稍等后重试。")
            print("如果你只是想查看已生成内容，可运行: python -m src.main --merge-existing")
        sys.exit(1)
    except APIConnectionError as error:
        print(f"模型 API 连接失败: {error}")
        print("请检查网络、API base URL，或供应商配置。")
        sys.exit(1)
    except Exception as error:
        print(f"生成过程中出现错误: {error}")
        raise


if __name__ == "__main__":
    main()
