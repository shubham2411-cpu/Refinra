import os
from dotenv import load_dotenv
from .base import ProviderError

load_dotenv()


def verify(question: str, solver_answer: str):
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise ProviderError("Groq", "GROQ_API_KEY is not configured.")
    try:
        from groq import Groq
        from gemini_pipeline import _parse_verifier_output

        client = Groq(api_key=api_key, timeout=45.0, max_retries=1)
        model = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
        response = client.chat.completions.create(
            model=model,
            temperature=0,
            messages=[
                {"role": "system", "content": (
                    "You are Refinra's independent Verifier. Check the answer against "
                    "the question. Return ONLY a JSON object with exactly three keys: "
                    '"verdict" (PASS or FAIL), "confidence" (number 0 to 1), '
                    '"explanation" (one concise sentence). PASS only when the answer '
                    "is correct and sufficiently complete."
                )},
                {"role": "user", "content": f"Question:\n{question}\n\nSolver answer:\n{solver_answer}"},
            ],
        )
        content = response.choices[0].message.content
        return _parse_verifier_output(content)
    except ProviderError:
        raise
    except Exception as exc:
        status = getattr(exc, "status_code", None)
        raise ProviderError("Groq", "Groq verification request failed.", status) from exc
