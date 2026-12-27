# Free beta on Render and Vercel

This setup runs the CacheMind gateway and Redis-compatible cache on Render Free,
the Next.js dashboard on Vercel Hobby, and the account and analytics database
on Neon Free. Builds and services run in the cloud. Vercel Hobby is for personal,
non-commercial use. Render Free can sleep between requests.

## 1. Deploy the gateway

1. Create a [Neon Free](https://neon.com/pricing) project and get its **direct**
   connection string. Use an asyncpg-compatible URL of the form
   `postgresql+asyncpg://USER:PASSWORD@HOST/DATABASE?ssl=verify-full`.
   Keep the URL-escaped credentials from Neon. Use `ssl=verify-full` in place
   of the default libpq query parameters such as `sslmode` and `channel_binding`.
   The Blueprint sets `PGSSLROOTCERT=/etc/ssl/certs/ca-certificates.crt` so
   asyncpg uses the image's trusted certificate bundle with `verify-full`.
2. Create a key on the [Groq Free plan](https://console.groq.com/docs/rate-limits).
   Stay on the free plan to keep model calls subject to its included limits.
3. In Render, create a [Blueprint](https://render.com/docs/infrastructure-as-code)
   from the repository's `main` branch. The root `render.yaml` requests only
   Free services. Set `DATABASE_URL` to the Neon URL and `OPENAI_API_KEY` to
   your Groq key in Render's environment form. The Blueprint sets the
   OpenAI-compatible adapter's base URL to Groq. It also generates an admin
   key and starts the database migrations before accepting traffic.
4. Wait for `https://<gateway>.onrender.com/health/ready` to return HTTP 200.
   The beta enables exact caching and skips semantic model warmup to keep
   the gateway small. Cache data can be evicted or cleared on restart.
   Accounts, workspace keys, and request history live in Neon.

## 2. Deploy the dashboard

Import the same repository into Vercel as a [Next.js monorepo project](https://vercel.com/docs/monorepos)
with root directory `dashboard-app`. Set these Vercel production environment values before deploying.

| Variable | Value |
| --- | --- |
| `CACHEMIND_GATEWAY_URL` | `https://<gateway>.onrender.com` with no `/v1` suffix |
| `NEXT_PUBLIC_CACHEMIND_MODEL` | `openai/gpt-oss-20b` for the Groq configuration |

Leave `NEXT_PUBLIC_API_URL` unset. The dashboard rewrites auth and analytics
requests through its own origin so browser session cookies stay on the
dashboard host. No database URL, provider key, or OAuth client secret belongs
in the Vercel project.

## 3. Enable hosted GitHub sign-in

Create a separate [GitHub OAuth App](https://docs.github.com/en/apps/oauth-apps/building-oauth-apps/creating-an-oauth-app)
for the stable production dashboard URL. Use `https://<dashboard>.vercel.app`
as the homepage and `https://<dashboard>.vercel.app/v1/auth/github/callback`
as the authorization callback. Keep the local OAuth App for localhost.

Set the following **on Render** and redeploy the gateway.

- `GITHUB_OAUTH_CLIENT_ID` and `GITHUB_OAUTH_CLIENT_SECRET` from the hosted OAuth App.
- `GITHUB_OAUTH_PUBLIC_ORIGIN=https://<dashboard>.vercel.app`.
- `CORS_ORIGINS=["https://<dashboard>.vercel.app"]` for any browser calls made directly to the gateway.

## 4. Verify the public flow

From a signed-out browser, open the production dashboard and use **Continue
with GitHub**. Confirm the redirect comes back to the same dashboard host,
the account opens its workspace, and signing out and back in preserves it.
Check that signed-out analytics returns HTTP 401.

Create an inference key under **Keys**, then run the [SDK example](../README.md#send-a-request)
with the Render gateway's `/v1` URL and `CACHEMIND_MODEL=openai/gpt-oss-20b`.
Confirm `MISS` followed by `EXACT_HIT` and check both rows in **Recent
requests**. Report savings as list-price estimates. Free-tier requests can
consume quota without incurring that estimated dollar cost.

Render can cold-start after idle periods. Quotas and availability are
provider-specific. Check the active plans and usage limits before inviting
outside users.
