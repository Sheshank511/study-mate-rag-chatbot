<<<<<<< HEAD
# StudyMate | Documentation RAG Assistant

StudyMate is an applied AI project that turns PDFs and public website documentation into a searchable knowledge base. It retrieves relevant passages, generates source-referenced answers and declines to answer when evidence is insufficient.
=======
[![StudyMate CI](https://github.com/Sheshank511/study-mate-rag-chatbot/actions/workflows/ci.yml/badge.svg)](https://github.com/Sheshank511/study-mate-rag-chatbot/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.11-blue)
![Docker](https://img.shields.io/badge/Docker-Containerized-2496ED)
![Tests](https://img.shields.io/badge/Tests-18%20Passed-brightgreen)
![Streamlit](https://img.shields.io/badge/Streamlit-App-FF4B4B)

>>>>>>> 4036a16 (Enhance RAG evaluation, Docker support, CI and documentation)

## Docker Deployment

<<<<<<< HEAD
- Ingest a searchable PDF or up to 10 explicit public HTML/plain-text documentation URLs.
- Extract and chunk readable text while preserving source URLs and PDF page numbers.
- Retrieve with a custom BM25 index and Gemini dense embeddings. Weighted reciprocal rank fusion selects the top four unique passages.
- Generate grounded answers using Gemini 3.5 Flash-Lite with a Gemini 3.6 Flash fallback, numbered citations and inspectable evidence.
- Monitor retrieval and generation latency, handle API failures and reject requests to private network addresses during website ingestion.
- Evaluate retrieval and answer quality with reproducible benchmarks, cached embeddings and resumable evaluation checkpoints.

## Architecture

```mermaid
flowchart TD
    A[PDF or website URLs] --> B[Extract text and metadata]
    B --> C[Split into passages]
    C --> D[BM25 index]
    C --> E[Gemini vector store]
    F[Question] --> D
    F --> E
    D --> G[Weighted rank fusion]
    E --> G
    G --> H[Top 4 passages]
    H --> I[Gemini answer]
    I --> J[Response and source references]
```

Chunks use 1,000 characters with 200-character overlap. Each retrieval method returns up to 10 candidates. The fusion score is the sum of 0.3 / (10 + BM25 rank) and 0.7 / (10 + semantic rank), with zero contribution from a missing ranking.

## Benchmark results

The retrieval dataset contains **200 synthetic SaaS documentation passages and 100 annotated questions**, split by topic into 60 development questions and 40 held-out test questions. Categories include exact keywords, paraphrases, error codes and multi-passage questions.

| Method | Dev Recall@4 | Test Hit@4 | Test Recall@4 | Test MRR@4 |
|---|---:|---:|---:|---:|
| BM25 | 59.2% | 70.0% | 66.25% | 0.533 |
| Semantic | 100.0% | 97.5% | 97.5% | 0.975 |
| Weighted hybrid | 99.2% | 97.5% | 97.5% | 0.902 |

Semantic retrieval ranked relevant results highest on this synthetic test. The hybrid implementation remains available in the application and the evaluator supports all three methods for comparison.

### Answer evaluation (preliminary smoke test)

The six completed questions in the initial smoke test comprised five answerable and one unanswerable question. Four of five answerable responses were judged correct (80%); faithfulness was 4/4 on non-abstaining responses, citation accuracy was 6/6 distinct cited labels, and the unanswerable question was correctly declined. Mean retrieval plus generation latency was approximately 1.00 s with cached benchmark embeddings. One remaining question stopped on a connection error. The evaluator can resume without repeating completed work.

These are small-sample, synthetic, LLM-judged results. They measure different stages of the pipeline and need human and real-document validation. The full 50-question answer evaluation is available but its results are pending.

## Run locally

Requires Python 3.11 and a Gemini API key.
=======
StudyMate supports containerized execution using Docker,
ensuring dependency isolation, portability and consistent
execution across development environments.

### Prerequisites

- Docker Desktop or Docker Engine
- Google Gemini API key

### Clone the Repository
>>>>>>> 4036a16 (Enhance RAG evaluation, Docker support, CI and documentation)

```bash
git clone https://github.com/Sheshank511/study-mate-rag-chatbot.git
cd study-mate-rag-chatbot
<<<<<<< HEAD
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Create a local `.env` file:

```dotenv
GOOGLE_API_KEY=YOUR_API_KEY
```

=======
```

### Configure Environment Variables

Create a `.env` file in the project root:

```dotenv
GOOGLE_API_KEY=your_api_key_here
```

Do not surround the API key with quotation marks when
using Docker's `--env-file` option.

### Build the Docker Image

```bash
docker build -t studymate:1.0 .
```

### Run the Application

```bash
docker run -d \
  --name studymate-container \
  --env-file .env \
  -p 127.0.0.1:8501:8501 \
  studymate:1.0
```

Access StudyMate at http://localhost:8501.

### Container Management

```bash
# View running containers
docker ps

# View application logs
docker logs studymate-container

# Stop the application
docker stop studymate-container

# Restart the application
docker start studymate-container

# Remove the stopped container
docker rm studymate-container
```

## Automated Testing

StudyMate uses Pytest to validate retrieval, answer
generation logic, website ingestion and benchmark components.

### Run Tests Locally

```bash
pip install -r requirements.txt
python -m pytest -q
```

### Run Tests Inside Docker

>>>>>>> 4036a16 (Enhance RAG evaluation, Docker support, CI and documentation)
```bash
docker run --rm studymate:1.0 python -m pytest -q
```

<<<<<<< HEAD
Select either PDF or website documentation, index the content, ask a question, and expand the retrieved sources to inspect the evidence. Website ingestion supports explicitly supplied, publicly accessible static pages; JavaScript-rendered pages and authenticated content are beyond the current scope.

## Reproduce the evaluation

```bash
# Retrieval evaluation
python benchmark.py --data support_dev.json --gemini
python benchmark.py --data support_test.json --gemini

# Answer-level smoke and full held-out evaluation
python answer_benchmark.py --limit 5 --unanswerable-limit 2
python answer_benchmark.py

# Compare answer-level performance using semantic retrieval
python answer_benchmark.py --method semantic

# Tests
python -m unittest -v
```

The retrieval benchmark exports question-level results to `comparison.csv` (overwritten by subsequent retrieval runs). The answer benchmark evaluates correctness, faithfulness, citation accuracy, supported citation coverage, abstention and latency. It uses the same prompt and generation path as the app and a structured Gemini judge with fallback. Results are written to method-specific JSON checkpoints and CSV files under `evaluation_results/`. Rerun an interrupted command to resume; use a different `--output` for a fresh run or changed configuration. Cached benchmark embeddings limit repeated API calls. Model access and quotas depend on the Gemini API account.

## Project structure

| File | Purpose |
|---|---|
| `app.py` | Streamlit UI, indexing and response rendering |
| `website.py` | Public webpage ingestion |
| `retrieval.py` | BM25 and weighted rank fusion |
| `answering.py` | Shared generation prompt and model fallback |
| `benchmark.py` | Retrieval metrics and comparison |
| `benchmark_embeddings.py` | Rate-limited, persistent embedding cache |
| `answer_benchmark.py` | Resumable answer-level evaluation |
| `support_dev.json`, `support_test.json` | Labelled synthetic benchmark datasets |
| `unanswerable.json` | Questions outside the benchmark knowledge base |
| `test_*.py` | Automated retrieval, website and scoring tests |

API keys, local virtual environments, embedding caches and generated evaluation outputs are ignored by Git.
=======
### Validation Results

| Metric | Result |
|---|---|
| Automated tests passed | 18/18 |
| Subtests passed | 3/3 |
| Container test execution time | 0.65 seconds |
| Docker image disk usage | 959 MB |
| Python runtime | 3.11 |
| Base image | python:3.11-slim |

Results are from the local Docker validation run.
Execution time and image size may vary across environments.

## Continuous Integration

StudyMate includes a GitHub Actions CI workflow that
automatically validates code changes.

### Workflow Triggers

- Pushes to the main branch
- Pull requests targeting the main branch
- Manual workflow execution

### CI Pipeline

```mermaid
flowchart TD
    A[Git Push or Pull Request] --> B[GitHub Actions]
    B --> C[Set Up Python 3.11]
    C --> D[Install Dependencies]
    D --> E[Run Pytest]
    E --> F{Tests Passed?}
    F -->|Yes| G[Build Docker Image]
    F -->|No| H[CI Failure]
    G --> I[Run Tests Inside Docker]
    I --> J{Tests Passed?}
    J -->|Yes| K[CI Success]
    J -->|No| H
```

The workflow validates the application in both a fresh
Python environment and an isolated Docker container.

Workflow configuration: `.github/workflows/ci.yml`

## Security and Reliability

- API credentials excluded from version control.
- Secrets excluded from Docker build context.
- Runtime credential injection through environment variables.
- Localhost-only port binding for local Docker execution.
- Dependency isolation using Docker.
- Embedding caching to reduce redundant API calls.
- API rate limiting and model fallback.
- Source-grounded answer generation with citations.
- Automated regression testing.
- Continuous integration through GitHub Actions.

## Engineering Highlights

- Hybrid lexical and semantic retrieval.
- Reciprocal Rank Fusion for retrieval aggregation.
- Quantitative retrieval evaluation.
- Modular retrieval and answer generation components.
- PDF and website ingestion.
- Containerized application execution.
- Automated testing across Python and Docker environments.
- GitHub Actions continuous integration.

## Future Improvements

- Persistent vector database integration.
- Multi-document retrieval and management.
- Expanded answer faithfulness evaluation.
- LLM observability and tracing.
- Docker image size optimization.
- Dependency version pinning.
- Automated cloud deployment.
>>>>>>> 4036a16 (Enhance RAG evaluation, Docker support, CI and documentation)
