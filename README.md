
# Refinra

### A Multi-Provider AI Orchestration, Verification & Refinement System

Refinra is an experimental, learning-focused project that explores how multiple AI providers can be integrated and coordinated within a single workflow to generate, verify, critique, and refine AI-generated answers.

Instead of relying on a single model's response, Refinra uses multiple AI providers in separate roles, each responsible for a specific stage of the process.

The primary goal of this project is to learn and demonstrate **multi-provider AI orchestration**, using answer verification and refinement as a practical application.

## Project Purpose

Refinra was developed to explore how different AI models and providers can work together through a structured orchestration pipeline.

The project focuses on understanding and implementing concepts such as:

- Integrating multiple AI providers through their APIs.
- Assigning specific responsibilities to different AI models.
- Coordinating sequential, multi-stage AI workflows.
- Passing outputs and feedback between different stages.
- Implementing verifier-driven control flow.
- Managing retries based on verification results.
- Handling provider errors, API failures, and rate limits.
- Maintaining execution state across pipeline attempts.
- Testing orchestration logic and failure-handling behaviour.

The project is intended as a practical exploration of AI orchestration rather than a claim that combining multiple models automatically guarantees more accurate answers.

## How It Works

Refinra follows a sequential four-stage pipeline:

1. **Solver (Gemini)** – Generates an initial answer to the user's question.
2. **Verifier (Groq)** – Evaluates the generated answer and determines whether it passes verification.
3. **Critic (OpenRouter)** – Analyzes failed answers and provides feedback for improvement.
4. **Finalizer (OpenRouter)** – Produces the final response based on the verification process.

The workflow is orchestrated by Refinra. These are separate roles within one coordinated pipeline, not independently trained models or fully autonomous agents.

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

## Retry Mechanism

Refinra uses verifier-driven retries to improve an answer when verification fails.

- The Solver gets an initial attempt and can make up to two additional attempts.
- The Verifier evaluates each generated answer.
- If verification passes, the retry loop stops and the pipeline proceeds to finalization.
- If verification fails, the Critic provides feedback that is passed to the Solver during the next attempt.
- If all attempts fail, the answer is marked as `UNVERIFIED`.

Provider errors are handled separately and are not automatically treated as successful verification results.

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

Create a `.env` file using `.env.example` as a template.

Add your API keys for:

- Google Gemini
- Groq
- OpenRouter

Never commit your actual `.env` file.

### 5. Run the Application

```bash
uvicorn api:app --reload
```

The FastAPI application will be available at:

```text
http://127.0.0.1:8000
```

The frontend is available at:

```text
http://127.0.0.1:8000/app/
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
```

The tests use deterministic test cases and do not require live API calls.

They help validate pipeline behaviour, including:

- Pipeline orchestration.
- Verification outcomes.
- Retry behaviour and feedback handling.
- Maximum attempt handling.
- Handling of provider failures.
- Execution-state serialization.

**Note:** Passing automated tests validates specific application behaviours. It does not establish that Refinra produces more accurate answers than a single AI model. That requires a separate evaluation using a suitable question dataset and baseline.

## Configuration

The project uses environment variables to configure API keys, model selection, and orchestration behaviour.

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

## Project Scope and Limitations

Refinra is an experimental prototype developed primarily for learning and demonstrating multi-provider AI orchestration.

- The four stages are separate roles within one orchestrated pipeline, not independently trained AI agents.
- Verification depends on the configured Verifier model and its ability to assess the generated answer.
- A `PASS` verdict does not guarantee that an answer is factually correct.
- Different models may disagree when evaluating an answer.
- API rate limits, provider errors, and service availability can interrupt execution.
- The project is intended for local experimentation and development, not production deployment.

## Security

- Store API keys in a local `.env` file.
- Never commit `.env` or expose API keys publicly.
- Use `.env.example` as a configuration template.
- Keep sensitive credentials out of screenshots, logs, and source control.
