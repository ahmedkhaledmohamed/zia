"""
Open-source model provider integration.

Supports:
- Hugging Face Inference API (serverless)
- Hugging Face Inference Endpoints (dedicated)
- Self-hosted Text Generation Inference (TGI/vLLM)
- Together AI

Select provider via OSS_MODEL_PROVIDER env var.
"""

import os
import requests
from typing import Any, Optional


class OSSModelError(Exception):
    """Raised when OSS model provider encounters an error."""
    pass


def _auth_header(token: Optional[str]) -> dict[str, str]:
    """Create authorization header if token provided."""
    return {"Authorization": f"Bearer {token}"} if token else {}


class OSSClient:
    """Unified client for open-source model providers."""

    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize OSS client.

        Args:
            api_key: API key/token (used for HF and Together)
        """
        self.api_key = api_key
        self.provider = os.getenv("OSS_MODEL_PROVIDER", "hf_api").lower().strip()

    async def generate(
        self,
        model: str,
        system: Optional[str],
        prompt: str,
        max_tokens: int,
        temperature: float
    ) -> dict[str, Any]:
        """
        Generate text using configured OSS provider.

        Args:
            model: Model identifier (may be overridden by env vars)
            system: System prompt
            prompt: User prompt
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature

        Returns:
            Dict with keys: provider, model, output_text, usage
        """
        # Format full prompt with system message
        full_prompt = f"{system}\n\nUser: {prompt}\nAssistant:" if system else f"User: {prompt}\nAssistant:"

        output_text = ""

        # Route to appropriate provider
        if self.provider == "hf_api":
            output_text = self._generate_hf_api(full_prompt, max_tokens, temperature)
        elif self.provider == "hf_endpoint":
            output_text = self._generate_hf_endpoint(full_prompt, max_tokens, temperature)
        elif self.provider == "tgi":
            output_text = self._generate_tgi(full_prompt, max_tokens, temperature)
        elif self.provider == "together":
            output_text = self._generate_together(system or "", prompt, max_tokens, temperature)
        else:
            raise OSSModelError(f"Unknown OSS_MODEL_PROVIDER: {self.provider}")

        # Return in same format as other providers
        return {
            "provider": f"oss_{self.provider}",
            "model": model,
            "output_text": output_text,
            "usage": {
                "prompt_tokens": None,  # OSS providers often don't return usage
                "completion_tokens": None,
                "total_tokens": None
            }
        }

    def _generate_hf_api(self, prompt: str, max_tokens: int, temperature: float) -> str:
        """Generate text using Hugging Face Inference API."""
        token = self.api_key or os.getenv("HF_API_TOKEN")
        model = os.getenv("HF_TEXT_MODEL")

        if not (token and model):
            raise OSSModelError("HF_API_TOKEN or HF_TEXT_MODEL missing")

        url = f"https://api-inference.huggingface.co/models/{model}"
        payload = {
            "inputs": prompt,
            "parameters": {
                "max_new_tokens": max_tokens,
                "temperature": temperature,
                "return_full_text": False
            }
        }

        r = requests.post(url, headers=_auth_header(token), json=payload, timeout=90)
        r.raise_for_status()
        data = r.json()

        # Handle various HF API response formats
        if isinstance(data, list) and len(data) > 0:
            if isinstance(data[0], dict) and "generated_text" in data[0]:
                return data[0]["generated_text"]
        if isinstance(data, dict) and "generated_text" in data:
            return data["generated_text"]

        return str(data)

    def _generate_hf_endpoint(self, prompt: str, max_tokens: int, temperature: float) -> str:
        """Generate text using Hugging Face Inference Endpoint."""
        token = self.api_key or os.getenv("HF_API_TOKEN")
        endpoint = os.getenv("HF_ENDPOINT_URL")

        if not (token and endpoint):
            raise OSSModelError("HF_ENDPOINT_URL or HF_API_TOKEN missing")

        payload = {
            "inputs": prompt,
            "parameters": {
                "max_new_tokens": max_tokens,
                "temperature": temperature,
                "return_full_text": False
            }
        }

        r = requests.post(endpoint, headers=_auth_header(token), json=payload, timeout=90)
        r.raise_for_status()
        data = r.json()

        if isinstance(data, dict) and "generated_text" in data:
            return data["generated_text"]
        if isinstance(data, str):
            return data

        return str(data)

    def _generate_tgi(self, prompt: str, max_tokens: int, temperature: float) -> str:
        """Generate text using self-hosted TGI/vLLM."""
        base_url = os.getenv("TGI_BASE_URL")

        if not base_url:
            raise OSSModelError("TGI_BASE_URL missing")

        payload = {
            "inputs": prompt,
            "parameters": {
                "max_new_tokens": max_tokens,
                "temperature": temperature,
                "stop": ["</s>", "User:"]
            }
        }

        r = requests.post(f"{base_url}/generate", json=payload, timeout=90)
        r.raise_for_status()
        data = r.json()

        # Handle TGI response formats
        if isinstance(data, dict):
            if "generated_text" in data:
                return data["generated_text"]
            if "outputs" in data and data["outputs"]:
                return data["outputs"][0].get("generated_text", str(data))

        return str(data)

    def _generate_together(self, system: str, prompt: str, max_tokens: int, temperature: float) -> str:
        """Generate text using Together AI."""
        key = self.api_key or os.getenv("TOGETHER_API_KEY")
        model = os.getenv("TOGETHER_MODEL")

        if not (key and model):
            raise OSSModelError("TOGETHER_API_KEY or TOGETHER_MODEL missing")

        url = "https://api.together.xyz/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json"
        }

        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})

        payload = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": False
        }

        r = requests.post(url, headers=headers, json=payload, timeout=90)
        r.raise_for_status()
        data = r.json()

        return data["choices"][0]["message"]["content"]

    async def embed(self, model: str, texts: list[str]) -> list[list[float]]:
        """
        Generate embeddings using OSS provider.

        Currently supports HF Inference API for embeddings.
        """
        provider = os.getenv("EMBEDDING_PROVIDER", "openai")

        if provider != "hf_api":
            raise OSSModelError(f"OSS embeddings not configured (EMBEDDING_PROVIDER={provider})")

        token = self.api_key or os.getenv("HF_API_TOKEN")
        embedding_model = os.getenv("EMBEDDING_MODEL", "intfloat/e5-large-v2")

        if not token:
            raise OSSModelError("HF_API_TOKEN missing for embeddings")

        url = f"https://api-inference.huggingface.co/pipeline/feature-extraction/{embedding_model}"
        headers = _auth_header(token)

        embeddings = []
        for text in texts:
            r = requests.post(url, headers=headers, json={"inputs": text}, timeout=60)
            r.raise_for_status()
            data = r.json()

            # Handle various response formats
            if isinstance(data, list) and len(data) > 0:
                # Response might be nested list
                embedding = data[0] if isinstance(data[0], list) else data
                embeddings.append(embedding)
            else:
                raise OSSModelError(f"Unexpected HF embeddings response: {data}")

        return embeddings
