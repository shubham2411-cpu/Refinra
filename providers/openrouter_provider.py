import os
import httpx
from dotenv import load_dotenv
from .base import ProviderError, extract_text_response

load_dotenv()
API_URL = "https://openrouter.ai/api/v1/chat/completions"


def _chat(model_env: str, default_model: str, system: str, user: str) -> str:
    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        raise ProviderError("OpenRouter", "OPENROUTER_API_KEY is not configured.")
    model = os.getenv(model_env, default_model)
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "HTTP-Referer": os.getenv("OPENROUTER_SITE_URL", "http://localhost"),
        "X-Title": os.getenv("OPENROUTER_APP_NAME", "Refinra"),
    }
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "temperature": 0.2,
    }
    try:
        with httpx.Client(timeout=httpx.Timeout(60.0, connect=15.0)) as client:
            response = client.post(API_URL, headers=headers, json=payload)
        if response.status_code >= 400:
            # Do not include response bodies; they can contain provider diagnostics.
            raise ProviderError("OpenRouter", f"OpenRouter returned HTTP {response.status_code}.", response.status_code)
        return extract_text_response(response.json(), "OpenRouter")
    except ProviderError:
        raise
    except httpx.TimeoutException as exc:
        raise ProviderError("OpenRouter", "OpenRouter request timed out.") from exc
    except httpx.HTTPError as exc:
        raise ProviderError("OpenRouter", "OpenRouter network request failed.") from exc
    except ValueError as exc:
        raise ProviderError("OpenRouter", "OpenRouter returned invalid response data.") from exc


def criticize(question: str, solver_answer: str, verification_text: str) -> str:
    return _chat(
        "OPENROUTER_CRITIC_MODEL",
        "nvidia/nemotron-3-ultra-550b-a55b:free",
        "You are Refinra's Critic. Identify concrete reasoning errors, unsupported "
        "assumptions, omissions, or weaknesses. Give actionable feedback for a revised "
        "Solver attempt. Do not claim certainty without evidence.",
        f"Question:\n{question}\n\nSolver answer:\n{solver_answer}\n\n"
        f"Verifier assessment:\n{verification_text}\n\nProvide concise actionable critique.",
    )


def finalize(question: str, solver_answer: str, verification_text: str,
             critique: str, verified: bool) -> str:
    status_instruction = (
        "The latest answer passed verification. Produce a clear final answer."
        if verified else
        "The answer did NOT pass verification after the retry limit. Do not imply it is "
        "verified or certain. Give the most useful cautious answer possible and clearly "
        "state unresolved uncertainty if appropriate."
    )
    return _chat(
        "OPENROUTER_FINALIZER_MODEL",
        "nvidia/nemotron-3-ultra-550b-a55b:free",
        "You are Refinra's Finalizer. Synthesize the available work, correct identified "
        "errors, and answer the user's original question directly. Never fabricate a PASS.",
        f"{status_instruction}\n\nQuestion:\n{question}\n\nSolver answer:\n{solver_answer}\n\n"
        f"Verifier assessment:\n{verification_text}\n\nCritic analysis:\n{critique}\n\n"
        "Return the final answer only.",
    )
