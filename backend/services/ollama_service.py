"""
Ollama service - talks to local Ollama API for text generation.
"""

import httpx

from backend.config import settings


class OllamaService:
    """Simple wrapper around Ollama HTTP API."""

    def __init__(self):
        self.base_url = settings.OLLAMA_BASE_URL
        self.model = settings.OLLAMA_MODEL

    async def check_connection(self) -> dict:
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(f"{self.base_url}/api/tags")
                if response.status_code != 200:
                    return {"connected": False, "model": self.model,
                            "message": "Ollama is not responding correctly"}

                models = [m.get("name", "").split(":")[0]
                          for m in response.json().get("models", [])]
                if not any(self.model in m for m in models):
                    return {"connected": False, "model": self.model,
                            "message": f"Model '{self.model}' not found. Run: ollama pull {self.model}"}

                return {"connected": True, "model": self.model, "message": "Ollama is ready"}

        except httpx.ConnectError:
            return {"connected": False, "model": self.model,
                    "message": "Cannot connect to Ollama. Run: ollama serve"}
        except Exception as e:
            return {"connected": False, "model": self.model, "message": f"Error: {e}"}

    async def generate(self, prompt: str, system: str = "", num_predict: int = None) -> str:
        """Generate text using Ollama chat API with timeout."""
        num_predict = num_predict or settings.OLLAMA_NUM_PREDICT

        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})

        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": 0.3,
                "num_predict": num_predict,
                "num_ctx": 8192,
            },
        }

        timeout = settings.OLLAMA_TIMEOUT_SECONDS
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.post(f"{self.base_url}/api/chat", json=payload)
                response.raise_for_status()
                return response.json().get("message", {}).get("content", "")
        except httpx.ReadTimeout:
            raise TimeoutError(
                f"Ollama took longer than {timeout // 60} minutes. "
                "Try a smaller ZIP or use a faster model (mistral)."
            )


ollama_service = OllamaService()
