import React, { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { api } from '../api/client'
import { VMReporting } from '../components/dashboard/VMReporting'
import { formatSocTimestamp } from '../utils/timestamps'

const metrics = [
  ['total_events', 'Event records'],
  ['open_incidents', 'Open incidents'],
  ['critical_high_incidents', 'High and critical incidents'],
  ['actions_pending_approval', 'Pending responses'],
]
const shell = 'rounded-xl border border-slate-800 bg-[#121d2e] p-5'
const time = value => value ? formatSocTimestamp(value) : 'Unavailable'

export function Dashboard() {
  const [summary, setSummary] = useState(null)
  const [findings, setFindings] = useState(null)
  const [error, setError] = useState('')
  const [updated, setUpdated] = useState(null)

  useEffect(() => {
    let current = true
    let timer
    async function refresh() {
      try {
        const next = await api.getDashboardSummary()
        const recent = await api.getAgentFindings(20).catch(() => null)
        if (current) {
          setSummary(next)
          setFindings(recent)
          setUpdated(new Date())
          setError('')
        }
      } catch {
        if (current) setError('Could not refresh the SOC summary.')
      } finally {
        if (current) timer = setTimeout(refresh, 5000)
      }
    }
    refresh()
    return () => { current = false; clearTimeout(timer) }
  }, [])

  const counts = (findings || []).reduce((result, item) => {
    result[item.severity || 'Unspecified'] = (result[item.severity || 'Unspecified'] || 0) + 1
    return result
  }, {})
  const chart = summary?.event_trends?.map(row => ({
    ...row, hour: typeof row.timestamp === 'string' ? row.timestamp.split(',').at(-1).trim() : '',
  })) || []

  return <div className="space-y-5 p-4 sm:p-8">
    <header className="flex flex-wrap items-start justify-between gap-3">
      <div><h1 className="text-2xl font-semibold text-white sm:text-3xl">Security operations</h1>
        <p className="mt-1 text-sm text-slate-400">Telemetry, findings, and incidents recorded by the SOC.</p></div>
      <div className="text-sm text-slate-300">
        <p className={error ? 'text-amber-200' : summary ? 'text-emerald-300' : 'text-slate-400'}>{error ? 'Summary unavailable' : summary ? 'SOC responding' : 'Connecting…'}</p>
        {updated && <p className="text-xs text-slate-400">Last updated {time(updated)}</p>}
      </div>
    </header>
    {error && <p role="alert" className="rounded-lg bg-amber-500/10 p-3 text-sm text-amber-200">{error} Displayed data is from the last successful refresh.</p>}
    <VMReporting />
    <dl className="grid grid-cols-2 gap-3 xl:grid-cols-4">
      {metrics.map(([id, label]) => <div key={id} className={shell}>
        <dt className="text-sm text-slate-400">{label}</dt>
        <dd className="mt-2 text-2xl font-semibold tabular-nums text-white">{summary?.metrics?.[id]?.toLocaleString() ?? '—'}</dd>
      </div>)}
    </dl>
    <div className="grid gap-4 lg:grid-cols-[minmax(0,1.5fr)_minmax(0,1fr)]">
      <section className={shell}>
        <h2 className="font-semibold text-white">Event activity</h2>
        {chart.length ? <div className="mt-4 h-56 min-w-0" role="img" aria-label="Persisted event volume by time bucket">
          <ResponsiveContainer width="100%" height="100%"><AreaChart data={chart} margin={{ top: 5, right: 12, bottom: 0, left: -24 }}>
            <CartesianGrid vertical={false} stroke="#2a3748" />
            <XAxis dataKey="hour" tick={{ fill: '#a5b4ca', fontSize: 11 }} />
            <YAxis allowDecimals={false} tick={{ fill: '#a5b4ca', fontSize: 11 }} />
            <Tooltip contentStyle={{ background: '#121d2e', border: '1px solid #475569', color: '#fff' }} />
            <Area name="Events" dataKey="events_count" stroke="#67e8f9" fill="#164e63" strokeWidth={2} isAnimationActive={false} />
          </AreaChart></ResponsiveContainer>
        </div> : <p className="mt-3 text-sm text-slate-400">Event trend data unavailable.</p>}
      </section>
      <section className={shell}>
        <div className="flex justify-between gap-2"><h2 className="font-semibold text-white">Recent incidents</h2><Link className="text-sm text-cyan-300" to="/incidents">All incidents</Link></div>
        {summary?.recent_critical_incidents?.length ? <ul className="mt-2 divide-y divide-slate-800">
          {summary.recent_critical_incidents.map(item => <li key={item.incident_id} className="py-3 text-sm">
            <Link className="font-medium text-slate-100 hover:text-cyan-300" to={`/incidents/${item.incident_id}`}>{item.title}</Link>
            <p className="mt-1 text-xs text-slate-400">{item.severity} · {item.status} · {time(item.created_at)}</p>
          </li>)}</ul> : <p className="mt-3 text-sm text-slate-400">{summary ? 'No incidents recorded.' : 'Incident data unavailable.'}</p>}
      </section>
    </div>
    <div className="grid gap-4 lg:grid-cols-2">
      <section className={shell}>
        <div className="flex justify-between gap-2"><h2 className="font-semibold text-white">Recent agent findings</h2><Link className="text-sm text-cyan-300" to="/agents">Agent findings</Link></div>
        {findings === null && <p className="mt-3 text-sm text-slate-400">Findings unavailable.</p>}
        {findings?.length === 0 && <p className="mt-3 text-sm text-slate-400">No agent findings recorded.</p>}
        {findings?.length > 0 && <>
          <p className="mt-2 text-xs text-slate-400">Last {findings.length} findings · {Object.entries(counts).map(([level, count]) => `${count} ${level.toLowerCase()}`).join(' · ')}</p>
          <ul className="mt-2 divide-y divide-slate-800">{findings.slice(0, 6).map(item => <li key={item.finding_id} className="py-3 text-sm">
            <p>{item.title}</p><p className="text-xs text-slate-400">{item.agent_name} · {item.severity}</p>
          </li>)}</ul>
        </>}
      </section>
      <section className={shell}>
        <div className="flex justify-between gap-2"><h2 className="font-semibold text-white">Agent processing</h2><Link className="text-sm text-cyan-300" to="/pipeline">Open pipeline</Link></div>
        {!summary?.agent_health?.length && <p className="mt-3 text-sm text-slate-400">Agent status unavailable.</p>}
        <ul className="mt-2 divide-y divide-slate-800">{summary?.agent_health?.map(agent => <li key={agent.name} className="flex flex-wrap justify-between gap-x-3 py-2 text-sm">
          <span>{agent.name}</span><span className="text-slate-400">{agent.last_run === 'Not yet run' ? 'No run recorded' : agent.status}</span>
        </li>)}</ul>
      </section>
    </div>
  </div>
}
