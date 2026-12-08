"""Run a quantized Gemma model through a local Ollama server."""
import json
import sys
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

MODEL = "hf.co/axteam/gemma-4-E2B-it-GGUF:Q4_K_M"
PROMPT = (
    "Convert the following natural language to python: "
    "How are the alignment characters mapped to left, right, and center alignment?"
)


def main():
    payload = {
        "model": MODEL,
        "messages": [{"role": "user", "content": PROMPT}],
        "stream": False,
        "options": {"num_predict": 256, "num_ctx": 2048},
    }
    request = Request(
        "http://127.0.0.1:11434/api/chat",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    try:
        with urlopen(request, timeout=600) as response:
            result = json.load(response)
    except HTTPError as error:
        try:
            message = json.loads(error.read().decode("utf-8")).get("error", str(error))
        except (ValueError, UnicodeDecodeError):
            message = str(error)
        print(f"Ollama error: {message}", file=sys.stderr)
        if error.code == 404:
            print(f"Download the model first: ollama pull {MODEL}", file=sys.stderr)
        return 1
    except URLError as error:
        print(f"Cannot connect to Ollama: {error.reason}", file=sys.stderr)
        print("Start Ollama, then run this script again.", file=sys.stderr)
        return 1

    content = result.get("message", {}).get("content", "")
    if not content:
        print("Ollama returned no text in its response.", file=sys.stderr)
        return 1
    print(content)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
