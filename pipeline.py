
"""Refinra pipeline router and shared verdict-driven orchestration."""
from __future__ import annotations

import os
import re
import traceback
from dataclasses import asdict, is_dataclass, dataclass
from dotenv import load_dotenv

from runstate import AttemptRecord, RunState
from providers.base import ProviderError

load_dotenv()
MODE = os.getenv("REFINRA_MODE", "gemini").strip().lower()
MAX_SOLVER_ATTEMPTS = max(1, min(3, int(os.getenv("REFINRA_MAX_ATTEMPTS", "3"))))


class PipelineExecutionError(RuntimeError):
    """Internal pipeline failure carrying state for server-side diagnostics."""
    def __init__(self, message: str, state: RunState, provider_error: ProviderError | None = None):
        super().__init__(message)
        self.state = state
        self.provider_error = provider_error


def _verification_parts(value):
    if isinstance(value, str):
        match = re.search(r"Verdict:\s*(PASS|FAIL)", value, re.I)
        if not match:
            raise ValueError("Verifier output did not contain a valid PASS/FAIL verdict.")
        confidence_match = re.search(r"Confidence:\s*([0-9.]+)", value, re.I)
        confidence = float(confidence_match.group(1)) if confidence_match else 0.0
        return match.group(1).upper(), confidence, value
    if is_dataclass(value):
        value = asdict(value)
    if isinstance(value, dict):
        verdict = str(value.get("verdict", "")).upper()
        confidence = float(value.get("confidence", 0.0))
        explanation = str(value.get("explanation", "")).strip()
    else:
        verdict = str(getattr(value, "verdict", "")).upper()
        confidence = float(getattr(value, "confidence", 0.0))
        explanation = str(getattr(value, "explanation", "")).strip()
    if verdict not in {"PASS", "FAIL"} or not 0.0 <= confidence <= 1.0 or not explanation:
        raise ValueError("Verifier returned an invalid structured result.")
    text = f"Verdict: {verdict}\nConfidence: {confidence:.2f}\nExplanation: {explanation}"
    return verdict, confidence, text


def run_provider_pipeline(question, *, solver=None, verifier=None, critic=None,
                          finalizer=None, max_attempts=None):
    """Run the provider-independent orchestration. Callables are injectable for tests."""
    if solver is None:
        from providers.gemini_provider import solve as solver
    if verifier is None:
        from providers.groq_provider import verify as verifier
    if critic is None:
        from providers.openrouter_provider import criticize as critic
    if finalizer is None:
        from providers.openrouter_provider import finalize as finalizer

    limit = max_attempts if max_attempts is not None else MAX_SOLVER_ATTEMPTS
    limit = max(1, min(3, int(limit)))
    state = RunState(question=question)
    latest_solver = ""
    latest_verifier = ""
    latest_critique = ""
    feedback = None
    previous_solver_answer = None
    verified = False
    last_verdict = "FAIL"
    last_confidence = 0.0

    for attempt_no in range(1, limit + 1):
        attempt = AttemptRecord(number=attempt_no)
        state.start_stage("solver", attempt_no)
        try:
            latest_solver = solver(
                question, feedback, previous_solver_answer
            )
            if not isinstance(latest_solver, str) or not latest_solver.strip():
                raise ValueError("Solver returned an empty answer.")
            latest_solver = latest_solver.strip()
            attempt.solver_output = latest_solver
            state.complete_stage("solver", latest_solver, attempt_no)

            state.start_stage("verifier", attempt_no)
            verdict_result = verifier(question, latest_solver)
            last_verdict, last_confidence, latest_verifier = _verification_parts(verdict_result)
            attempt.verifier_output = latest_verifier
            attempt.verdict = last_verdict
            attempt.confidence = last_confidence
            state.complete_stage("verifier", latest_verifier, attempt_no)

            if last_verdict == "PASS":
                verified = True
                attempt.status = "passed"
                state.add_attempt(attempt)
                break

            attempt.status = "failed_verification"
            # Critic runs once for every failed attempt; its feedback and the
            # previous Solver answer are passed to the next Solver attempt.
            state.start_stage("critic", attempt_no)
            latest_critique = critic(question, latest_solver, latest_verifier)
            if not isinstance(latest_critique, str) or not latest_critique.strip():
                raise ValueError("Critic returned empty feedback.")
            latest_critique = latest_critique.strip()
            attempt.critic_feedback = latest_critique
            state.complete_stage("critic", latest_critique, attempt_no)
            state.add_attempt(attempt)

            previous_solver_answer = latest_solver
            feedback = latest_critique

        except Exception as exc:
            stage = next((name for name, rec in state.stages.items() if rec.status == "running"), "pipeline")
            safe_message = str(exc) if isinstance(exc, (ValueError, ProviderError)) else "Unexpected provider or pipeline error."
            state.fail_stage(stage, safe_message, attempt_no)
            state.error_detail = traceback.format_exc()
            if isinstance(exc, ProviderError):
                raise PipelineExecutionError(str(exc), state, exc) from exc
            raise PipelineExecutionError("Pipeline stage failed.", state) from exc

    state.final_verified = verified
    if verified and not latest_critique:
        latest_critique = "Verifier returned PASS; no corrective critique was required."
        state.skip_stage("critic", latest_critique)
    elif verified and latest_critique:
        latest_critique = "The latest attempt passed verification. Previous critique addressed: " + latest_critique

    if not verified:
        latest_verifier += (
            f"\nMaximum attempts reached ({limit}). The answer remains UNVERIFIED."
        )

    # A verified Solver answer is returned directly.
    # The Finalizer is only used when all verification attempts fail.
    if verified:
        final_answer = latest_solver
        state.skip_stage(
            "finalizer",
            "Skipped because the Solver answer passed verification."
        )
    else:
        state.start_stage("finalizer")
        try:
            final_answer = finalizer(
                question, latest_solver, latest_verifier, latest_critique, verified
            )
            if not isinstance(final_answer, str) or not final_answer.strip():
                raise ValueError("Finalizer returned an empty answer.")
            final_answer = final_answer.strip()
            final_answer += (
                f"\n\nVERIFICATION STATUS: UNVERIFIED. "
                f"The answer did not pass verification after {limit} attempts."
            )
            state.complete_stage("finalizer", final_answer)
        except Exception as exc:
            state.fail_stage("finalizer", str(exc) if isinstance(exc, ProviderError) else "Finalizer failed.")
            state.error_detail = traceback.format_exc()
            provider_error = exc if isinstance(exc, ProviderError) else None
            raise PipelineExecutionError("Finalizer stage failed.", state, provider_error) from exc

    return state.to_api_response(latest_solver, latest_verifier, latest_critique, final_answer)


