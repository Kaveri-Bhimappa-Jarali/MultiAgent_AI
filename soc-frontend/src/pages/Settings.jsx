import React, { useEffect, useState } from 'react'
import { useOutletContext } from 'react-router-dom'
import { Settings as SettingsIcon } from 'lucide-react'
import { api } from '../api/client'
import { formatSocTimestamp } from '../utils/timestamps'

const names = {
  auto_containment_threshold: 'Containment threshold',
  require_human_approval: 'Require human approval',
  dry_run_default: 'Default to simulation',
  max_event_retention_days: 'Event retention days',
  llm_provider: 'LLM provider',
  anomaly_contamination_rate: 'Anomaly contamination rate',
}
const field = 'rounded-md border border-slate-700 bg-slate-950 p-2 text-slate-100'

export function Settings() {
  const { user } = useOutletContext()
  const admin = user.role === 'SOC Admin'
  const [policies, setPolicies] = useState(null)
  const [audit, setAudit] = useState(null)
  const [notice, setNotice] = useState(null)
  const [saving, setSaving] = useState(false)

  async function refresh() {
    setNotice(null)
    const [configuration, records] = await Promise.allSettled([api.getPolicies(), api.getAuditLogs()])
    setPolicies(configuration.status === 'fulfilled' ? configuration.value : null)
    setAudit(records.status === 'fulfilled' ? records.value : null)
    if (configuration.status === 'rejected' || records.status === 'rejected') setNotice({ error: true, text: 'Some settings or audit records could not be loaded.' })
  }

  useEffect(() => { refresh() }, [])

  async function save(event) {
    event.preventDefault()
    setSaving(true)
    try {
      setPolicies(await api.updatePolicies(policies))
      setNotice({ text: 'Runtime preferences saved.' })
    } catch (error) {
      setNotice({ error: true, text: error.message })
    } finally {
      setSaving(false)
    }
  }

  return <main className="space-y-5 p-4 sm:p-8">
    <header className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-800 pb-4">
      <h1 className="flex items-center gap-2 text-2xl font-semibold"><SettingsIcon className="text-cyan-300" /> Settings</h1>
      <button className={field} onClick={refresh}>Refresh</button>
    </header>
    {notice && <p role={notice.error ? 'alert' : 'status'} className={notice.error ? 'text-rose-300' : 'text-emerald-300'}>{notice.text}</p>}
    <section className="space-y-3 rounded-xl border border-slate-800 bg-[#121d2e] p-5">
      <h2 className="font-semibold">Runtime preferences</h2>
      <p className="text-sm text-slate-400">These preferences are stored for the running process. The response engine applies its own execution safeguards.</p>
      {policies ? <form onSubmit={save} className="space-y-4">
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">{Object.entries(policies).map(([name, value]) =>
          <label className="flex flex-col gap-1 text-sm text-slate-300" key={name}>{names[name] || name}
            {typeof value === 'boolean' ? <input type="checkbox" className="h-5 w-5" checked={value} disabled={!admin}
              onChange={e => setPolicies(previous => ({ ...previous, [name]: e.target.checked }))} /> :
              <input className={field} type={typeof value === 'number' ? 'number' : 'text'} step="any" value={value} disabled={!admin}
                onChange={e => setPolicies(previous => ({ ...previous, [name]: typeof value === 'number' ? Number(e.target.value) : e.target.value }))} />}
          </label>)}</div>
        {admin && <button className={field} disabled={saving}>Save preferences</button>}
      </form> : <p className="text-sm text-slate-400">Preferences unavailable.</p>}
    </section>
    <section className="rounded-xl border border-slate-800 bg-[#121d2e] p-5">
      <h2 className="font-semibold">Audit log</h2>
      {!audit ? <p className="mt-3 text-sm text-slate-400">Audit records unavailable.</p> :
        audit.length === 0 ? <p className="mt-3 text-sm text-slate-400">No audit records.</p> :
          <ul className="mt-2 divide-y divide-slate-800">{audit.map(entry => <li key={entry.id} className="py-3 text-sm">
            <p>{entry.action.replaceAll('_', ' ')} · {entry.actor} · {entry.status}</p>
            <p className="text-slate-400">{entry.target_type || '—'} {entry.target_id || ''} · {formatSocTimestamp(entry.timestamp)}</p>
          </li>)}</ul>}
    </section>
  </main>
}
