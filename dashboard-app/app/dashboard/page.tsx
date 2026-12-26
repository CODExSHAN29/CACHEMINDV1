"use client";
import { useState } from "react";
import { RefreshCw } from "lucide-react";
import RequestTimeseries from "@/components/RequestTimeseries";
import { DataState, MetricBand, PathDistribution, RequestTable } from "@/components/Telemetry";
import { api } from "@/lib/api";
import { useScopedData } from "@/lib/useScopedData";

export default function DashboardPage() {
  const [refresh, setRefresh] = useState(0);
  const overview = useScopedData(api.getOverview, refresh);
  const traffic = useScopedData(api.getTimeseries, refresh);
  const logs = useScopedData(api.getRequestLogs, refresh);
  const reload = () => setRefresh(value => value + 1);

  return (
    <>
      <header className="page-heading">
        <h1>Usage overview</h1>
        <button className="btn-secondary" onClick={reload}><RefreshCw size={14} />Refresh</button>
      </header>
      {overview.data ? (
        <>
          <MetricBand data={overview.data} />
          {overview.data.total_requests > 0 ? (
            <div className="overview-charts">
              <section className="hairline-panel">
                <h2 className="panel-heading">Request activity</h2>
                {traffic.data ? <RequestTimeseries points={traffic.data} /> : <DataState {...traffic} retry={reload} />}
              </section>
              <PathDistribution data={overview.data} />
            </div>
          ) : <section className="hairline-panel"><DataState empty /></section>}
        </>
      ) : <section className="hairline-panel"><DataState {...overview} retry={reload} /></section>}
      <section className="hairline-panel mt-4">
        <h2 className="panel-heading">Recent requests</h2>
        {logs.data?.items.length ? <RequestTable rows={logs.data.items} /> :
          logs.loading || logs.error ? <DataState {...logs} retry={reload} /> :
          <p className="p-5 text-on-surface-variant">No requests recorded yet.</p>}
      </section>
    </>
  );
}