# ============================================================
# DETERMINISTIC MOCK PROVIDERS (no network calls)
# ============================================================
def _multiplication(question):
    match = re.fullmatch(r"\s*(-?\d+)\s*\*\s*(-?\d+)\s*", question)
    return (int(match.group(1)), int(match.group(2))) if match else None


def solve(question, scenario="wrong_calculation"):
    numbers = _multiplication(question)
    if not numbers:
        return "I don't know how to solve this question yet."
    a, b = numbers
    answer = a * b
    if scenario == "correct":
        return f"The answer is {answer}."
    if scenario == "wrong_calculation":
        return f"The answer is {answer + 10}."
    if scenario == "incomplete":
        return f"The first number is {a} and the second number is {b}."
    if scenario == "wrong_assumption":
        return f"Assuming the numbers should be added instead, the answer is {a + b}."
    return f"The answer is {answer}."


@dataclass
class MockVerifierResult:
    verdict: str
    confidence: float
    explanation: str


def verify(question, solver_answer):
    numbers = _multiplication(question)
    if not numbers:
        return MockVerifierResult("FAIL", 0.0, "Unable to verify this question in mock mode.")
    correct = numbers[0] * numbers[1]
    match = re.search(r"(?<!\d)-?\d+(?!\d)", solver_answer)
    answer_is_correct = bool(match and int(match.group(0)) == correct)
    if answer_is_correct:
        return MockVerifierResult("PASS", 1.0, f"The answer is correct: {numbers[0]} × {numbers[1]} = {correct}.")
    return MockVerifierResult("FAIL", 1.0, f"The answer is incorrect or incomplete. Correct result: {numbers[0]} × {numbers[1]} = {correct}.")


def criticize(question, solver_answer, verification_text):
    if "Verdict: FAIL" in verification_text:
        return "Recalculate the requested operation and provide the exact numerical result."
    return "NO SIGNIFICANT ISSUES"


def finalize(question, solver_answer, verification_text, critique, verified):
    if verified:
        return solver_answer
    return "The available mock attempt did not produce a verified answer."


def run_mock_pipeline(question, scenario="wrong_calculation"):
    calls = {"attempt": 0}

    def mock_solver(q, feedback, previous_answer):
        calls["attempt"] += 1
        # Simulate a Solver correcting its previous answer after Critic feedback.
        if calls["attempt"] > 1:
            return solve(q, "correct")
        return solve(q, scenario)

    return run_provider_pipeline(
        question,
        solver=mock_solver,
        verifier=verify,
        critic=criticize,
        finalizer=finalize,
        max_attempts=3,
    )


def run_pipeline(question):
    if MODE == "mock":
        return run_mock_pipeline(question)
    if MODE == "gemini":
        return run_provider_pipeline(question)
    raise ValueError("Invalid mode. Set REFINRA_MODE to 'mock' or 'gemini'.")


def run_tests():
    test_cases = [
        ("16*25", "correct", "400"),
        ("17*24", "wrong_calculation", "408"),
        ("100*7", "incomplete", "700"),
        ("12*12", "wrong_assumption", "144"),
        ("25*4", "wrong_calculation", "100"),
    ]
    print("\n==============================\n       RUNNING MOCK TESTS\n==============================")
    for question, scenario, expected in test_cases:
        result = run_mock_pipeline(question, scenario)
        assert expected in result["final"], (question, result)
        assert "Verdict: PASS" in result["verifier"], (question, result)
        assert set(result) == {"solver", "verifier", "critic", "final"}
        assert all(isinstance(value, str) for value in result.values())
        print(f"PASS: {question} ({scenario}) -> {expected}")
    print("ALL MOCK TESTS PASSED")


if __name__ == "__main__" and MODE == "mock":
    run_tests()
