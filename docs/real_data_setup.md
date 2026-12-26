# Connect a real model provider

Start with the [local quickstart](../README.md#quickstart). The mock model is useful for checking the cache without using a provider quota. To see real inference and representative usage, configure an upstream provider in the gateway's environment and restart it.

| Provider | Gateway settings | Client model example |
| --- | --- | --- |
| OpenAI | `OPENAI_API_KEY`, optional `OPENAI_BASE_URL` | `gpt-4o-mini` |
| Anthropic | `ANTHROPIC_API_KEY`, optional `ANTHROPIC_BASE_URL` | A Claude model enabled on the upstream account |
| Ollama | `OLLAMA_BASE_URL` pointing to a running Ollama server | `llama3`, if installed on that server |

Keep upstream credentials in the gateway's private environment. Applications use a **CacheMind inference key** from the dashboard's **Keys** page.

Point a client at `http://127.0.0.1:8000/v1` and send the same eligible request twice, using the [SDK example](../README.md#send-a-request) with your selected model. Check `X-CacheMind-Status` for a miss followed by an exact hit, then open **Recent requests** to see the two rows and the estimated savings.

For the hosted setup, use the [deployment runbook](../deploy/README.md). It covers persistent Postgres and Redis, the one-shot Alembic migration, HTTPS, and production secrets.
