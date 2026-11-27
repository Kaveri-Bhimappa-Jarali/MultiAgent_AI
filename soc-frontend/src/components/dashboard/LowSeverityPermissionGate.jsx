/**
 * LowSeverityPermissionGate – soc-frontend permission popup.
 * Polls /api/responses for PENDING_APPROVAL LOW/MEDIUM actions
 * and also listens to the WebSocket for RESPONSE_ACTION_UPDATED.
 * Shows a dismissible modal card requiring analyst Allow or Dismiss.
 */
import React, { useEffect, useState, useRef, useCallback } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { ShieldAlert, CheckCircle2, X, AlertTriangle, Loader2, Clock } from 'lucide-react'
import { api } from '../../api/client'

const SEV_COLOR = { LOW: 'text-blue-300', MEDIUM: 'text-amber-300' }
const SEV_BG    = { LOW: 'bg-blue-500/10 border-blue-500/35', MEDIUM: 'bg-amber-500/10 border-amber-500/35' }

export function LowSeverityPermissionGate() {
  const [queue, setQueue] = useState([])
  const [busy, setBusy] = useState(false)
  const wsRef = useRef(null)
  const seenRef = useRef(new Set())

  const enqueue = useCallback((r) => {
    if (!r?.action_id) return
    if (seenRef.current.has(r.action_id)) return
    if (r.status !== 'PENDING_APPROVAL' || !r.requires_approval) return
    if (r.severity !== 'LOW' && r.severity !== 'MEDIUM') return
    seenRef.current.add(r.action_id)
    setQueue(prev => [...prev, {
      action_id: r.action_id,
      action_type: r.action_type || 'RESPONSE',
      target: r.target || 'Unknown Target',
      severity: r.severity,
      risk_score: r.risk_score,
      description: r.description || r.reason || '',
      incident_id: r.incident_id,
      recommended_by: r.recommended_by || 'AI Agent',
    }])
  }, [])

  // Poll backend for existing pending low/medium responses
  useEffect(() => {
    async function poll() {
      try {
        const list = await api.getResponses('PENDING_APPROVAL')
        if (Array.isArray(list)) list.forEach(enqueue)
      } catch {}
    }
    poll()
    const t = setInterval(poll, 15000)
    return () => clearInterval(t)
  }, [enqueue])

  // WebSocket listener
  useEffect(() => {
    const ws = api.connectWebSocket((msg) => {
      if (msg?.type === 'RESPONSE_ACTION_UPDATED') enqueue(msg.data || msg)
    })
    wsRef.current = ws
    return () => {
      if (ws && ws.readyState === WebSocket.OPEN) ws.close()
    }
  }, [enqueue])

  const current = queue[0] ?? null

  const handleAllow = useCallback(async () => {
    if (!current || busy) return
    setBusy(true)
    try { await api.allowResponse(current.action_id) } catch (e) { console.warn(e) }
    finally { setBusy(false); setQueue(prev => prev.slice(1)) }
  }, [current, busy])

  const handleDismiss = useCallback(async () => {
    if (!current || busy) return
    setBusy(true)
    try { await api.denyResponse(current.action_id, 'Analyst dismissed: threat below autonomous threshold') }
    catch (e) { console.warn(e) }
    finally { setBusy(false); setQueue(prev => prev.slice(1)) }
  }, [current, busy])

  return (
    <AnimatePresence>
      {current && (
        <motion.div
          key="gate-backdrop"
          className="fixed inset-0 z-[70] flex items-end sm:items-center justify-center p-4"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
        >
          {/* Backdrop */}
          <div className="absolute inset-0 bg-black/55 backdrop-blur-sm" onClick={handleDismiss} />

          {/* Card */}
          <motion.div
            key="gate-card"
            initial={{ y: 32, opacity: 0 }}
            animate={{ y: 0, opacity: 1 }}
            exit={{ y: 32, opacity: 0 }}
            transition={{ type: 'spring', stiffness: 320, damping: 28 }}
            className={`relative w-full max-w-md rounded-2xl border p-6 shadow-2xl ${SEV_BG[current.severity] || 'bg-[#0d1117] border-[#1e2736]'}`}
          >
            {/* Header */}
            <div className="flex items-center justify-between mb-4">
              <div className="flex items-center gap-2">
                <div className={`w-9 h-9 rounded-xl flex items-center justify-center ${SEV_BG[current.severity] || ''}`}>
                  <ShieldAlert className={`w-5 h-5 ${SEV_COLOR[current.severity] || 'text-slate-300'}`} />
                </div>
                <div>
                  <p className={`text-sm font-bold ${SEV_COLOR[current.severity] || 'text-white'}`}>Analyst Approval Required</p>
                  <p className="text-[10px] font-mono text-slate-400">Threat below autonomous-action threshold</p>
                </div>
              </div>
              <span className={`text-[10px] font-bold font-mono px-2 py-0.5 rounded-full border ${SEV_BG[current.severity]} ${SEV_COLOR[current.severity]}`}>
                {current.severity}
              </span>
            </div>

            {/* Detail grid */}
            <div className="p-3 rounded-xl bg-black/30 border border-white/5 space-y-2 mb-3">
              {[
                ['Action Type', current.action_type, 'text-white'],
                ['Target', current.target, 'text-sky-300'],
                current.risk_score !== undefined && ['Risk Score', `${current.risk_score}/100`, current.risk_score > 50 ? 'text-amber-300' : 'text-emerald-300'],
                current.incident_id && ['Incident', current.incident_id.slice(0, 16) + '…', 'text-slate-400'],
              ].filter(Boolean).map(([label, val, cls]) => (
                <div key={label} className="flex items-center justify-between text-xs font-mono">
                  <span className="text-slate-500">{label}</span>
                  <span className={`font-semibold ${cls}`}>{val}</span>
                </div>
              ))}
            </div>

            {current.description && (
              <p className="text-xs text-slate-400 leading-relaxed mb-3">{current.description}</p>
            )}

            <div className="flex items-center gap-1.5 text-[10px] font-mono text-slate-500 mb-4">
              <AlertTriangle className="w-3 h-3 text-amber-400" />
              <span>Recommended by {current.recommended_by}</span>
              {queue.length > 1 && (
                <span className="ml-auto px-1.5 py-0.5 rounded bg-white/5 text-slate-500 flex items-center gap-1">
                  <Clock className="w-3 h-3" />
                  <span>+{queue.length - 1} more</span>
                </span>
              )}
            </div>

            {/* Buttons */}
            <div className="flex gap-3">
              <button
                onClick={handleAllow}
                disabled={busy}
                className="flex-1 py-2.5 rounded-xl font-semibold text-sm flex items-center justify-center gap-2 bg-emerald-500/15 text-emerald-300 border border-emerald-500/35 hover:bg-emerald-500/25 transition disabled:opacity-60"
              >
                {busy ? <Loader2 className="w-4 h-4 animate-spin" /> : <CheckCircle2 className="w-4 h-4" />}
                Allow &amp; Execute
              </button>
              <button
                onClick={handleDismiss}
                disabled={busy}
                className="flex-1 py-2.5 rounded-xl font-semibold text-sm flex items-center justify-center gap-2 bg-white/5 text-slate-400 border border-[#1e2736] hover:border-rose-500/40 hover:text-rose-300 transition disabled:opacity-60"
              >
                <X className="w-4 h-4" />
                Dismiss
              </button>
            </div>
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  )
}
