# StudyMate | Documentation RAG Assistant

StudyMate is an applied AI project that turns PDFs and public website documentation into a searchable knowledge base. It retrieves relevant passages, generates source-referenced answers and declines to answer when evidence is insufficient.

## Features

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

```bash
git clone https://github.com/Sheshank511/study-mate-rag-chatbot.git
cd study-mate-rag-chatbot
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Create a local `.env` file:

```dotenv
GOOGLE_API_KEY=YOUR_API_KEY
```

```bash
python -m streamlit run app.py
```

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

## Docker Deployment

StudyMate supports containerized execution using Docker.

### Build the image

```bash
docker build -t studymate:1.0 .
```

### Configure credentials

Create a `.env` file containing your Gemini API key:

```dotenv
GOOGLE_API_KEY=your_api_key_here
```

### Run the container

```bash
docker run -d \
  --name studymate-container \
  --env-file .env \
  -p 127.0.0.1:8501:8501 \
  studymate:1.0
```

Open http://localhost:8501.

## Automated Testing

Run tests locally:

```bash
python -m pytest -q
```

Run tests inside Docker:

```bash
docker run --rm studymate:1.0 python -m pytest -q
```

### Initial Docker Validation

| Metric | Result |
|---|---|
| Automated tests | 18 passed |
| Subtests | 3 passed |
| Test execution time | 0.65 seconds |
| Image disk usage | 959 MB |
| Python version | 3.11 |

## Continuous Integration

[![StudyMate CI](https://github.com/Sheshank511/study-mate-rag-chatbot/actions/workflows/ci.yml/badge.svg)](https://github.com/Sheshank511/study-mate-rag-chatbot/actions/workflows/ci.yml)

GitHub Actions is configured to automatically:

- Install Python dependencies.
- Execute automated tests.
- Build the Docker image.
- Execute tests inside Docker.
- Report workflow success or failure.

The workflow runs on pushes to main, pull requests
targeting main, and manual execution.

## Security

- API credentials excluded from version control.
- Secrets excluded from Docker build context.
- Runtime environment variable injection.
- Localhost-only port binding.
- Isolated Python runtime.
