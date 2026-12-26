# Deploy CacheMind on one VM

For a small free-tier deployment, see [Render and Vercel](render-vercel.md).

Run these steps on a Linux server with Docker Engine and Docker Compose. The
server builds and runs the images. Development can continue with Python and
Node on your laptop.

1. Point a DNS record for your public hostname at the server. Allow inbound
   TCP 80 and 443 so Caddy can serve HTTPS. Restrict SSH access to operators.
2. Put the release checkout on the server and create a permissions-restricted
   environment file outside the checkout, such as `/etc/cachemind/production.env`.
   Set `CACHEMIND_DOMAIN` to the hostname without a scheme or path. Set
   `POSTGRES_PASSWORD` and `ADMIN_MASTER_KEY` to independent random secrets
   (use URL-safe characters for the database password). Set `OPENAI_API_KEY`
   or `ANTHROPIC_API_KEY` using a dedicated upstream account or project with
   appropriate spend and rate limits. Keep secrets out of the repository and
   browser.
3. From the checkout on the server, validate and start the stack:

   ```sh
   docker compose --env-file /etc/cachemind/production.env -f docker-compose.yml -f docker-compose.public.yml config --quiet
   docker compose --env-file /etc/cachemind/production.env -f docker-compose.yml -f docker-compose.public.yml up --build -d
   docker compose --env-file /etc/cachemind/production.env -f docker-compose.yml -f docker-compose.public.yml ps -a
   ```

   The one-shot migration should exit successfully. Check that
   `https://<hostname>/health/ready` returns HTTP 200 before inviting users.
   Caddy is the public entry point. The gateway, database, and Redis stay on
   the internal network, and Prometheus is reachable only from the host.
4. Sign up at `https://<hostname>/signup` and create a project API key in
   **Keys**. Use `https://<hostname>/v1` as the client base URL. Repeat the
   same cacheable request and confirm a miss followed by an exact hit on
   **Overview**. Create a second account and confirm it sees its own empty
   workspace. Savings are estimates based on model pricing.

Keep backups of the Postgres data and monitor upstream usage. With public
signup, provider charges go to the upstream account configured on this gateway.

Password sign-in allows 10 attempts per email and 60 per client IP per
15-minute window. Signup allows 12 attempts per client IP per hour. These
limits are shared across workers in Postgres and fail closed if the database
cannot record an attempt. When deploying behind another proxy, configure
Uvicorn to trust only that proxy and have it overwrite the client IP header.

## Optional GitHub sign-in

Create a [GitHub OAuth App](https://docs.github.com/en/apps/oauth-apps/building-oauth-apps/creating-an-oauth-app)
with the dashboard as its homepage and `https://<hostname>/v1/auth/github/callback`
as its authorization callback. Set `GITHUB_OAUTH_CLIENT_ID`,
`GITHUB_OAUTH_CLIENT_SECRET`, and `GITHUB_OAUTH_PUBLIC_ORIGIN=https://<hostname>`
in the gateway's environment file and restart it after applying migrations.
For local testing, use `http://127.0.0.1:3000` as the public origin and register
the matching local callback in a separate OAuth App.

First-time GitHub users with a verified primary email get a new CacheMind
workspace. Existing password accounts are not automatically linked.
