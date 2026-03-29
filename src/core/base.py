"""Shared helpers for prompt formatting and OpenAI-compatible chat calls."""
from __future__ import annotations

import json
from typing import Any

from openai import OpenAI


class OpenAIChatClient:
    """Minimal text-generation wrapper for OpenAI-compatible chat APIs."""

    def __init__(
        self,
        *,
        api_key: str,
        base_url: str,
        model: str,
        temperature: float = 0.8,
    ) -> None:
        self.client = OpenAI(api_key=api_key, base_url=base_url)
        self.model = model
        self.temperature = temperature

    def invoke(self, prompt: str) -> str:
        response = self.client.chat.completions.create(
            model=self.model,
            temperature=self.temperature,
            messages=[{"role": "user", "content": prompt}],
        )
        message = response.choices[0].message.content
        if isinstance(message, list):
            parts: list[str] = []
            for item in message:
                text = getattr(item, "text", None)
                if text:
                    parts.append(text)
            return "\n".join(parts).strip()
        return str(message or "").strip()


class LLMTask:
    """Common prompt execution and JSON extraction helpers."""

    def __init__(self, llm: OpenAIChatClient):
        self.llm = llm

    def invoke_text(self, template: str, **kwargs: Any) -> str:
        prompt = template.format(**kwargs)
        return self.llm.invoke(prompt)

    def invoke_json(self, template: str, **kwargs: Any) -> Any:
        return self.extract_json(self.invoke_text(template, **kwargs))

    @staticmethod
    def strip_code_fences(content: str) -> str:
        stripped = content.strip()
        if stripped.startswith("```"):
            lines = stripped.splitlines()
            if lines:
                lines = lines[1:]
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            stripped = "\n".join(lines).strip()
        return stripped

    @classmethod
    def extract_json(cls, content: str) -> Any:
        stripped = cls.strip_code_fences(content)
        decoder = json.JSONDecoder()

        for index, char in enumerate(stripped):
            if char not in "[{":
                continue
            try:
                parsed, _ = decoder.raw_decode(stripped[index:])
                return parsed
            except json.JSONDecodeError:
                continue

        raise ValueError("模型输出中未找到可解析的 JSON")

    @staticmethod
    def truncate_text(content: str, limit: int) -> str:
        if len(content) <= limit:
            return content
        return f"{content[:limit].rstrip()}..."
