"""Bounded structured generation over the local Ollama HTTP API."""

from http.client import HTTPConnection, HTTPException
import json


MODEL = "qwen2.5-coder:1.5b"
MAX_RESPONSE = 128 * 1024


class Ollama:
    def __init__(self, *, port=11434, timeout=60):
        self.port, self.timeout = port, timeout

    def propose(self, messages, schema, cancelled):
        if cancelled.is_set():
            return None
        connection = HTTPConnection("127.0.0.1", self.port, timeout=self.timeout)
        try:
            body = json.dumps({
                "model": MODEL, "messages": messages, "format": schema, "stream": False,
                "options": {"temperature": 0, "num_ctx": 4096, "num_predict": 800},
            }).encode()
            connection.request("POST", "/api/chat", body, {"Content-Type": "application/json"})
            response = connection.getresponse()
            if response.status != 200:
                raise ValueError(f"Ollama returned HTTP {response.status}. Check the service and installed model.")
            raw = response.read(MAX_RESPONSE + 1)
            if len(raw) > MAX_RESPONSE:
                raise ValueError("Ollama response exceeded the size limit")
            payload = json.loads(raw)
            if not payload.get("done") or payload.get("done_reason") == "length":
                raise ValueError("Ollama did not return a complete proposal")
            answer = payload["message"]["content"]
            if not isinstance(answer, str):
                raise ValueError("Ollama did not return proposal text")
            return None if cancelled.is_set() else answer
        except (OSError, HTTPException) as exc:
            raise ValueError(f"Could not reach Ollama at 127.0.0.1:{self.port}: {exc}") from exc
        except (AttributeError, KeyError, TypeError) as exc:
            raise ValueError("Ollama returned an invalid response") from exc
        finally:
            connection.close()
