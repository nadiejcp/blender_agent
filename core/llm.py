"""
LLM Provider Abstraction Layer for OpenAI, Anthropic, and Ollama/Local models.
"""

from abc import ABC, abstractmethod
import json
import os
import requests
from typing import List, Dict, Any, Optional

try:
    from openai import OpenAI
except ImportError:
    OpenAI = None

class LLMProvider(ABC):
    @abstractmethod
    def chat(self, messages: List[Dict[str, str]], temperature: float = 0.2) -> str:
        """Send chat messages to the model and return the textual response."""
        pass


class OpenAIProvider(LLMProvider):
    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None, model: str = "gpt-4o"):
        if OpenAI is None:
            raise ImportError("openai package is not installed. Install via pip install openai")
        api_key = api_key or os.getenv("OPENAI_API_KEY") or "dummy_key"
        self.client = OpenAI(api_key=api_key, base_url=base_url)
        self.model = model

    def chat(self, messages: List[Dict[str, str]], temperature: float = 0.2) -> str:
        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=temperature
        )
        return response.choices[0].message.content or ""


class OllamaProvider(LLMProvider):
    def __init__(self, model: str = "qwen2.5-coder", base_url: str = "http://localhost:11434", timeout: int = 60):
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def chat(self, messages: List[Dict[str, str]], temperature: float = 0.2) -> str:
        # Check if using OpenAI-compatible endpoint or native Ollama API
        url = f"{self.base_url}/api/chat"
        payload = {
            "model": self.model,
            "messages": messages,
            "options": {"temperature": temperature},
            "stream": False
        }
        try:
            resp = requests.post(url, json=payload, timeout=self.timeout)
            if resp.status_code == 200:
                data = resp.json()
                return data.get("message", {}).get("content", "")
        except Exception:
            pass

        # Fallback to /v1/chat/completions (OpenAI compatible endpoint)
        url_v1 = f"{self.base_url}/v1/chat/completions" if not self.base_url.endswith("/v1") else f"{self.base_url}/chat/completions"
        payload_v1 = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature
        }
        resp = requests.post(url_v1, json=payload_v1, timeout=self.timeout)
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"]


class AnthropicProvider(LLMProvider):
    def __init__(self, api_key: Optional[str] = None, model: str = "claude-3-5-sonnet-20241022"):
        self.api_key = api_key or os.getenv("ANTHROPIC_API_KEY")
        self.model = model

    def chat(self, messages: List[Dict[str, str]], temperature: float = 0.2) -> str:
        url = "https://api.anthropic.com/v1/messages"
        headers = {
            "x-api-key": self.api_key or "",
            "anthropic-version": "2023-06-01",
            "content-type": "application/json"
        }
        system_msg = ""
        formatted_msgs = []
        for m in messages:
            if m["role"] == "system":
                system_msg = m["content"]
            else:
                formatted_msgs.append(m)

        payload = {
            "model": self.model,
            "messages": formatted_msgs,
            "max_tokens": 4096,
            "temperature": temperature
        }
        if system_msg:
            payload["system"] = system_msg

        resp = requests.post(url, headers=headers, json=payload, timeout=60)
        resp.raise_for_status()
        return resp.json()["content"][0]["text"]


def get_llm_provider(config: Dict[str, Any]) -> LLMProvider:
    provider_type = config.get("provider", "ollama").lower()
    model = config.get("model", "qwen2.5-coder")
    base_url = config.get("base_url")
    api_key = config.get("api_key")
    timeout = config.get("timeout", 60)

    if provider_type == "openai":
        return OpenAIProvider(api_key=api_key, base_url=base_url, model=model)
    elif provider_type == "anthropic":
        return AnthropicProvider(api_key=api_key, model=model)
    else:
        return OllamaProvider(model=model, base_url=base_url or "http://localhost:11434", timeout=timeout)
