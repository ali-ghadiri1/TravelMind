"""Small AvalAI chat adapter. No implicit retries or endpoint overrides."""
import json
from urllib.error import HTTPError
from urllib.request import HTTPRedirectHandler, Request, build_opener

ENDPOINT = "https://api.avalai.ir/v1/chat/completions"
DEFAULT_MODEL = "gpt-4.1-mini"


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


class AvalAI:
    def __init__(self, key, model=DEFAULT_MODEL):
        if not key.strip() or not key.isascii() or not key.isprintable():
            raise ValueError("Invalid API key.")
        self.key = key.strip()
        self.model = model
        self.http = build_opener(NoRedirect)

    def __call__(self, messages, tools):
        body = dict(model=self.model, messages=messages, tools=tools, max_tokens=800)
        request = Request(ENDPOINT, json.dumps(body).encode(), headers={
            "Content-Type": "application/json", "Authorization": "Bearer " + self.key})
        try:
            with self.http.open(request, timeout=45) as response:
                data = json.load(response)
            choice = data["choices"][0]
            if choice.get("finish_reason") in ("error", "length", "content_filter"):
                raise RuntimeError("Model output was incomplete.")
            message = choice["message"]
            if not isinstance(message, dict):
                raise ValueError
            return message
        except HTTPError as exc:
            tip = {401: "Check API key.", 402: "Check API credit.",
                   403: "Check model access.", 429: "Try again later.",
                   400: "Check model and tool support."}
            raise RuntimeError(f"AvalAI HTTP {exc.code} — {tip.get(exc.code, 'Service error')}") from None
        except OSError:
            raise RuntimeError("Cannot connect to AvalAI. Check network.") from None
        except (ValueError, KeyError, IndexError, TypeError, AttributeError):
            raise RuntimeError("Invalid AvalAI response.") from None
