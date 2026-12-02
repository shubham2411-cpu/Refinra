# Refinra

### Multi-Stage AI Verification & Refinement System

Refinra is a multi-stage AI system designed to improve the reliability of AI-generated answers through a structured verification and refinement workflow.

Instead of relying on a single model's response, Refinra uses multiple AI providers in separate roles to solve, verify, critique, and finalize an answer.

## How It Works

Refinra follows a sequential four-stage pipeline:

1. **Solver (Gemini)** – Generates an initial answer to the user's question.
2. **Verifier (Groq)** – Evaluates the answer and determines whether it passes verification.
3. **Critic (OpenRouter)** – Analyzes failed answers and provides feedback for improvement.
4. **Finalizer (OpenRouter)** – Produces the final response based on the verification process.

The workflow is orchestrated by Refinra. These are separate roles in one pipeline, not independently trained models.

## Workflow

```text
User Question
     |
     v
   Solver
   (Gemini)
     |
     v
  Verifier
   (Groq)
     |
     v
  Is the answer valid?
     |
   +---+---+
   |       |
  PASS    FAIL
   |       |
   |       v
   |     Critic
   |   (OpenRouter)
   |       |
   |       v
   |   Feedback to Solver
   |       |
   |       v
   |    Retry
   |       |
   +-------+
     |
     v
  Finalizer
 (OpenRouter)
     |
     v
 Final Answer
```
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
## API Endpoints

Refinra provides the following API endpoints:

| Endpoint | Method | Description |
|---|---|---|
| `/` | GET | Root endpoint |
| `/health` | GET | Checks application health |
| `/verify` | POST | Runs the answer verification pipeline |

## Testing

Refinra includes automated tests for its orchestration logic.

Run the tests from the project root:

```bash
python -m unittest discover -s tests -v

The tests use deterministic test cases and do not require live API calls.

They help validate pipeline behavior, including:

- Pipeline orchestration.
- Verification outcomes.
- Retry behavior.
- Handling of failed verification.

**Note:** Passing automated tests does not establish that Refinra produces more accurate answers than a single AI model. That requires a separate evaluation using a suitable question dataset and baseline.
```
## Configuration

The project uses environment variables to configure API keys and model selection.

The default model configuration is:

| Variable | Default |
|---|---|
| `GEMINI_MODEL` | `gemini-3.8-flash` |
| `GROQ_MODEL` | `openai/gpt-oss-120b` |
| `OPENROUTER_CRITIC_MODEL` | `nvidia/nemotron-3-ultra-550b-a55b:free` |
| `OPENROUTER_FINALIZER_MODEL` | `baidu/ernie-5.5-flash-preview:free` |
| `REFINRA_MODE` | `gemini` |
| `REFINRA_MAX_ATTEMPTS` | `3` |

Model availability, free-tier limits, and API access depend on the respective providers and may change.

## Limitations

- Refinra depends on external AI providers and their API availability.
- API rate limits and provider errors can interrupt execution.
- Verification is performed by AI models and is not a guarantee of factual correctness.
- Different models may disagree when evaluating an answer.
- The project is intended for local experimentation and development, not production deployment.

## Security

- Store API keys in a local `.env` file.
- Never commit `.env` or expose API keys publicly.
- Use `.env.example` as a configuration template.
- Keep sensitive credentials out of screenshots, logs, and source control.
