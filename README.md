# AI Prompt Optimizer API

An API that rewrites rough prompts into better ones, explains each change, scores both versions and keeps a history for every user. Built with FastAPI, PostgreSQL and Hugging Face.

By default it runs a small open model on your own machine, so it needs no API key and costs nothing.

## Configuration

Copy the template and fill in the values. `.env` is ignored by git.

```bash
cp .env.example .env
```

| Variable | Required | Description |
|---|---|---|
| `DATABASE_URL` | Yes | PostgreSQL connection URL. Docker Compose sets this for you |
| `POSTGRES_PASSWORD` | Docker only | Password for the bundled database, letters and numbers only |
| `JWT_SECRET_KEY` | Yes | At least 32 characters, used to sign login tokens |
| `ACCESS_TOKEN_MINUTES` | No | Login token lifetime, default `60` |
| `AI_PROVIDER` | No | `local` (default, free) or `huggingface` (hosted, needs credits) |
| `LOCAL_MODEL` | No | Model to run locally, default `Qwen/Qwen2.5-1.5B-Instruct` |
| `HF_TOKEN` | Hosted only | Token with the "Make calls to Inference Providers" permission |
| `HF_MODEL` | No | Hosted model, default `Qwen/Qwen4-35B-A3B` |
| `DAILY_OPTIMIZATION_LIMIT` | No | Optimizations per user per UTC day, default `50` |

Generate a secret key:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

## Run with Docker

```bash
docker compose up --build
```

## Run without Docker

You need Python 3.13 and a PostgreSQL database that matches `DATABASE_URL`.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt -r requirements-local-ai.txt
alembic upgrade head
uvicorn apps.main:app --reload
```

On Windows, activate with `.venv\Scripts\activate`. Skip `requirements-local-ai.txt` if you use the hosted provider.

The interactive docs are at http://localhost:8000/docs. The first local optimization downloads the model, about 3 GB, so it takes a while.

## Endpoints

| Method | Path | Description |
|---|---|---|
| `POST` | `/api/v1/auth/register` | Create an account |
| `POST` | `/api/v1/auth/login` | Get an access token |
| `GET` | `/api/v1/auth/me` | Current user |
| `POST` | `/api/v1/prompts/optimize` | Optimize a prompt |
| `GET` | `/api/v1/prompts` | List your history |
| `GET` | `/api/v1/prompts/{id}` | Read one result |
| `DELETE` | `/api/v1/prompts/{id}` | Delete one result |
| `GET` | `/health` | API and database status |

Goals are `clarity`, `concise`, `detailed`, `coding` and `creative`.

```bash
curl http://localhost:8000/api/v1/prompts/optimize \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"prompt": "write about cats", "goal": "detailed"}'
```

Scores come from the model itself, so treat them as guidance.

Errors always use the same format:

```json
{"error": {"code": "not_found", "message": "Optimization not found", "details": []}}
```

## Tests

The tests need a separate PostgreSQL database, because they delete its users. The AI models are mocked.

```bash
createdb prompt_optimizer_test
pip install -r requirements-dev.txt
pytest
```

Set `TEST_DATABASE_URL` if it is not at `postgresql://postgres:postgres@localhost:5432/prompt_optimizer_test`.
