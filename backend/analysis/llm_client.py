"""
PROFINT — Shared LLM Client
Provides a generate_content wrapper with automatic model fallback.
Tries models in order until one succeeds.
"""

import asyncio
import json
import os
from functools import partial
from google import genai
from google.genai import types

# Model fallback chain: try each in order
MODEL_CHAIN = [
    "gemini-3.1-pro-preview",
    "gemini-3-pro-preview",
    "gemini-2.5-flash",
]

# Timeout per model attempt (seconds)
MODEL_TIMEOUT = 60


def _get_client():
    api_key = os.getenv("GEMINI_API_KEY", "")
    if not api_key:
        raise ValueError("GEMINI_API_KEY not set in environment")
    return genai.Client(api_key=api_key)


async def generate_json(
    prompt: str,
    temperature: float = 0.3,
) -> dict:
    """
    Generate JSON content using the model fallback chain.
    Tries each model in MODEL_CHAIN until one succeeds.
    Uses asyncio.to_thread to avoid blocking the event loop.
    Each model attempt has a 60s timeout.

    Returns:
        Parsed JSON dict from the model response.

    Raises:
        RuntimeError if all models fail.
    """
    client = _get_client()
    last_error = None

    for model_name in MODEL_CHAIN:
        try:
            print(f"  [llm] Trying model: {model_name}...", flush=True)

            # Run the synchronous SDK call in a thread pool so it
            # doesn't block FastAPI's event loop (SSE stays alive)
            call = partial(
                client.models.generate_content,
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    temperature=temperature,
                ),
            )
            response = await asyncio.wait_for(
                asyncio.to_thread(call),
                timeout=MODEL_TIMEOUT,
            )

            print(f"  [llm] Model {model_name} responded successfully", flush=True)

            # Parse JSON response
            try:
                return json.loads(response.text)
            except json.JSONDecodeError:
                # Try to extract JSON from response text
                text = response.text
                start = text.find("{")
                end = text.rfind("}") + 1
                if start >= 0 and end > start:
                    return json.loads(text[start:end])
                raise

        except asyncio.TimeoutError:
            last_error = TimeoutError(f"Model {model_name} timed out after {MODEL_TIMEOUT}s")
            print(f"  [llm] Model {model_name} timed out after {MODEL_TIMEOUT}s", flush=True)
            continue

        except Exception as e:
            error_str = str(e)
            last_error = e
            print(f"  [llm] Model {model_name} failed: {error_str[:120]}", flush=True)

            # Only retry on 404 (model not found) or 503 (overloaded)
            if "404" in error_str or "503" in error_str or "UNAVAILABLE" in error_str or "NOT_FOUND" in error_str:
                continue
            else:
                # For other errors (auth, invalid request, etc.), don't retry
                raise

    raise RuntimeError(f"All models failed. Last error: {last_error}")
