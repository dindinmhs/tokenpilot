"""
TokenPilot — Model abstraction layer.
Wraps Ollama (local) and Fireworks (API) with unified interfaces.
"""

import os
import time
import json
import logging
import requests

logger = logging.getLogger("tokenpilot.models")


class FireworksModel:
    """Client for Fireworks AI API calls."""

    def __init__(self):
        self.api_key = os.environ.get("FIREWORKS_API_KEY", "")
        raw_url = os.environ.get("FIREWORKS_BASE_URL", "https://api.fireworks.ai/inference/v1")
        self.base_url = raw_url.rstrip("/")
        allowed_raw = os.environ.get("ALLOWED_MODELS", "")
        self.allowed_models = [m.strip() for m in allowed_raw.split(",") if m.strip()]
        self.total_tokens_used = 0

        logger.info(f"Fireworks base URL: {self.base_url}")
        logger.info(f"Allowed models: {self.allowed_models}")

    def get_code_model(self):
        """Select the best code-oriented model from allowed list."""
        for model in self.allowed_models:
            if "kimi" in model.lower() or "code" in model.lower():
                return model
        return self.allowed_models[0] if self.allowed_models else None

    def get_general_model(self):
        """Select the best general-purpose model from allowed list."""
        for model in self.allowed_models:
            if "minimax" in model.lower() or "m3" in model.lower():
                return model
        # Fallback: first non-code model
        for model in self.allowed_models:
            if "code" not in model.lower():
                return model
        return self.allowed_models[0] if self.allowed_models else None

    def chat(self, messages, model_type="general", max_tokens=512,
             temperature=0.1, retries=3, reasoning_effort=None):
        """
        Send a chat completion request to Fireworks API.

        Args:
            messages: List of message dicts with role/content.
            model_type: "general" or "code" to select model.
            max_tokens: Maximum tokens in response.
            temperature: Sampling temperature.
            retries: Number of retry attempts.
            reasoning_effort: Optional reasoning effort level for kimi models.

        Returns:
            The assistant's response text.
        """
        model = self.get_code_model() if model_type == "code" else self.get_general_model()
        if not model:
            raise ValueError(f"No allowed model found for type: {model_type}")

        url = f"{self.base_url}/chat/completions"

        payload = {
            "model": model,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "top_k": 40,
            "presence_penalty": 0,
            "frequency_penalty": 0,
            "context_length_exceeded_behavior": "truncate",
        }

        # Add reasoning_effort for kimi models
        if "kimi" in model.lower() and reasoning_effort:
            payload["reasoning_effort"] = reasoning_effort

        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
        }

        last_error = None
        for attempt in range(retries):
            try:
                logger.info(f"API call → {model} (attempt {attempt + 1}, max_tokens={max_tokens})")
                response = requests.post(url, headers=headers, json=payload, timeout=120)
                response.raise_for_status()
                data = response.json()

                # Track token usage
                usage = data.get("usage", {})
                tokens = usage.get("total_tokens", 0)
                self.total_tokens_used += tokens
                logger.info(f"API response OK — {tokens} tokens (total: {self.total_tokens_used})")

                return data["choices"][0]["message"]["content"]

            except requests.exceptions.HTTPError as e:
                last_error = e
                status = e.response.status_code if e.response else 0
                logger.warning(f"API HTTP error {status}: {e}")
                if status == 429:  # Rate limited
                    time.sleep(2 ** (attempt + 1))
                elif status >= 500:  # Server error
                    time.sleep(2 ** attempt)
                else:
                    raise
            except requests.exceptions.Timeout:
                last_error = TimeoutError("API request timed out")
                logger.warning(f"API timeout on attempt {attempt + 1}")
                time.sleep(2 ** attempt)
            except Exception as e:
                last_error = e
                logger.warning(f"API error: {e}")
                if attempt < retries - 1:
                    time.sleep(2 ** attempt)
                else:
                    raise

        raise last_error or RuntimeError("All API retries exhausted")


class OllamaModel:
    """Client for local Ollama model inference."""

    def __init__(self, model_name=None):
        self.model_name = model_name or os.environ.get("OLLAMA_MODEL", "qwen2.5:3b")
        self.base_url = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/")
        self.available = False
        self._check_available()

    def _check_available(self):
        """Check if Ollama server is running and responsive."""
        try:
            resp = requests.get(f"{self.base_url}/api/tags", timeout=5)
            self.available = resp.status_code == 200
            if self.available:
                logger.info(f"Ollama available at {self.base_url} with model {self.model_name}")
            else:
                logger.warning(f"Ollama responded with status {resp.status_code}")
        except Exception as e:
            self.available = False
            logger.warning(f"Ollama not available: {e}")

    def chat(self, messages, max_tokens=512, temperature=0.1):
        """
        Send a chat request to the local Ollama model.

        Args:
            messages: List of message dicts with role/content.
            max_tokens: Maximum tokens in response.
            temperature: Sampling temperature.

        Returns:
            The assistant's response text.

        Raises:
            RuntimeError: If Ollama is not available.
        """
        if not self.available:
            raise RuntimeError("Ollama is not available")

        url = f"{self.base_url}/api/chat"
        payload = {
            "model": self.model_name,
            "messages": messages,
            "stream": False,
            "options": {
                "num_predict": max_tokens,
                "temperature": temperature,
            },
        }

        logger.info(f"Local call → {self.model_name} (max_tokens={max_tokens})")
        response = requests.post(url, json=payload, timeout=180)
        response.raise_for_status()
        data = response.json()
        content = data.get("message", {}).get("content", "")
        logger.info(f"Local response OK — {len(content)} chars")
        return content
