import React, { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { motion } from 'framer-motion'
import { Activity, AlertTriangle, ArrowRight, Bot, Clock, ShieldAlert, Sparkles } from 'lucide-react'
import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { api } from '../api/client'
import { VMReporting } from '../components/dashboard/VMReporting'
import { formatSocTimestamp } from '../utils/timestamps'

const metrics = [
  ['total_events', 'Event records', Activity, 'border-t-cyan-400/70', 'text-cyan-300 bg-cyan-500/10 border-cyan-500/20'],
  ['open_incidents', 'Open incidents', AlertTriangle, 'border-t-amber-400/70', 'text-amber-300 bg-amber-500/10 border-amber-500/20'],
  ['critical_high_incidents', 'High and critical incidents', ShieldAlert, 'border-t-rose-400/70', 'text-rose-300 bg-rose-500/10 border-rose-500/20'],
  ['actions_pending_approval', 'Pending responses', Clock, 'border-t-violet-400/70', 'text-violet-300 bg-violet-500/10 border-violet-500/20'],
]
const shell = 'rounded-xl border border-slate-800/90 bg-[#121d2e]/95 p-5 shadow-sm transition-colors hover:border-slate-700'
const time = value => value ? formatSocTimestamp(value) : 'Unavailable'

function severityBadge(severity) {
  const level = (severity || '').toUpperCase()
  if (level === 'CRITICAL') return 'soc-badge-critical'
  if (level === 'HIGH') return 'soc-badge-high'
  if (level === 'MEDIUM') return 'soc-badge-medium'
  if (level === 'LOW') return 'soc-badge-low'
  return 'border border-slate-700 bg-slate-800 text-slate-300 px-2 py-0.5 rounded-full text-xs font-medium'
}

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

  return (
    <div className="space-y-5 p-4 sm:p-8">
      <motion.header
        initial={{ opacity: 0, y: -8 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.3 }}
        className="flex flex-wrap items-start justify-between gap-3"
      >
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-white sm:text-3xl">Security operations</h1>
          <p className="mt-1 text-sm text-slate-400">Telemetry, findings, and incidents recorded by the SOC.</p>
        </div>
        <div className="flex flex-col items-end gap-1 text-sm text-slate-300">
          <span className={`inline-flex items-center gap-2 rounded-full border px-3 py-1 text-xs font-medium ${
            error
              ? 'border-amber-500/30 bg-amber-500/10 text-amber-200'
              : summary
              ? 'border-emerald-500/30 bg-emerald-500/10 text-emerald-300'
              : 'border-slate-700 bg-slate-800/60 text-slate-400'
          }`}>
            <span className="relative flex h-2 w-2" aria-hidden="true">
              {!error && summary && <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-emerald-400 opacity-70" />}
              <span className={`relative inline-flex h-2 w-2 rounded-full ${error ? 'bg-amber-400' : summary ? 'bg-emerald-400' : 'bg-slate-500'}`} />
            </span>
            {error ? 'Summary unavailable' : summary ? 'SOC responding' : 'Connecting…'}
          </span>
          {updated && <p className="font-mono text-[11px] text-slate-400">Last updated {time(updated)}</p>}
        </div>
      </motion.header>

      {error && (
        <p role="alert" className="rounded-lg border border-amber-500/30 bg-amber-500/10 p-3 text-sm text-amber-200">
          {error} Displayed data is from the last successful refresh.
        </p>
      )}

      <VMReporting />

      <dl className="grid grid-cols-2 gap-3 xl:grid-cols-4">
        {metrics.map(([id, label, Icon, topBorder, iconTone], idx) => (
          <motion.div
            key={id}
            initial={{ opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.3, delay: idx * 0.05 }}
            whileHover={{ y: -2 }}
            className={`${shell} border-t-2 ${topBorder}`}
          >
            <div className="flex items-center justify-between gap-2">
              <dt className="text-sm text-slate-400">{label}</dt>
              <span className={`flex h-8 w-8 items-center justify-center rounded-lg border ${iconTone}`}>
                <Icon size={15} aria-hidden="true" />
              </span>
            </div>
            <dd className="mt-2 text-2xl font-semibold tabular-nums text-white sm:text-3xl">
              {summary?.metrics?.[id]?.toLocaleString() ?? '—'}
            </dd>
          </motion.div>
        ))}
      </dl>

      <div className="grid gap-4 lg:grid-cols-[minmax(0,1.5fr)_minmax(0,1fr)]">
        <motion.section
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.35, delay: 0.15 }}
          className={shell}
        >
          <div className="flex items-center justify-between gap-2">
            <h2 className="font-semibold text-white">Event activity</h2>
            <span className="font-mono text-[11px] text-slate-400">Live bucket volume</span>
          </div>
          {chart.length ? (
            <div className="mt-4 h-56 min-w-0" role="img" aria-label="Persisted event volume by time bucket">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={chart} margin={{ top: 5, right: 12, bottom: 0, left: -24 }}>
                  <defs>
                    <linearGradient id="socEventFill" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#22d3ee" stopOpacity={0.35} />
                      <stop offset="95%" stopColor="#22d3ee" stopOpacity={0.02} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid vertical={false} stroke="#2a3748" strokeDasharray="3 3" />
                  <XAxis dataKey="hour" tick={{ fill: '#a5b4ca', fontSize: 11 }} />
                  <YAxis allowDecimals={false} tick={{ fill: '#a5b4ca', fontSize: 11 }} />
                  <Tooltip contentStyle={{ background: '#0e1726', border: '1px solid #334155', borderRadius: '8px', color: '#fff' }} />
                  <Area name="Events" type="monotone" dataKey="events_count" stroke="#22d3ee" fill="url(#socEventFill)" strokeWidth={2} isAnimationActive={true} />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <p className="mt-3 text-sm text-slate-400">Event trend data unavailable.</p>
          )}
        </motion.section>

        <motion.section
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.35, delay: 0.2 }}
          className={shell}
        >
          <div className="flex justify-between gap-2">
            <h2 className="font-semibold text-white">Recent incidents</h2>
            <Link className="inline-flex items-center gap-1 text-sm text-cyan-300 hover:text-cyan-200" to="/incidents">
              All incidents <ArrowRight size={13} aria-hidden="true" />
            </Link>
          </div>
          {summary?.recent_critical_incidents?.length ? (
            <ul className="mt-3 divide-y divide-slate-800/80">
              {summary.recent_critical_incidents.map(item => (
                <li key={item.incident_id} className="py-3 text-sm transition-colors hover:bg-slate-800/20">
                  <div className="flex items-start justify-between gap-2">
                    <Link className="font-medium text-slate-100 hover:text-cyan-300" to={`/incidents/${item.incident_id}`}>
                      {item.title}
                    </Link>
                    <span className={severityBadge(item.severity)}>{item.severity}</span>
                  </div>
                  <p className="mt-1 font-mono text-xs text-slate-400">{item.status} · {time(item.created_at)}</p>
                </li>
              ))}
            </ul>
          ) : (
            <p className="mt-3 text-sm text-slate-400">{summary ? 'No incidents recorded.' : 'Incident data unavailable.'}</p>
          )}
        </motion.section>
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <motion.section
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.35, delay: 0.25 }}
          className={shell}
        >
          <div className="flex justify-between gap-2">
            <h2 className="flex items-center gap-2 font-semibold text-white">
              <Sparkles size={15} className="text-violet-300" aria-hidden="true" />
              Recent agent findings
            </h2>
            <Link className="inline-flex items-center gap-1 text-sm text-cyan-300 hover:text-cyan-200" to="/agents">
              Agent findings <ArrowRight size={13} aria-hidden="true" />
            </Link>
          </div>
          {findings === null && <p className="mt-3 text-sm text-slate-400">Findings unavailable.</p>}
          {findings?.length === 0 && <p className="mt-3 text-sm text-slate-400">No agent findings recorded.</p>}
          {findings?.length > 0 && (
            <>
              <p className="mt-2 text-xs text-slate-400">
                Last {findings.length} findings · {Object.entries(counts).map(([level, count]) => `${count} ${level.toLowerCase()}`).join(' · ')}
              </p>
              <ul className="mt-2 divide-y divide-slate-800/80">
                {findings.slice(0, 6).map(item => (
                  <li key={item.finding_id} className="flex items-start justify-between gap-3 py-3 text-sm">
                    <div className="min-w-0">
                      <p className="truncate font-medium text-slate-100">{item.title}</p>
                      <p className="text-xs text-slate-400">{item.agent_name}</p>
                    </div>
                    <span className={`shrink-0 ${severityBadge(item.severity)}`}>{item.severity}</span>
                  </li>
                ))}
              </ul>
            </>
          )}
        </motion.section>

        <motion.section
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.35, delay: 0.3 }}
          className={shell}
        >
          <div className="flex justify-between gap-2">
            <h2 className="flex items-center gap-2 font-semibold text-white">
              <Bot size={15} className="text-cyan-300" aria-hidden="true" />
              Agent processing
            </h2>
            <Link className="inline-flex items-center gap-1 text-sm text-cyan-300 hover:text-cyan-200" to="/pipeline">
              Open pipeline <ArrowRight size={13} aria-hidden="true" />
            </Link>
          </div>
          {!summary?.agent_health?.length && <p className="mt-3 text-sm text-slate-400">Agent status unavailable.</p>}
          <ul className="mt-2 divide-y divide-slate-800/80">
            {summary?.agent_health?.map(agent => {
              const notRun = agent.last_run === 'Not yet run'
              const isRunning = agent.status === 'RUNNING'
              return (
                <li key={agent.name} className="flex flex-wrap items-center justify-between gap-x-3 py-2.5 text-sm">
                  <span className="text-slate-200">{agent.name}</span>
                  <span className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 font-mono text-xs ${
                    isRunning
                      ? 'bg-cyan-500/15 text-cyan-300'
                      : notRun
                      ? 'bg-slate-800 text-slate-400'
                      : 'bg-emerald-500/10 text-emerald-300'
                  }`}>
                    <span className={`h-1.5 w-1.5 rounded-full ${isRunning ? 'bg-cyan-400 animate-ping' : notRun ? 'bg-slate-500' : 'bg-emerald-400'}`} />
                    {notRun ? 'No run recorded' : agent.status}
                  </span>
                </li>
              )
            })}
          </ul>
        </motion.section>
      </div>
    </div>
  )
}
