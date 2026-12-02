import unittest

from pipeline import run_provider_pipeline, PipelineExecutionError, run_mock_pipeline
from runstate import RunState, AttemptRecord


class OrchestrationTests(unittest.TestCase):
    def test_pass_stops_after_first_attempt(self):
        calls = {"solver": 0, "critic": 0}
        def solver(q, feedback):
            calls["solver"] += 1
            return "42"
        def verifier(q, answer):
            return {"verdict": "PASS", "confidence": 0.99, "explanation": "Correct."}
        def critic(*args):
            calls["critic"] += 1
            return "Should not be called."
        result = run_provider_pipeline(
            "Meaning?", solver=solver, verifier=verifier, critic=critic,
            finalizer=lambda q, s, v, c, ok: s, max_attempts=3,
        )
        self.assertEqual(calls, {"solver": 1, "critic": 0})
        self.assertEqual(set(result), {"solver", "verifier", "critic", "final"})
        self.assertTrue(all(isinstance(value, str) for value in result.values()))
        self.assertIn("Verdict: PASS", result["verifier"])

    def test_fail_feedback_triggers_retry_then_pass(self):
        seen_feedback = []
        def solver(q, feedback):
            seen_feedback.append(feedback)
            return "wrong" if feedback is None else "corrected"
        def verifier(q, answer):
            verdict = "PASS" if answer == "corrected" else "FAIL"
            return {"verdict": verdict, "confidence": 0.9, "explanation": "Checked."}
        result = run_provider_pipeline(
            "Q", solver=solver, verifier=verifier,
            critic=lambda q, s, v: "Recheck the calculation.",
            finalizer=lambda q, s, v, c, ok: s, max_attempts=3,
        )
        self.assertEqual(len(seen_feedback), 2)
        self.assertIsNone(seen_feedback[0])
        self.assertEqual(seen_feedback[1], "Recheck the calculation.")
        self.assertIn("Verdict: PASS", result["verifier"])
        self.assertEqual(result["final"], "corrected")

    def test_maximum_attempts_and_unverified_label(self):
        calls = {"solver": 0, "critic": 0}
        def solver(q, feedback):
            calls["solver"] += 1
            return "still wrong"
        def verifier(q, answer):
            return {"verdict": "FAIL", "confidence": 0.8, "explanation": "Incorrect."}
        def critic(*args):
            calls["critic"] += 1
            return "Try again."
        result = run_provider_pipeline(
            "Q", solver=solver, verifier=verifier, critic=critic,
            finalizer=lambda q, s, v, c, ok: "Cautious answer", max_attempts=3,
        )
        self.assertEqual(calls, {"solver": 3, "critic": 3})
        self.assertIn("Verdict: FAIL", result["verifier"])
        self.assertIn("UNVERIFIED", result["verifier"])
        self.assertIn("UNVERIFIED", result["final"])

    def test_provider_exception_is_not_converted_to_pass(self):
        def broken_solver(q, feedback):
            raise RuntimeError("provider unavailable")
        with self.assertRaises(PipelineExecutionError) as caught:
            run_provider_pipeline(
                "Q", solver=broken_solver,
                verifier=lambda *a: {"verdict": "PASS", "confidence": 1, "explanation": "x"},
                critic=lambda *a: "x", finalizer=lambda *a: "x",
            )
        self.assertEqual(caught.exception.state.stages["solver"].status, "failed")
        self.assertIsNone(caught.exception.state.final_verified)

    def test_runstate_serialization_hides_internal_diagnostics_by_default(self):
        state = RunState(question="private question")
        state.error_detail = "traceback secret detail"
        state.start_stage("solver", 1)
        state.fail_stage("solver", "safe error", 1)
        state.add_attempt(AttemptRecord(number=1, status="error"))
        public = state.to_dict()
        self.assertNotIn("question", public)
        self.assertNotIn("error_detail", public)
        self.assertEqual(state.to_dict(include_internal=True)["error_detail"], "traceback secret detail")

    def test_mock_pipeline_retries_and_preserves_four_string_contract(self):
        result = run_mock_pipeline("17*24", "wrong_calculation")
        self.assertEqual(set(result), {"solver", "verifier", "critic", "final"})
        self.assertTrue(all(isinstance(value, str) for value in result.values()))
        self.assertIn("408", result["final"])
        self.assertIn("Verdict: PASS", result["verifier"])


if __name__ == "__main__":
    unittest.main()
