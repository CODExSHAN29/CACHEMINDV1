<h1 align="center">
  <img src="docs/assets/cachemind-logo.png" alt="CacheMind" width="360">
</h1>

<p align="center"><strong>Cache repeated LLM requests. See every model call you avoid.</strong></p>
<p align="center">
  A self-hosted, OpenAI-compatible gateway with exact and semantic caching,<br>
  project API keys, and private usage dashboards.
</p>

<div align="center">

[![CI](https://github.com/CODExSHAN29/CACHEMINDV1/actions/workflows/ci.yml/badge.svg)](https://github.com/CODExSHAN29/CACHEMINDV1/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-6741e8)](#quickstart)
[![MIT License](https://img.shields.io/badge/License-MIT-1e1b2e)](LICENSE)

[**Try the hosted beta**](https://cachemind-dashboard.vercel.app) · [Quickstart](#quickstart) · [SDK example](#send-a-request) · [Architecture](#how-it-works) · [Deploy](#deploy) · [Benchmarks](#benchmarks)

</div>

## One model call, two requests

In a local test with SmolLM2, the first request reached the model and the identical repeat came from cache. The workspace dashboard showed the following.

| Requests | Upstream calls | Cache hit rate | Tokens saved |
| :---: | :---: | :---: | :---: |
| **2** | **1** | **50%** | **1,345** |

The dashboard estimated **$0.0002** in avoided cost using the configured model pricing. The local test incurred no provider charge.

## Hosted beta

Open [CacheMind](https://cachemind-dashboard.vercel.app) and sign in with GitHub
or create an account. In **Keys**, create an **inference** key for your project
and copy it when it appears.

Install the OpenAI Python client with `python -m pip install openai`. Set the
following environment variables in your terminal, replacing the key placeholder
with your project key.

**macOS or Linux**

```sh
export CACHEMIND_API_KEY='your-project-api-key'
export CACHEMIND_BASE_URL='https://cachemind-gateway.onrender.com/v1'
export CACHEMIND_MODEL='openai/gpt-oss-20b'
```

**Windows PowerShell**

```powershell
$env:CACHEMIND_API_KEY = 'your-project-api-key'
$env:CACHEMIND_BASE_URL = 'https://cachemind-gateway.onrender.com/v1'
$env:CACHEMIND_MODEL = 'openai/gpt-oss-20b'
```

Run the [Python example below](#send-a-request) with these values. It sends an
identical request twice and prints `MISS`, then `EXACT_HIT`. Open your
[dashboard](https://cachemind-dashboard.vercel.app/dashboard) to see both requests,
the hit rate, tokens saved, and estimated savings for your selected project.

The hosted beta uses exact caching with Groq inference. Free service limits
apply, and the Render gateway can take time to wake after inactivity. Dollar
savings estimate avoided usage at configured list prices. Groq free-tier usage
consumes quota and can incur no provider charge.

## Quickstart

> [!TIP]
> Try CacheMind locally without Docker or an LLM API key. The quickstart uses SQLite, an in-memory cache, and the built-in mock model.

You need Python 3.11+, Node.js 22+, and Git.

### 1. Start the gateway

Clone the repository and enter it.

```sh
git clone https://github.com/CODExSHAN29/CACHEMINDV1.git
cd CACHEMINDV1
```

**macOS or Linux**

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
test -f .env || cp .env.example .env
SEMANTIC_CACHE_MODE=exact_only EMBEDDING_WARMUP_ENABLED=false \
  python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

**Windows PowerShell**

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e '.[dev]'
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
$env:SEMANTIC_CACHE_MODE = 'exact_only'
$env:EMBEDDING_WARMUP_ENABLED = 'false'
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

Check [gateway readiness](http://127.0.0.1:8000/health/ready). The [API reference](http://127.0.0.1:8000/docs) is generated from the running gateway.

### 2. Start the dashboard

In another terminal, from the repository root:

```sh
cd dashboard-app
npm ci
npm run dev -- --hostname 127.0.0.1 --port 3000
```

Open [Create a workspace](http://127.0.0.1:3000/signup). After signup, go to **Keys** and create an **inference** key for the default project. Copy the key when it appears. The dashboard uses your signed-in session, and your application uses this project API key.

## Send a request

Set `CACHEMIND_API_KEY` in your shell to the project key you just created. Run this example with the gateway's Python environment, which includes the OpenAI SDK.

```python
import os
from uuid import uuid4

from openai import OpenAI

client = OpenAI(
    base_url=os.environ.get("CACHEMIND_BASE_URL", "http://127.0.0.1:8000/v1"),
    api_key=os.environ["CACHEMIND_API_KEY"],
)

prompt = f"How do I reset my password? Test run {uuid4().hex}."
for _ in range(2):
    response = client.chat.completions.with_raw_response.create(
        model=os.environ.get("CACHEMIND_MODEL", "mock"),
        messages=[{"role": "user", "content": prompt}],
        temperature=0,
    )
    print(response.headers.get("X-CacheMind-Status"))
    print(response.parse().choices[0].message.content)
```

Expect `MISS` followed by `EXACT_HIT`. Refresh [Overview](http://127.0.0.1:3000/dashboard) and check **Recent requests** for both rows. On a fresh project, the pair gives you two requests and a 50% cache hit rate.

The `mock` model exercises the gateway and cache locally. For real inference, set a provider key such as `OPENAI_API_KEY` in `.env`, restart the gateway, and set `CACHEMIND_MODEL` to a matching model such as `gpt-4o-mini`. Keep upstream provider credentials on the gateway.

## How it works

```mermaid
flowchart LR
    Client["App or SDK"] --> Gateway["CacheMind gateway"]
    Gateway --> Exact["L1 exact cache"]
    Exact -->|Miss, if enabled| Semantic["L2 semantic cache"]
    Semantic -->|No safe match| Provider["LLM provider"]
    Exact -->|Miss in exact-only mode| Provider
    Gateway --> Usage["Project usage and savings"]
```

- **L1 exact cache.** Reuses responses for matching eligible requests within their cache scope.
- **L2 semantic cache.** Uses FastEmbed and guardrails to evaluate similar prompts. The quickstart uses exact-only mode. To try semantic caching locally, use `SEMANTIC_CACHE_MODE=safe` and allow the embedding model to download.
- **Concurrent requests.** Single-flight coalescing can share an upstream call across eligible identical requests in flight. Streaming completions can also be cached and replayed.
- **Workspace isolation.** Accounts sign in to a workspace and select a project. Inference keys and request analytics are scoped to the authenticated workspace and project.
- **Usage and savings.** The dashboard shows exact hits, semantic hits, misses, and avoided tokens. Dollar savings are estimates based on model pricing. Use the provider's billing records for actual charges.

Start with repetitive workloads such as support FAQs. For answers that depend on account data or fresh external state, review the cache policy and scope before enabling reuse.

## Deploy

For a free beta, see [Render and Vercel](deploy/render-vercel.md).

See the [deployment runbook](deploy/README.md) for a single-server HTTPS setup with the dashboard, gateway, Postgres with pgvector, and Redis. The server builds and runs the containers. Deployments need an upstream model configuration, persistent storage, and private production secrets. Configure provider spend limits before opening public signup.

The deployment keeps the dashboard and API on the same origin. Developers sign up at `/signup`, create a project key in **Keys**, and use `https://<host>/v1` as their SDK base URL.

## Benchmarks

The repository's in-process ASGI benchmark measured **8.04 ms p50** for L1 exact hits and **21.81 ms p50** for L2 semantic hits at concurrency 1. Hosted latency and actual hit rates depend on the workload, storage, deployment, and upstream provider. See the [benchmark report](benchmarks/REPORT.md) for the methodology, semantic safety evaluation, and cost model assumptions.

## Development

Run the gateway tests from the repository root with the development dependencies installed.

```sh
python -m pytest backend/tests
```

- [Documentation and repository map](docs/README.md)
- [Architecture](docs/architecture.md)
- [Python SDK](sdk/python/README.md) and [TypeScript SDK](sdk/typescript/README.md)
- [Contributing](CONTRIBUTING.md) and [security policy](SECURITY.md)

## License

[MIT](LICENSE)
