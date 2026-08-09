import json
import os
import urllib.request
import urllib.error
from pathlib import Path


class Translator:
    """基于 DeepSeek 的英文→中文翻译服务，带内存缓存避免重复调用。"""

    API_URL = "https://api.deepseek.com/chat/completions"
    MODEL = "deepseek-chat"

    def __init__(self, api_key: str | None = None, cache_size: int = 512):
        self._api_key = api_key or os.environ.get("DEEPSEEK_API_KEY", "")
        self._cache: dict[str, str] = {}
        self._cache_size = cache_size

    @property
    def available(self) -> bool:
        return bool(self._api_key)

    def translate(self, text: str) -> str:
        """将英文文本翻译为中文；失败或不可用时返回原文。"""
        text = (text or "").strip()
        if not text:
            return text
        if not self.available:
            return text
        if text in self._cache:
            return self._cache[text]
        try:
            result = self._call(text)
        except Exception:
            return text
        if result:
            self._cache[text] = result
            if len(self._cache) > self._cache_size:
                self._cache.pop(next(iter(self._cache)))
        return result or text

    def _call(self, text: str) -> str:
        payload = {
            "model": self.MODEL,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "你是一个专业的翻译助手。请把用户提供的英文文本翻译成简洁、通顺的中文。"
                        "只输出翻译结果，不要添加任何解释、引号或多余内容。"
                    ),
                },
                {"role": "user", "content": text},
            ],
            "temperature": 0.2,
            "max_tokens": 300,
        }
        req = urllib.request.Request(
            self.API_URL,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self._api_key}",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return data["choices"][0]["message"]["content"].strip()
