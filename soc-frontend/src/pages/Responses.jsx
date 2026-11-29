import React, { useEffect, useState } from 'react'
import { Link, useOutletContext } from 'react-router-dom'
import { RefreshCw, RotateCcw, ShieldCheck } from 'lucide-react'
import { api } from '../api/client'
import { formatSocTimestamp } from '../utils/timestamps'

const canDecide = action => ['RECOMMENDED', 'PENDING_APPROVAL', 'SIMULATED'].includes(action.status)
const state = action => {
  if (action.status === 'DISMISSED') return 'Denied'
  if (action.status === 'PENDING_VERIFICATION' && action.execution_result?.execution_dispatched) return 'Dispatched · awaiting verification'
  return action.status.replaceAll('_', ' ').toLowerCase()
}

export function Responses() {
  const { user } = useOutletContext()
  const admin = user.role === 'SOC Admin'
  const [actions, setActions] = useState([])
  const [verifications, setVerifications] = useState([])
  const [selectedId, select] = useState(null)
  const [history, setHistory] = useState(null)
  const [mode, setMode] = useState(null)
  const [tab, setTab] = useState('actions')
  const [error, setError] = useState('')
  const [status, setStatus] = useState('')
  const [reason, setReason] = useState('')
  const [busy, setBusy] = useState(false)
  const [loading, setLoading] = useState(true)
  const selected = actions.find(action => action.action_id === selectedId)

  async function load() {
    setLoading(true)
    try {
      const [next, checks, inventory] = await Promise.all([api.getResponses(), api.getVerifications(), api.getVMNodes()])
      setActions(next)
      setVerifications(checks)
      setMode(inventory.deployment_mode)
      if (!selectedId && next.length) select(next[0].action_id)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { load() }, [])

  useEffect(() => {
    if (!selectedId) return
    let current = true
    setReason('')
    setHistory(null)
    api.getResponseHistory(selectedId).then(rows => { if (current) setHistory(rows) })
      .catch(err => { if (current) setError(err.message) })
    return () => { current = false }
  }, [selectedId])

  async function apply(operation, success) {
    setBusy(true)
    setError('')
    setStatus('')
    try {
      await operation()
      setStatus(success)
      await load()
      if (selectedId) setHistory(await api.getResponseHistory(selectedId))
      setReason('')
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  const activeBlockCount = actions.filter(
    a => a.action_type === 'BLOCK_IP' && ['APPROVED', 'EXECUTED', 'PENDING_VERIFICATION', 'VERIFIED'].includes(a.status)
  ).length

  const buttonClass = 'rounded-md border border-slate-600 px-3 py-2 text-sm hover:bg-slate-800 disabled:opacity-50'
  return <section className="space-y-5 p-4 sm:p-8">
    <header className="flex flex-wrap items-start justify-between gap-3 border-b border-slate-800 pb-4">
      <div>
        <h1 className="flex items-center gap-2 text-2xl font-semibold text-white"><ShieldCheck className="text-cyan-300" aria-hidden="true" /> Responses</h1>
        <p className="mt-1 text-sm text-slate-400">Review incident evidence, record decisions, and inspect verification results.</p>
      </div>
      <div className="flex flex-wrap items-center gap-2">
        {admin && (
          <button
            type="button"
            disabled={loading || busy || activeBlockCount === 0}
            onClick={() => apply(() => api.resetBlocks(), 'All active IP blocks have been reset.')}
            className="inline-flex items-center gap-2 rounded-md border border-amber-500/40 bg-amber-500/10 px-3 py-2 text-sm font-medium text-amber-200 transition-colors hover:bg-amber-500/20 disabled:opacity-45"
          >
            <RotateCcw size={15} aria-hidden="true" />
            Reset All Blocks ({activeBlockCount})
          </button>
        )}
        <button type="button" onClick={() => { setError(''); load() }} disabled={loading || busy} className={`${buttonClass} inline-flex items-center gap-2`}>
          <RefreshCw size={15} aria-hidden="true" /> Refresh
        </button>
      </div>
    </header>
    {!admin && <p className="text-sm text-amber-200">Signed in as {user.role}. An SOC Admin can approve or deny actions.</p>}
    {error && <p role="alert" className="rounded-lg border border-rose-500/30 bg-rose-500/10 p-3 text-sm text-rose-200">{error}</p>}
    {status && <p role="status" className="text-sm text-emerald-300">{status}</p>}
    <div className="flex gap-2" aria-label="Response records">
      <button aria-pressed={tab === 'actions'} className={buttonClass} onClick={() => setTab('actions')}>Actions ({actions.length})</button>
      <button aria-pressed={tab === 'verification'} className={buttonClass} onClick={() => setTab('verification')}>Verifications ({verifications.length})</button>
    </div>
    {tab === 'actions' ? <div className="grid gap-4 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.4fr)]">
      <div className="overflow-hidden rounded-xl border border-slate-800 bg-[#121d2e]">
        {loading && !actions.length && <p className="p-4 text-sm text-slate-400">Loading actions…</p>}
        {!loading && !error && !actions.length && <p className="p-4 text-sm text-slate-400">No response actions have been recorded.</p>}
        <ul className="divide-y divide-slate-800">{actions.map(action => <li key={action.action_id}>
          <button aria-pressed={action.action_id === selectedId} disabled={busy} onClick={() => select(action.action_id)}
            className={`flex w-full flex-wrap items-center justify-between gap-2 p-4 text-left hover:bg-slate-800 ${action.action_id === selectedId ? 'bg-slate-800' : ''}`}>
            <span><span className="block text-sm font-medium">{action.action_type.replaceAll('_', ' ')}</span><span className="break-all font-mono text-xs text-slate-400">{action.target_value}</span></span>
            <span className="text-xs text-cyan-200">{state(action)}</span>
          </button>
        </li>)}</ul>
      </div>
      {selected && <article className="space-y-4 rounded-xl border border-slate-800 bg-[#121d2e] p-4 sm:p-6">
        <div className="flex flex-wrap items-start justify-between gap-2">
          <div><h2 className="font-semibold text-white">{selected.action_type.replaceAll('_', ' ')}</h2><p className="break-all font-mono text-xs text-slate-400">{selected.action_id} · {selected.target_value}</p></div>
          <span className="rounded-full border border-cyan-400/25 px-3 py-1 text-xs text-cyan-200">{state(selected)}</span>
        </div>
        <dl className="space-y-3 text-sm">
          <div><dt className="text-slate-400">Incident</dt><dd><Link className="text-cyan-300 underline" to={`/incidents/${selected.incident_id}`}>{selected.incident_id} · open evidence</Link></dd></div>
          <div><dt className="text-slate-400">Recommendation</dt><dd>{selected.reason || 'Unavailable'}</dd></div>
          <div><dt className="text-slate-400">Expected effect</dt><dd>{selected.expected_effect || 'Unavailable'}</dd></div>
          {selected.approved_by && <div><dt className="text-slate-400">Approval</dt><dd>{selected.approved_by} · {formatSocTimestamp(selected.approved_at)}</dd></div>}
          {selected.execution_result?.proposed_action && <div><dt className="text-slate-400">Simulation result</dt><dd>{selected.execution_result.proposed_action}</dd></div>}
        </dl>
        {admin && canDecide(selected) && <label className="block text-sm">Decision reason (optional)
          <textarea maxLength={1000} value={reason} onChange={event => setReason(event.target.value)} rows={2}
            className="mt-1 block w-full rounded-md border border-slate-600 bg-slate-950 p-2" />
        </label>}
        <div className="flex flex-wrap gap-2">
          {admin && canDecide(selected) && <>
            <button disabled={busy} className={buttonClass} onClick={() => apply(() => api.approveResponse(selectedId, reason), 'Action approved. No response was dispatched.')}>Approve</button>
            <button disabled={busy} className={buttonClass} onClick={() => apply(() => api.denyResponse(selectedId, reason), 'Action denied.')}>Deny</button>
          </>}
          {(canDecide(selected) || selected.status === 'APPROVED') && <button disabled={busy} className={buttonClass}
            onClick={() => apply(() => api.simulateResponse(selectedId), 'Simulation recorded.')}>Simulate</button>}
          {admin && selected.status === 'APPROVED' && mode && mode !== 'docker' && <button disabled={busy} className={buttonClass}
            onClick={() => apply(() => api.executeResponse(selectedId, false), 'Response request dispatched. Check the execution state.')}>Dispatch</button>}
          {admin && (['EXECUTED', 'PENDING_VERIFICATION', 'SIMULATED'].includes(selected.status) || (selected.status === 'APPROVED' && selected.execution_result?.is_simulation)) && <button disabled={busy} className={buttonClass}
            onClick={() => apply(() => api.verifyResponse(selectedId), 'Verification record updated.')}>Verify</button>}
          {admin && ['APPROVED', 'EXECUTED', 'PENDING_VERIFICATION', 'VERIFIED'].includes(selected.status) && (
            <button disabled={busy} className="rounded-md border border-amber-500/40 bg-amber-500/10 px-3 py-2 text-sm text-amber-200 hover:bg-amber-500/20 disabled:opacity-50"
              onClick={() => apply(() => api.rollbackResponse(selectedId, reason), 'Block rolled back.')}>
              Reset / Unblock
            </button>
          )}
        </div>
        {mode === 'docker' && <p className="text-xs text-slate-400">Docker collectors support telemetry and response simulation.</p>}
        <section className="border-t border-slate-800 pt-4">
          <h3 className="font-medium">Decision and execution history</h3>
          {history?.length === 0 && <p className="mt-2 text-sm text-slate-400">No audit records for this action.</p>}
          <ol className="mt-2 space-y-2">{history?.map(item => <li key={item.id} className="text-sm">
            <p>{item.action.replaceAll('_', ' ').toLowerCase()} · {item.actor} · {item.status.toLowerCase()}</p>
            <p className="text-xs text-slate-400">{formatSocTimestamp(item.timestamp)}{item.reason ? ` · ${item.reason}` : ''}</p>
          </li>)}</ol>
        </section>
      </article>}
    </div> : <ul className="divide-y divide-slate-800 rounded-xl border border-slate-800 bg-[#121d2e]">
      {verifications.length ? verifications.map(check => <li key={check.verification_id} className="space-y-1 p-4">
        <p className="text-sm font-semibold">{check.action_id} · {check.verification_status}</p>
        <p className="text-sm text-slate-300">{check.evidence_summary}</p>
        <p className="text-xs text-slate-400">{check.observed_events_count} observed events · {formatSocTimestamp(check.verified_at)}</p>
      </li>) : <li className="p-4 text-sm text-slate-400">No verification records available.</li>}
    </ul>}
  </section>
}
