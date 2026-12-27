import Link from "next/link";
import { AnalyticsOverview, RequestLog } from "@/lib/types";
export function MetricBand({ data }: { data: AnalyticsOverview }) {
  const values = [
    { label: "Cache hit rate", value: `${data.hit_rate_pct.toFixed(1)}%`, caption: `${data.total_requests.toLocaleString()} requests` },
    { label: "Estimated savings", value: `$${data.estimated_cost_saved_usd.toFixed(8)}`, caption: `Estimated upstream cost $${data.estimated_cost_spent_usd.toFixed(8)}`, accent: true },
    { label: "Tokens saved", value: data.tokens_saved.toLocaleString(), caption: "Input and output tokens" },
    { label: "Average gateway latency", value: data.total_requests ? `${data.avg_gateway_latency_ms.toFixed(1)} ms` : "—", caption: `Cache misses: ${data.misses.toLocaleString()}` },
  ];
  return (
    <section className="metric-band" aria-label="Usage metrics">
      {values.map(({ label, value, caption, accent }) => (
        <article key={label} className={accent ? "metric-cell metric-savings" : "metric-cell"}>
          <h2 className="label-caps">{label}</h2>
          <div className="metric-value">{value}</div>
          <p className="metric-caption">{caption}</p>
        </article>
      ))}
    </section>
  );
}
export function DataState({ loading, error, empty = false, retry }: { loading?: boolean; error?: string; empty?: boolean; retry?: () => void }) {
  return <div className="state-panel" role={error ? "alert" : "status"}><h3>{loading ? "LOADING OBSERVATIONS" : error ? "DATA UNAVAILABLE" : empty ? "NO REQUESTS OBSERVED" : "AWAITING DATA"}</h3><p>{error || (loading ? "Reading telemetry for the selected workspace and project." : "Send your first request through CacheMind to begin collecting telemetry.")}</p>{error && retry && <button className="btn-secondary" onClick={retry}>Retry</button>}{empty && <div className="flex flex-wrap gap-3 mt-2"><Link className="btn-primary" href="/keys">Create API key</Link><a className="btn-secondary" href="/#integration">View integration</a></div>}</div>;
}
export function RequestTable({ rows }: { rows: RequestLog[] }) {
  return <div className="overflow-x-auto"><table className="data-table"><thead className="table-header-row"><tr>{["Timestamp", "Request", "Model", "Cache path", "Similarity", "Latency", "Upstream", "Est. savings"].map(label => <th key={label} className="table-header-cell">{label}</th>)}</tr></thead><tbody>{rows.map(row => <tr className="table-row-hover" key={row.request_id}><td>{new Date(row.created_at).toLocaleString()}</td><td title={row.request_id}>{row.request_id.slice(0, 12)}</td><td>{row.actual_model || row.requested_model}</td><td><span className="badge-pill status-badge" data-state={row.cache_status}>{row.cache_status}</span></td><td>{row.similarity_score == null ? "—" : row.similarity_score.toFixed(4)}</td><td>{row.gateway_latency_ms.toFixed(2)} ms</td><td>{row.upstream_called ? "Yes" : "No"}</td><td>${row.estimated_saved_usd.toFixed(8)}</td></tr>)}</tbody></table></div>;
}
export function PathDistribution({ data }: { data: AnalyticsOverview }) {
  return <section className="hairline-panel"><div className="panel-heading">Cache outcomes</div>{[["Exact hits", data.exact_hits], ["Semantic hits", data.semantic_hits], ["Misses", data.misses]].map(([label, value]) => <div className="path-row" key={label}><span>{label}</span><div className="path-track"><span style={{ width: `${data.total_requests ? Number(value) / data.total_requests * 100 : 0}%` }} /></div><span className="text-right">{Number(value).toLocaleString()}</span></div>)}</section>;
}
