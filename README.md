<div align="center">

# ⚡ AI Prompt Optimizer API

### Rough prompt in. Sharp prompt out.

![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-17-4169E1?logo=postgresql&logoColor=white)
![Hugging Face](https://img.shields.io/badge/Hugging%20Face-FFD21E?logo=huggingface&logoColor=black)
![Docker](https://img.shields.io/badge/Docker-2496ED?logo=docker&logoColor=white)

</div>

## 🎯 What it does

- **Rewrites** vague prompts for a goal you choose
- **Explains** every change and why it helps
- **Scores** the prompt before and after
- **Remembers** each result in a private history
- **Costs nothing** by default, with no API key

## 🔄 See it in action

**Request**

```json
{
  "prompt": "write about cats",
  "goal": "detailed"
}
```

**Response** (illustrative, some fields omitted)

```json
{
  "optimized_prompt": "Write a 500-word blog post about caring for cats, aimed at first-time owners...",
  "changes": [
    {
      "change": "Added an audience and a length",
      "reason": "Gives the model a clear target"
    }
  ],
  "original_score": 35,
  "optimized_score": 88
}
```

## 🎨 Goals

| Goal | Best for |
|---|---|
| `clarity` | Removing ambiguity (default) |
| `concise` | Saying the same with fewer words |
| `detailed` | Adding structure and constraints |
| `coding` | Specifying inputs, outputs and edge cases |
| `creative` | Setting tone, audience and style |

## 🚀 Quick start

**1. Clone the project**

```bash
git clone https://github.com/Hazammm/AI-prompt-optimizer-api.git
cd AI-prompt-optimizer-api
```

**2. Create your settings file**

```bash
cp .env.example .env
```

**3. Generate a secret key**

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

**4. Fill in `.env`**

- `JWT_SECRET_KEY`: the key you just generated
- `POSTGRES_PASSWORD`: any password made of letters and numbers

**5. Launch**

```bash
docker compose up --build
```

**6. Explore**

- Interactive docs: http://localhost:8000/docs
- First optimization: slow, because it downloads a model of about 3 GB

<details>
<summary><b>Run without Docker</b></summary>

- Requires Python 3.13 and a PostgreSQL database matching `DATABASE_URL`
- On Windows, activate with `.venv\Scripts\activate`
- Skip `requirements-local-ai.txt` when using hosted models

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt -r requirements-local-ai.txt
alembic upgrade head
uvicorn apps.main:app --reload
```

</details>

## 🧠 Choose your AI

| | `local` (default) | `huggingface` |
|---|---|---|
| **Cost** | Free | Paid credits |
| **API key** | None | `HF_TOKEN` |
| **Runs on** | Your machine | Hugging Face providers |
| **Default model** | `Qwen/Qwen2.5-1.5B-Instruct` | `Qwen/Qwen4-35B-A3B` |

## 📡 Endpoints

| Method | Path | Purpose | Login |
|---|---|---|:---:|
| `POST` | `/api/v1/auth/register` | Create an account | |
| `POST` | `/api/v1/auth/login` | Get an access token | |
| `GET` | `/api/v1/auth/me` | View your account | 🔒 |
| `POST` | `/api/v1/prompts/optimize` | Optimize a prompt | 🔒 |
| `GET` | `/api/v1/prompts` | Browse your history | 🔒 |
| `GET` | `/api/v1/prompts/{id}` | View one result | 🔒 |
| `DELETE` | `/api/v1/prompts/{id}` | Delete one result | 🔒 |
| `GET` | `/health` | Check API and database | |

## ⚙️ Configuration

| Variable | Needed | Default |
|---|---|---|
| `JWT_SECRET_KEY` | Always, 32+ characters | |
| `DATABASE_URL` | Without Docker | |
| `POSTGRES_PASSWORD` | With Docker | |
| `HF_TOKEN` | With `huggingface` | |
| `AI_PROVIDER` | Optional | `local` |
| `LOCAL_MODEL` | Optional | `Qwen/Qwen2.5-1.5B-Instruct` |
| `HF_MODEL` | Optional | `Qwen/Qwen4-35B-A3B` |
| `ACCESS_TOKEN_MINUTES` | Optional | `60` |
| `DAILY_OPTIMIZATION_LIMIT` | Optional | `50` per user |

## 🛡️ Built in

- Argon2 password hashing and expiring JWT logins
- History visible only to its owner
- Daily limits that hold under concurrent requests
- Failed AI calls that never use up the limit
- One consistent error format across the API

## 🗂️ Project structure

```text
apps/         Application entry point
core/         Settings, security and errors
database/     Connection and base model
migrations/   Database schema history
models/       Database tables
routes/       API endpoints
schemas/      Request and response shapes
services/     Business logic and AI providers
tests/        Automated tests
```

## 🧪 Testing

- Runs against real PostgreSQL, with AI models mocked
- Needs its own database, because tests delete its users
- Reads a custom database address from `TEST_DATABASE_URL`
- Runs on every push with GitHub Actions, along with a Docker check

```bash
createdb prompt_optimizer_test
pip install -r requirements-dev.txt
pytest
```

## 👤 Author

- **Hazam Liaqat** · [@Hazammm](https://github.com/Hazammm)
