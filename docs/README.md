# CacheMind documentation

Start with the [project quickstart](../README.md#quickstart) to run the gateway and dashboard. The [deployment runbook](../deploy/README.md) covers the HTTPS stack, database migrations, and optional GitHub sign-in.

## Repository map

| Path | What belongs there |
| --- | --- |
| [backend/](../backend/) | FastAPI gateway, account and project authorization, caching, and analytics |
| [dashboard-app/](../dashboard-app/) | Next.js dashboard, login, workspace management, and playground |
| [alembic/](../alembic/) | Database migrations |
| [sdk/](../sdk/) | Python and TypeScript clients |
| [deploy/](../deploy/) and [helm/](../helm/) | Deployment configuration |
| [scripts/](../scripts/) | Maintenance, migration, and smoke-check commands |
| [benchmarks/](../benchmarks/) and [evaluation/](../evaluation/) | Reproducible workloads, benchmark evidence, and semantic safety evaluation |

## Guides

- [Gateway architecture](architecture.md)
- [Real provider setup](real_data_setup.md)
- [Python SDK](../sdk/python/README.md) and [TypeScript SDK](../sdk/typescript/README.md)
- [Contributing](../CONTRIBUTING.md) and [security policy](../SECURITY.md)
- [Benchmark methods and results](../benchmarks/REPORT.md)

## Project history

The [archive](archive/README.md) contains earlier audits, design reports, screenshots, and the static dashboard prototype. The [phase 2 plan](phase2_plan.md) and [progress notes](roadmap_and_progress.md) record earlier implementation decisions.
