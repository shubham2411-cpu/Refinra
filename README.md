
# Refinra

### A Multi-Provider AI Orchestration, Verification & Refinement System

Refinra is an experimental, learning-focused project that explores how multiple AI providers can be integrated and coordinated within a single workflow to generate, verify, critique, and refine AI-generated answers.

Rather than relying entirely on a single model's response, Refinra assigns separate responsibilities to different AI providers and uses verification results to control the workflow.

The primary goal is to demonstrate **multi-provider AI orchestration** through a practical answer-verification and refinement pipeline.

## Project Purpose

Refinra was built to understand how different AI models can work together through a structured orchestration pipeline.

The project focuses on:

- Integrating multiple AI providers through their APIs.
- Assigning specific responsibilities to different models.
- Coordinating a sequential, multi-stage workflow.
- Passing answers and feedback between stages.
- Using verifier verdicts to control execution.
- Retrying failed attempts within a fixed limit.
- Handling provider errors and API rate limits.
- Maintaining execution state across attempts.
- Testing orchestration logic without live API calls.

Refinra is a practical exploration of orchestration, not a claim that combining multiple models automatically produces more accurate answers.

## How It Works

Refinra uses four roles, but not every role executes on every request.

1. **Solver (Gemini):** Generates an answer to the user's question.
2. **Verifier (Groq):** Evaluates the Solver's answer and returns a PASS or FAIL verdict, along with a confidence score and explanation.
3. **Critic (OpenRouter):** Runs when verification fails. It identifies potential problems and provides feedback for another Solver attempt.
4. **Finalizer (OpenRouter):** Runs only when all Solver attempts fail verification. It produces a cautious final response that is explicitly labelled `UNVERIFIED`.

When the Verifier returns PASS, the Solver's answer is returned directly as the final answer. The Finalizer is skipped, preventing another model from modifying an answer after it has passed verification.

These are separate roles within one coordinated pipeline, not independently trained models or fully autonomous agents.

## Workflow

```text
User Question
     |
     v
   Solver (Gemini) <----------------------+
     |                                   |
     v                                   |
  Verifier (Groq)                        |
     |                                   |
  +--+-----------+                       |
  |              |                       |
PASS           FAIL                      |
  |              |                       |
  |              v                       |
  |        Critic (OpenRouter)            |
  |              |                       |
  |              v                       |
  |       Attempts left?                  |
  |          /       \                   |
  |        Yes         No                |
  |         |           |                |
  |         v           v                |
  |    Retry Solver   Finalizer          |
  |         |        (OpenRouter)        |
  |         |           |                |
  |         +-----------+                |
  |                                     |
  v                                     v
Final Answer                       Final Answer
(verified)                         (UNVERIFIED)
```

On a retry, the Solver receives both its previous answer and the Critic's feedback.

## Retry Mechanism

The Solver receives one initial attempt and up to two retries, allowing a maximum of three attempts per request.

When an answer fails verification:

1. The Critic examines the failed Solver answer.
2. It generates feedback describing what needs improvement.
3. The previous Solver answer and Critic feedback are passed to the next Solver attempt.
4. The Verifier evaluates the revised answer.

If an attempt passes verification, the pipeline stops immediately and returns the Solver's answer.

If all attempts fail, the Finalizer generates a cautious response. This response is labelled `UNVERIFIED` because it has not passed verification.

Provider errors are handled separately. A failed provider call is never treated as a successful verification result.

## Technology Stack

| Component | Technology |
|---|---|
| Solver | Google Gemini |
| Verifier | Groq |
| Critic | OpenRouter |
| Finalizer | OpenRouter |
| Backend | Python |
| API Framework | FastAPI |
| Frontend | HTML, CSS, JavaScript |
| Testing | Python unittest |

## Project Structure

```text
Refinra/
│
├── api.py
├── pipeline.py
├── runstate.py
├── gemini_pipeline.py
│
├── providers/
│   ├── __init__.py
│   ├── base.py
│   ├── gemini_provider.py
│   ├── groq_provider.py
│   └── openrouter_provider.py
│
├── scripts/
│   └── check_gemini.py
│
├── tests/
│   └── test_orchestration.py
│
├── frontend/
│   └── index.html
│
├── docs/
│   └── refinra-preview.png
│
├── .env.example
├── .gitignore
├── requirements.txt
├── LICENSE
└── README.md
```

## Getting Started

### 1. Clone the Repository

```bash
git clone https://github.com/shubham2411-cpu/Refinra.git
cd Refinra
```

