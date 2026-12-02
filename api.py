from fastapi import FastAPI
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from pipeline import run_pipeline, PipelineExecutionError

MAX_QUESTION_LENGTH = 10_000

app = FastAPI(
    title="Refinra",
    description=(
        "Refinra - multi-agent AI answer verification system. "
        "Four-stage pipeline: Solver, Verifier, Critic, Finalizer."
    ),
    version="1.1.0",
)


class QuestionRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=MAX_QUESTION_LENGTH)


app.mount("/app", StaticFiles(directory="frontend", html=True), name="frontend")


@app.get("/")
def home():
    return {"message": "Refinra backend is running.", "frontend": "/app"}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/verify")
def verify_question(request: QuestionRequest):
    question = request.question.strip()
    if not question:
        return JSONResponse(
            status_code=400,
            content={"error": "invalid_question", "detail": "Question cannot be empty."},
        )
    try:
        result = run_pipeline(question)
        # Guard the frontend's stable four-string response contract.
        expected = {"solver", "verifier", "critic", "final"}
        if set(result) != expected or not all(isinstance(v, str) for v in result.values()):
            raise RuntimeError("Pipeline returned an invalid public response shape.")
        return result
    except PipelineExecutionError as exc:
        provider_error = exc.provider_error
        if provider_error and provider_error.status_code == 429:
            return JSONResponse(
                status_code=429,
                content={
                    "error": "provider_rate_limit_exceeded",
                    "detail": "A configured AI provider is rate-limited or out of quota. Try again later.",
                },
            )
        status = provider_error.status_code if provider_error and provider_error.status_code in (401, 402, 403, 408, 429) else 502
        return JSONResponse(
            status_code=status,
            content={
                "error": "verification_failed",
                "detail": "Refinra could not complete one of its AI stages. Check provider configuration and try again.",
            },
        )
    except Exception:
        return JSONResponse(
            status_code=500,
            content={"error": "verification_failed", "detail": "Refinra could not complete the verification pipeline."},
        )
