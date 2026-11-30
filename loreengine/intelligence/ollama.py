"""Bounded structured generation over the local Ollama HTTP API."""

from http.client import HTTPConnection, HTTPException
import json


MODEL = "qwen2.5-coder:1.5b"
MAX_RESPONSE = 128 * 1024
KEEP_ALIVE = "2m"
CONTEXT_SIZE = 4096


class Ollama:
    def __init__(self, *, port=11434, timeout=300):
        self.port, self.timeout = port, timeout

    def warm(self):
        payload = self._post("/api/generate", {
            "model": MODEL, "stream": False, "keep_alive": KEEP_ALIVE,
            "options": {"num_ctx": CONTEXT_SIZE},
        })
        if payload.get("done") is not True:
            raise ValueError("Ollama did not confirm the model is ready")

    def propose(self, messages, schema, cancelled):
        if cancelled.is_set():
            return None
        payload = self._post("/api/chat", {
            "model": MODEL, "messages": messages, "format": schema, "stream": False,
            "keep_alive": KEEP_ALIVE,
            "options": {"temperature": 0, "num_ctx": CONTEXT_SIZE, "num_predict": 800},
        })
        if not payload.get("done") or payload.get("done_reason") == "length":
            raise ValueError("Ollama did not return a complete proposal")
        message = payload.get("message")
        answer = message.get("content") if isinstance(message, dict) else None
        if not isinstance(answer, str):
            raise ValueError("Ollama did not return proposal text")
        return None if cancelled.is_set() else answer

    def _post(self, path, fields):
        connection = HTTPConnection("127.0.0.1", self.port, timeout=min(4, self.timeout))
        try:
            connection.connect()
            connection.sock.settimeout(self.timeout)
            connection.request("POST", path, json.dumps(fields).encode(), {"Content-Type": "application/json"})
            response = connection.getresponse()
            if response.status != 200:
                raise ValueError(f"Ollama returned HTTP {response.status}. Check the service and installed model.")
            raw = response.read(MAX_RESPONSE + 1)
            if len(raw) > MAX_RESPONSE:
                raise ValueError("Ollama response exceeded the size limit")
            payload = json.loads(raw)
            if not isinstance(payload, dict):
                raise ValueError("Ollama returned an invalid response")
            return payload
        except TimeoutError as exc:
            raise ValueError(f"Ollama timed out after {self.timeout:g} seconds waiting for {MODEL}.") from exc
        except (OSError, HTTPException) as exc:
            raise ValueError(f"Could not reach Ollama at 127.0.0.1:{self.port}: {exc}") from exc
        finally:
            connection.close()
