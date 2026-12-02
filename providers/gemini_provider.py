
import os
from dotenv import load_dotenv
from .base import ProviderError

load_dotenv()


def solve(
    question: str,
    feedback: str | None = None,
    previous_answer: str | None = None
) -> str:
    """Gemini remains the Solver; import lazily so mock/tests need no API call."""
    try:
        from google import genai
        from google.genai import types

        model = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")

        client = genai.Client(
            http_options=types.HttpOptions(
                timeout=30000,
                retry_options=types.HttpRetryOptions(
                    attempts=1,
                    initial_delay=2.0,
                    max_delay=8.0,
                    http_status_codes=[408, 500, 502, 503, 504],
                )
            )
        )

        retry_context = ""

        if previous_answer:
            retry_context += (
                f"\n\nYour previous answer was:\n{previous_answer}\n"
                "Review this answer carefully. Do not simply repeat it."
            )

        if feedback:
            retry_context += (
                f"\n\nFeedback from the previous verification attempt:\n{feedback}\n"
                "Use this feedback to identify and correct the problems."
            )

        prompt = f"""You are the Solver in Refinra, an answer verification system.
Solve the user's question carefully. Show a clear, concise derivation where useful.
Check calculations, assumptions, units, and important details.
{retry_context}

User question:
{question}

Provide a complete answer."""

        response = client.models.generate_content(
            model=model,
            contents=prompt
        )

        answer = response.text

        if not answer or not answer.strip():
            raise ProviderError(
                "Gemini",
                "Gemini returned an empty Solver response."
            )

        return answer.strip()

    except ProviderError:
        raise

    except Exception as exc:
        status = getattr(exc, "status_code", None)
        code = getattr(exc, "code", None)

        detail = str(exc)
        api_key = os.getenv("GEMINI_API_KEY")

        if api_key:
            detail = detail.replace(api_key, "[REDACTED]")

        print("\n--- GEMINI DEBUG ---")
        print("Error type:", type(exc).__name__)
        print("Status:", status)
        print("Code:", code)
        print("Details:", detail)
        print("--- END DEBUG ---\n")

        message = (
            "Gemini request failed. Check provider availability, quota, and configuration."
        )

        raise ProviderError(
            "Gemini",
            message,
            status_code=status
        ) from exc