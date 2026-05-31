import os
import time
import httpx
from typing import Optional


class AIClient:
    PROVIDERS = {
        "openai": {
            "label": "OpenAI",
            "default_base": "https://api.openai.com",
            "models": ["gpt-4o", "gpt-4o-mini", "gpt-4-turbo", "o3-mini"],
        },
        "deepseek": {
            "label": "DeepSeek",
            "default_base": "https://api.deepseek.com",
            "models": ["deepseek-chat", "deepseek-reasoner"],
        },
        "glm": {
            "label": "ZhipuAI GLM",
            "default_base": "https://open.bigmodel.cn/api/paas/v4",
            "models": ["glm-4-plus", "glm-4-flash", "glm-4-air", "glm-4-long"],
        },
        "anthropic": {
            "label": "Anthropic Claude",
            "default_base": "https://api.anthropic.com",
            "models": ["claude-sonnet-4-20250514", "claude-3-5-sonnet-20241022", "claude-3-5-haiku-20241022", "claude-3-opus-20240229"],
        },
        "ollama": {
            "label": "Ollama (Local)",
            "default_base": "http://localhost:11434",
            "models": ["llama3.2", "codellama", "deepseek-r1", "qwen2.5"],
        },
        "openai_compatible": {
            "label": "OpenAI Compatible",
            "default_base": "",
            "models": [],
        },
    }

    def __init__(self, provider: str, api_key: str, model: str,
                 api_base: str = "", temperature: float = 0.1,
                 max_tokens: int = 4096, timeout: int = 120, retry: int = 2):
        if provider not in self.PROVIDERS:
            raise ValueError(f"Unsupported provider: {provider}")
        self.provider = provider
        self.api_key = api_key
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.timeout = timeout
        self.retry = retry

        info = self.PROVIDERS[provider]
        if not api_base:
            api_base = info["default_base"]

        verify = os.getenv("SSL_VERIFY", "true").lower() not in ("false", "0", "no", "off")
        ca_bundle = os.getenv("REQUESTS_CA_BUNDLE") or os.getenv("SSL_CERT_FILE")

        client_kwargs = {"timeout": timeout}
        if not verify:
            client_kwargs["verify"] = False
        elif ca_bundle:
            client_kwargs["verify"] = ca_bundle

        self.client = httpx.Client(**client_kwargs)

        if provider in ("openai", "openai_compatible", "deepseek", "glm"):
            self._endpoint = f"{api_base.rstrip('/')}/v1/chat/completions"
            self._headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
            self._build = self._build_openai
            self._extract = self._extract_openai
        elif provider == "anthropic":
            self._endpoint = f"{api_base.rstrip('/')}/v1/messages"
            self._headers = {"x-api-key": api_key, "Content-Type": "application/json", "anthropic-version": "2023-06-01"}
            self._build = self._build_anthropic
            self._extract = self._extract_anthropic
        elif provider == "ollama":
            self._endpoint = f"{api_base.rstrip('/')}/api/chat"
            self._headers = {"Content-Type": "application/json"}
            self._build = self._build_ollama
            self._extract = self._extract_ollama

    def chat(self, system_prompt: str, user_prompt: str,
             json_mode: bool = False) -> str:
        payload = self._build(system_prompt, user_prompt, json_mode)
        for attempt in range(self.retry + 1):
            try:
                resp = self.client.post(self._endpoint, headers=self._headers, json=payload)
                if resp.status_code == 200:
                    return self._extract(resp.json())
                if resp.status_code == 429:
                    time.sleep(min(2 ** attempt, 30))
                    continue
                if resp.status_code >= 500 and attempt < self.retry:
                    time.sleep(2 ** attempt)
                    continue
                raise RuntimeError(f"AI API error {resp.status_code}: {resp.text[:500]}")
            except httpx.RequestError as e:
                if attempt < self.retry:
                    time.sleep(2 ** attempt)
                    continue
                raise RuntimeError(f"AI API request failed: {e}")
        raise RuntimeError("AI API retries exhausted")

    def _build_openai(self, sys: str, usr: str, json_mode: bool) -> dict:
        p = {"model": self.model, "messages": [
            {"role": "system", "content": sys},
            {"role": "user", "content": usr},
        ], "temperature": self.temperature, "max_tokens": self.max_tokens}
        if json_mode:
            p["response_format"] = {"type": "json_object"}
        return p

    def _build_anthropic(self, sys: str, usr: str, json_mode: bool) -> dict:
        p = {"model": self.model, "system": sys, "messages": [
            {"role": "user", "content": usr},
        ], "temperature": self.temperature, "max_tokens": self.max_tokens}
        return p

    def _build_ollama(self, sys: str, usr: str, json_mode: bool) -> dict:
        return {"model": self.model, "messages": [
            {"role": "system", "content": sys},
            {"role": "user", "content": usr},
        ], "stream": False, "options": {"temperature": self.temperature, "num_predict": self.max_tokens}}

    def _extract_openai(self, data: dict) -> str:
        return data.get("choices", [{}])[0].get("message", {}).get("content", "")

    def _extract_anthropic(self, data: dict) -> str:
        return data.get("content", [{}])[0].get("text", "")

    def _extract_ollama(self, data: dict) -> str:
        return data.get("message", {}).get("content", "")
