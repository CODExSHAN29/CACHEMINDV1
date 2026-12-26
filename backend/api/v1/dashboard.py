import logging
from fastapi import APIRouter, Depends, Query
from fastapi.responses import HTMLResponse
from sqlalchemy.ext.asyncio import AsyncSession

from backend.analytics.service import AnalyticsService
from backend.api.v1.analytics import resolve_analytics_scope
from backend.auth.dependencies import get_authenticated_identity, prevent_private_response_caching
from backend.auth.identity import AuthenticatedIdentity
from backend.db.session import get_db

router = APIRouter(tags=["Dashboard"])

DASHBOARD_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>CacheMind | Observability Dashboard</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        :root {
            color-scheme: light;
            --ink: #191821;
            --muted: #625e6d;
            --line: #eceaf0;
            --violet: #6741e8;
            --surface: #fff;
        }
        * { box-sizing: border-box; }
        [hidden] { display: none !important; }
        body {
            margin: 0;
            background: #f2f1f5;
            color: var(--ink);
            font: 14px/1.5 "Inter", "Segoe UI", system-ui, sans-serif;
            font-variant-numeric: tabular-nums;
        }
        h1, h2, p, dl, dd { margin: 0; }
        .shell { max-width: 1440px; margin: auto; padding: 0 clamp(18px, 4vw, 52px); }
        .masthead { background: var(--surface); border-bottom: 1px solid var(--line); }
        .masthead .shell, .intro, .controls, .panel-heading {
            display: flex; align-items: center; justify-content: space-between; gap: 12px;
        }
        .masthead .shell { min-height: 65px; }
        .wordmark { display: inline-flex; align-items: center; gap: 10px; font-size: 17px; font-weight: 650; }
        .mark {
            display: grid; place-items: center; width: 33px; height: 33px;
            border-radius: 10px; background: var(--violet); color: white; font-weight: 700;
        }
        .masthead nav, .controls { display: flex; flex-wrap: wrap; gap: 12px; }
        a { color: var(--muted); text-decoration: none; }
        a:hover { color: var(--violet); text-decoration: underline; }
        .intro { align-items: flex-end; flex-wrap: wrap; padding: 29px 0 21px; }
        h1 { font-size: clamp(30px, 4vw, 45px); letter-spacing: -.055em; line-height: 1.06; font-weight: 640; }
        h2 { font-size: 15px; font-weight: 650; letter-spacing: -.015em; }
        input, button { font: inherit; }
        input, button { min-height: 40px; border-radius: 999px; padding: 0 15px; }
        input { width: 190px; border: 1px solid #dddbe5; color: var(--ink); background: var(--surface); }
        button { border: 1px solid var(--ink); background: var(--ink); color: white; cursor: pointer; font-weight: 600; }
        button:disabled { opacity: .62; cursor: wait; }
        button:hover:not(:disabled) { background: #383441; }
        :focus-visible { outline: 2px solid var(--violet); outline-offset: 3px; }
        .notice { padding: 20px; border-radius: 18px; border: 1px solid var(--line); background: var(--surface); color: var(--muted); }
        .metrics, .charts { display: grid; gap: 14px; margin-bottom: 14px; }
        .metrics { grid-template-columns: 1.1fr repeat(3, minmax(0, 1fr)); }
        .charts { grid-template-columns: minmax(0, 2.1fr) minmax(0, 1fr); }
        .card { min-width: 0; padding: 18px; border: 1px solid var(--line); border-radius: 21px; background: var(--surface); }
        .metric-card { min-height: 176px; }
        .metric-card header { display: flex; justify-content: space-between; align-items: center; gap: 6px; }
        .metric-value { margin: 11px 0 9px; font-size: clamp(28px, 3vw, 42px); font-weight: 610; letter-spacing: -.055em; line-height: 1.13; }
        .metric-value small { font-size: 12px; letter-spacing: 0; font-weight: 500; }
        .metric-note, .panel-heading p { color: var(--muted); font-size: 12px; }
        .detail { display: flex; flex-wrap: wrap; gap: 4px 12px; margin-top: 12px; padding-top: 10px; border-top: 1px solid var(--line); font-size: 11px; }
        .detail div { display: flex; gap: 4px; align-items: baseline; }
        .detail dt { color: var(--muted); }
        .detail dd { font-weight: 600; }
        .accent { background: #643be1; color: white; border-color: transparent; }
        .accent .detail { border-color: #ffffff50; }
        .accent .detail dt, .accent .metric-note { color: #f0eaff; }
        .hit-meter { height: 6px; width: 100%; border: 0; border-radius: 999px; background: #ece8f7; display: block; appearance: none; }
        .hit-meter::-webkit-progress-bar { border-radius: 999px; background: #ece8f7; }
        .hit-meter::-webkit-progress-value { border-radius: 999px; background: var(--violet); }
        .hit-meter::-moz-progress-bar { border-radius: 999px; background: var(--violet); }
        .panel-heading { align-items: flex-start; margin-bottom: 14px; }
        .panel-heading p { margin-top: 2px; }
        .chart { height: 212px; position: relative; }
        .audit { margin-bottom: 14px; padding: 0; overflow: hidden; }
        .audit .panel-heading { margin: 0; padding: 17px 18px; }
        .table-scroll { overflow-x: auto; }
        table { width: 100%; border-collapse: collapse; text-align: left; white-space: nowrap; font-size: 12px; }
        th, td { padding: 10px 14px; border-top: 1px solid var(--line); }
        th { background: #f8f7fa; color: var(--muted); font-weight: 600; }
        th:first-child, td:first-child { padding-left: 18px; }
        td { color: #514c5c; }
        tbody tr:hover { background: #fbfaff; }
        .empty { text-align: center; padding: 20px; }
        .status-badge { display: inline-block; padding: 3px 8px; border-radius: 999px; font-size: 10px; font-weight: 700; letter-spacing: .015em; }
        .badge-exact { background: #eee7ff; color: #512dbd; }
        .badge-l2 { background: #dff5ec; color: #17684e; }
        .badge-miss { background: #fff0d2; color: #845700; }
        .badge-error { background: #ffe5e8; color: #982c42; }
        .saved { color: #512dbd; font-weight: 650; }
        @media (max-width: 1050px) {
            .metrics { grid-template-columns: repeat(2, minmax(0, 1fr)); }
        }
        @media (max-width: 620px) {
            .metrics, .charts { grid-template-columns: minmax(0, 1fr); }
            .intro { align-items: flex-start; padding-top: 22px; }
            .controls { justify-content: flex-start; }
            .chart { height: 180px; }
        }
    </style>
</head>
<body>
    <header class="masthead">
        <div class="shell">
            <div class="wordmark"><span class="mark" aria-hidden="true">C</span> CacheMind</div>
            <nav aria-label="Gateway resources"><a href="/docs">API docs</a><a href="/metrics">Metrics</a></nav>
        </div>
    </header>
    <main class="shell">
        <div class="intro">
            <h1>Usage overview</h1>
            <form class="controls" id="dashboardControls">
                <input type="password" id="apiKeyInput" aria-label="CacheMind API key" placeholder="CacheMind API key">
                <button id="refreshBtn" type="submit">Refresh</button>
            </form>
        </div>
        <p id="dashboardStatus" role="status" class="notice">Enter a CacheMind API key, then select Refresh.</p>
        <div id="dashboardMetrics" hidden>
            <section class="metrics" aria-label="Usage metrics">
                <article class="card metric-card">
                    <header><h2>Cache hit rate</h2><span class="metric-note" id="statTotalReqs">0 requests</span></header>
                    <p class="metric-value" id="statHitRate">0.0%</p>
                    <progress class="hit-meter" id="hitMeter" max="100" value="0" aria-label="Cache hit rate"></progress>
                    <dl class="detail">
                        <div><dt>Exact</dt><dd id="statExactHits">0</dd></div>
                        <div><dt>Semantic</dt><dd id="statL2Hits">0</dd></div>
                        <div><dt>Misses</dt><dd id="statMisses">0</dd></div>
                    </dl>
                </article>
                <article class="card metric-card accent">
                    <h2>Estimated savings</h2>
                    <p class="metric-value" id="statCostSaved">$0.0000</p>
                    <dl class="detail">
                        <div><dt>Upstream cost</dt><dd id="statCostSpent">$0.0000</dd></div>
                        <div><dt>Saved</dt><dd id="statSavingsPct">0.0%</dd></div>
                    </dl>
                </article>
                <article class="card metric-card">
                    <h2>Tokens saved</h2>
                    <p class="metric-value" id="statTokensSaved">0</p>
                    <dl class="detail">
                        <div><dt>Processed</dt><dd id="statTokensTotal">0</dd></div>
                        <div><dt>Saved</dt><dd id="statTokensSavedPct">0.0%</dd></div>
                    </dl>
                </article>
                <article class="card metric-card">
                    <header><h2>Gateway latency</h2><span class="metric-note" id="statLatP99">p99: 0.0 ms</span></header>
                    <p class="metric-value" id="statLatP50">0.0 ms <small>p50</small></p>
                    <dl class="detail">
                        <div><dt>p90</dt><dd id="statLatP90">0.0 ms</dd></div>
                        <div><dt>p95</dt><dd id="statLatP95">0.0 ms</dd></div>
                        <div><dt>Avg. upstream</dt><dd id="statUpstreamAvg">0.0 ms</dd></div>
                    </dl>
                </article>
            </section>
            <section class="charts" id="dashboardCharts" aria-label="Usage charts">
                <article class="card">
                    <header class="panel-heading"><div><h2>Request activity</h2><p>Cache outcomes over time</p></div></header>
                    <div class="chart"><canvas id="timeseriesChart" role="img" aria-label="Hourly requests by cache outcome"></canvas></div>
                </article>
                <article class="card">
                    <header class="panel-heading"><div><h2>Model usage</h2><p>Requests by model</p></div></header>
                    <div class="chart"><canvas id="modelsChart" role="img" aria-label="Request distribution by model"></canvas></div>
                </article>
            </section>
            <section class="card audit">
                <header class="panel-heading"><h2>Recent requests</h2><span class="metric-note"><span id="logCount">0</span> records</span></header>
                <div class="table-scroll" tabindex="0" role="region" aria-label="Recent request details">
                    <table>
                        <thead><tr>
                            <th>Time</th><th>Request ID</th><th>Model</th><th>Cache status</th><th>Similarity</th>
                            <th>Gateway latency</th><th>Upstream latency</th><th>Tokens (in / out)</th><th>Estimated savings</th>
                        </tr></thead>
                        <tbody id="logsTableBody"></tbody>
                    </table>
                </div>
            </section>
        </div>
    </main>

    <!-- Dashboard JavaScript Logic -->
    <script>
        let timeseriesChartInstance = null;
        let modelsChartInstance = null;

        async function fetchDashboardData() {
            const apiKey = document.getElementById('apiKeyInput').value.trim();
            const refreshButton = document.getElementById('refreshBtn');
            const metrics = document.getElementById('dashboardMetrics');
            const status = document.getElementById('dashboardStatus');
            if (refreshButton.disabled) return;
            if (!apiKey) {
                metrics.hidden = true;
                status.textContent = 'Enter a CacheMind API key, then select Refresh.';
                status.hidden = false;
                return;
            }

            refreshButton.disabled = true;

            try {
                const headers = { Authorization: apiKey.startsWith('Bearer ') ? apiKey : `Bearer ${apiKey}` };
                const responses = await Promise.all(['overview', 'timeseries', 'models', 'logs?limit=25']
                    .map(path => fetch(`/v1/analytics/${path}`, { headers })));
                if (responses.some(response => response.status === 401 || response.status === 403)) {
                    metrics.hidden = true;
                    status.textContent = 'This key cannot access analytics. Enter a valid CacheMind API key.';
                    status.hidden = false;
                    return;
                }
                if (responses.some(response => !response.ok)) throw new Error('Analytics request failed');

                const [overview, timeseries, models, logs] = await Promise.all(responses.map(response => response.json()));
                renderOverview(overview);
                renderLogs(logs.items);
                metrics.hidden = false;
                status.hidden = true;
                const charts = document.getElementById('dashboardCharts');
                charts.hidden = typeof Chart === 'undefined';
                if (!charts.hidden) {
                    renderTimeseries(timeseries);
                    renderModels(models);
                }
            } catch (err) {
                console.error("Failed to load dashboard data:", err);
                metrics.hidden = true;
                status.textContent = 'Could not load analytics. Select Refresh to try again.';
                status.hidden = false;
            } finally {
                refreshButton.disabled = false;
            }
        }

        function renderOverview(data) {
            document.getElementById('statHitRate').textContent = `${data.hit_rate_pct.toFixed(1)}%`;
            document.getElementById('hitMeter').value = data.hit_rate_pct;
            document.getElementById('statTotalReqs').textContent = `${data.total_requests.toLocaleString()} requests`;
            document.getElementById('statExactHits').textContent = data.exact_hits.toLocaleString();
            document.getElementById('statL2Hits').textContent = data.semantic_hits.toLocaleString();
            document.getElementById('statMisses').textContent = data.misses.toLocaleString();

            document.getElementById('statCostSaved').textContent = `$${data.estimated_cost_saved_usd.toFixed(4)}`;
            document.getElementById('statCostSpent').textContent = `$${data.estimated_cost_spent_usd.toFixed(4)}`;
            document.getElementById('statSavingsPct').textContent = `${data.net_savings_pct.toFixed(1)}%`;

            document.getElementById('statTokensSaved').textContent = data.tokens_saved.toLocaleString();
            document.getElementById('statTokensTotal').textContent = data.total_tokens_processed.toLocaleString();
            const tokensSavedPct = data.total_tokens_processed ? data.tokens_saved / data.total_tokens_processed * 100 : 0;
            document.getElementById('statTokensSavedPct').textContent = `${tokensSavedPct.toFixed(1)}%`;

            document.getElementById('statLatP50').innerHTML = `${data.latency_p50_ms.toFixed(1)} ms <small>p50</small>`;
            document.getElementById('statLatP90').textContent = `${data.latency_p90_ms.toFixed(1)} ms`;
            document.getElementById('statLatP95').textContent = `${data.latency_p95_ms.toFixed(1)} ms`;
            document.getElementById('statLatP99').textContent = `p99: ${data.latency_p99_ms.toFixed(1)} ms`;
            document.getElementById('statUpstreamAvg').textContent = `${data.avg_upstream_latency_ms.toFixed(1)} ms`;
        }

        function renderTimeseries(points) {
            const labels = points.map(p => p.timestamp);
            const exactHits = points.map(p => p.exact_hits);
            const l2Hits = points.map(p => p.semantic_hits);
            const misses = points.map(p => p.misses);

            const ctx = document.getElementById('timeseriesChart').getContext('2d');

            if (timeseriesChartInstance) {
                timeseriesChartInstance.destroy();
            }

            timeseriesChartInstance = new Chart(ctx, {
                type: 'bar',
                data: {
                    labels: labels.length ? labels : ['Current'],
                    datasets: [
                        {
                            label: 'Exact Hit (L1)',
                            data: exactHits.length ? exactHits : [0],
                            backgroundColor: '#6741e8',
                            borderRadius: 4
                        },
                        {
                            label: 'Semantic Hit (L2)',
                            data: l2Hits.length ? l2Hits : [0],
                            backgroundColor: '#36a482',
                            borderRadius: 4
                        },
                        {
                            label: 'Miss',
                            data: misses.length ? misses : [0],
                            backgroundColor: '#ffc364',
                            borderRadius: 4
                        }
                    ]
                },
                options: {
                    responsive: true,
                    animation: false,
                    maintainAspectRatio: false,
                    scales: {
                        x: { stacked: true, grid: { display: false }, ticks: { color: '#625e6d', maxTicksLimit: 8 } },
                        y: { stacked: true, grid: { color: '#eceaf0' }, ticks: { color: '#625e6d', precision: 0 } }
                    },
                    plugins: {
                        legend: { position: 'bottom', labels: { color: '#514c5c', boxWidth: 10, boxHeight: 10 } }
                    }
                }
            });
        }

        function renderModels(models) {
            const labels = models.map(m => m.model);
            const counts = models.map(m => m.total_requests);

            const ctx = document.getElementById('modelsChart').getContext('2d');

            if (modelsChartInstance) {
                modelsChartInstance.destroy();
            }

            modelsChartInstance = new Chart(ctx, {
                type: 'doughnut',
                data: {
                    labels: labels.length ? labels : ['No Data'],
                    datasets: [{
                        data: counts.length ? counts : [1],
                        backgroundColor: counts.length ? ['#6741e8', '#ffc364', '#36a482', '#f5846d', '#a48bf8'] : '#eceaf0',
                        borderWidth: 3,
                        borderColor: '#ffffff',
                        borderRadius: 5
                    }]
                },
                options: {
                    responsive: true,
                    animation: false,
                    cutout: '74%',
                    maintainAspectRatio: false,
                    plugins: {
                        legend: { position: 'bottom', labels: { color: '#514c5c', boxWidth: 10, boxHeight: 10 } }
                    }
                }
            });
        }

        function renderLogs(logs) {
            document.getElementById('logCount').textContent = logs.length;
            const tbody = document.getElementById('logsTableBody');
            if (logs.length === 0) {
                tbody.innerHTML = `<tr><td colspan="9" class="empty">No requests recorded yet.</td></tr>`;
                return;
            }

            tbody.innerHTML = logs.map(log => {
                let badgeClass = 'badge-miss';
                if (log.cache_status === 'EXACT_HIT') badgeClass = 'badge-exact';
                else if (log.cache_status === 'L2_HIT') badgeClass = 'badge-l2';
                else if (log.cache_status === 'ERROR') badgeClass = 'badge-error';

                const timeStr = new Date(log.created_at).toLocaleTimeString();
                const simStr = log.similarity_score !== null ? `${(log.similarity_score * 100).toFixed(1)}%` : '-';
                const upLatStr = log.upstream_latency_ms !== null ? `${log.upstream_latency_ms.toFixed(1)} ms` : '-';
                const gwLatStr = `${log.gateway_latency_ms.toFixed(1)} ms`;
                const costSavedStr = log.estimated_saved_usd > 0 ? `<span class="saved">+$${log.estimated_saved_usd.toFixed(4)}</span>` : '$0.0000';

                return `
                    <tr>
                        <td>${timeStr}</td>
                        <td title="${log.request_id}">${log.request_id.slice(0, 8)}...</td>
                        <td data-request-model></td>
                        <td><span class="status-badge ${badgeClass}">${log.cache_status}</span></td>
                        <td>${simStr}</td>
                        <td>${gwLatStr}</td>
                        <td>${upLatStr}</td>
                        <td>${log.input_tokens || 0} / ${log.output_tokens || 0}</td>
                        <td>${costSavedStr}</td>
                    </tr>
                `;
            }).join('');
            tbody.querySelectorAll('[data-request-model]').forEach((cell, index) => {
                cell.textContent = logs[index].requested_model;
            });
        }

        // Initial fetch and auto-refresh loop every 5 seconds
        window.addEventListener('DOMContentLoaded', () => {
            document.getElementById('dashboardControls').addEventListener('submit', event => {
                event.preventDefault();
                fetchDashboardData();
            });
            fetchDashboardData();
            setInterval(fetchDashboardData, 5000);
        });
    </script>
</body>
</html>
"""


@router.get("/dashboard", response_class=HTMLResponse)
async def get_dashboard() -> HTMLResponse:
    """
    Renders the CacheMind Observability & Analytics Web Dashboard.
    """
    return HTMLResponse(content=DASHBOARD_HTML)


@router.get("/v1/dashboard/summary", dependencies=[Depends(prevent_private_response_caching)])
async def get_dashboard_summary(
    tenant_id: str | None = Query(default=None),
    identity: AuthenticatedIdentity = Depends(get_authenticated_identity),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """
    Returns aggregated metrics summary formatted for the Next.js developer dashboard.
    """
    service = AnalyticsService(db)
    scoped_tenant, scoped_project = resolve_analytics_scope(identity, tenant_id or identity.tenant_id, None)
    overview = await service.get_overview(tenant_id=scoped_tenant, project_id=scoped_project)
    return {
        "total_requests": overview.total_requests,
        "exact_hits": overview.exact_hits,
        "semantic_hits": overview.semantic_hits,
        "cache_misses": overview.misses,
        "cache_hit_ratio": overview.hit_rate_pct,
        "tokens_saved": overview.tokens_saved,
        "cost_saved_usd": overview.estimated_cost_saved_usd,
        "average_latency_ms": overview.avg_gateway_latency_ms,
        "cached_average_latency_ms": overview.avg_cache_lookup_ms,
        "uncached_average_latency_ms": overview.avg_upstream_latency_ms,
        "latency_reduction_percent": overview.net_savings_pct,
    }