### 2. Create a Virtual Environment

```bash
python -m venv venv
```

Activate it on Windows:

```bash
venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create a local `.env` file using `.env.example` as a template.

Add your API keys for:

- Google Gemini
- Groq
- OpenRouter

Never commit your actual `.env` file or expose API keys publicly.

### 5. Run the Application

```bash
uvicorn api:app --reload
```

The API runs at:

```text
http://127.0.0.1:8000
```

The frontend is served at:

```text
http://127.0.0.1:8000/app/
```

To exercise the orchestration pipeline without making live API calls, set the following environment variable:

```env
REFINRA_MODE=mock
```

Mock mode uses deterministic stand-in stages that support simple multiplication questions, such as `17*24`. It is intended to test orchestration behaviour, not to answer arbitrary questions.

## API Endpoints

| Endpoint | Method | Description |
|---|---|---|
| `/` | GET | Root endpoint |
| `/health` | GET | Checks application health |
| `/verify` | POST | Executes the answer-verification pipeline |

The `/verify` endpoint accepts a JSON request containing a `question` field, with a maximum length of 10,000 characters.

Example request:

```json
{
  "question": "What is 17 multiplied by 24?"
}
```

The response contains four string fields:

| Field | Description |
|---|---|
| `solver` | The Solver's answer |
| `verifier` | The verification result |
| `critic` | Critic feedback or a note explaining why critique was unnecessary |
| `final` | The final response |

When verification returns PASS, `final` is identical to `solver`, and `critic` contains a note indicating that no corrective critique was required.

When all attempts fail verification, the Finalizer produces the final response, which is labelled `UNVERIFIED`.

## Testing

Refinra includes automated tests for its orchestration logic.

Run the tests from the project root:

```bash
python -m unittest discover -s tests -v
```

The tests use injected stand-in stages and do not make live API calls.

They check that:

- A PASS stops execution after the first attempt and skips the Critic and Finalizer.
- A FAIL passes the Critic's feedback and the previous Solver answer into the next attempt.
- The maximum attempt limit is respected.
- Exhausted attempts produce an `UNVERIFIED` result.
- Provider failures are never converted into a PASS.
- Run state serialization does not expose internal diagnostics by default.

Passing these tests validates specific application behaviours. It does not establish that Refinra produces more accurate answers than a single AI model.

That would require a separate evaluation using a question dataset and a single-model baseline, which is outside the current project scope.

## Configuration

The project uses environment variables to configure API keys, model selection, and orchestration behaviour.

The `.env.example` file contains the following configuration:

| Variable | Example value |
|---|---|
| `GEMINI_MODEL` | `gemini-3.8-flash` |
| `GROQ_MODEL` | `openai/gpt-oss-120b` |
| `OPENROUTER_CRITIC_MODEL` | `nvidia/nemotron-3-ultra-550b-a55b:free` |
| `OPENROUTER_FINALIZER_MODEL` | `baidu/ernie-5.5-flash-preview:free` |
| `REFINRA_MODE` | `gemini` or `mock` |
| `REFINRA_MAX_ATTEMPTS` | `3` |

The maximum Solver attempt count is capped at three.

Model availability, API access, free-tier limits, and provider configurations may change over time.

## Project Scope and Limitations

Refinra is an experimental prototype built for learning and demonstrating multi-provider AI orchestration. It is intended for local experimentation, not production deployment.

Some important limitations include:

- The four roles are separate responsibilities within one orchestrated pipeline, not independently trained or autonomous agents.
- Verification is only as reliable as the Verifier model. A PASS verdict does not guarantee factual correctness.
- The Verifier is the only verification gate. Once an answer passes, no additional model checks it.
- The Finalizer's output is not re-verified. It only runs after every Solver attempt has failed and is always labelled `UNVERIFIED`.
- Malformed Verifier output causes the request to fail rather than being treated as a valid PASS or FAIL.
- The Solver's answer is passed to the Verifier as plain text without strong isolation. Crafted questions or answers could attempt to influence the verification verdict through prompt injection.
- The frontend progress indicator is an animation, not live backend execution status. It does not report the actual running stage or attempt count.
- API rate limits, provider outages, model availability, and other external failures can interrupt execution.

## Security

- Store API keys in a local `.env` file.
- Never commit `.env` or expose API keys publicly.
- Use `.env.example` as a configuration template.
- Keep sensitive credentials out of screenshots, logs, and source control.
- The `/verify` endpoint does not currently implement authentication or rate limiting. Do not expose the application publicly without appropriate security controls.
