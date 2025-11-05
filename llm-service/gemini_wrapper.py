# llm-service/gemini_wrapper.py
import os
import google.generativeai as genai
from tenacity import retry, wait_exponential, stop_after_attempt, retry_if_exception_type
import logging
from typing import Dict, Any

API_KEY = os.getenv("GOOGLE_API_KEY")
if not API_KEY:
    raise RuntimeError("Please set GOOGLE_API_KEY environment variable")
genai.configure(api_key=API_KEY)

LOGGER = logging.getLogger("gemini_wrapper")
LOGGER.setLevel(logging.INFO)

@retry(wait=wait_exponential(multiplier=1, min=1, max=10), stop=stop_after_attempt(3),
       retry=retry_if_exception_type(Exception))
def generate_from_gemini(prompt: str, max_tokens: int = 512, temperature: float = 0.0, model="gemini-1.5-flash") -> Dict[str, Any]:
    """
    Basic wrapper. Retries on failure. Returns text and metadata.
    """
    LOGGER.info("Calling Gemini model=%s", model)
    resp = genai.generate(
        model=model,
        prompt=prompt,
        temperature=temperature,
        max_output_tokens=max_tokens
    )
    # Note: adjust parsing depending on the SDK response structure (SDKs change)
    content = None
    # modern SDK returns resp.candidates[0].content or resp.text depending on version
    if hasattr(resp, "candidates") and len(resp.candidates) > 0:
        content = resp.candidates[0].content
    elif hasattr(resp, "output"):
        content = resp.output[0].content if hasattr(resp.output, "__len__") else str(resp.output)
    else:
        content = str(resp)
    return {"text": content, "raw": resp}


