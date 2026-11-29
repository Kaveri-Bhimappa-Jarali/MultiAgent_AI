import React, { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { AnimatePresence, motion } from 'framer-motion'
import { AlertTriangle, BellRing, Check, ShieldAlert, X } from 'lucide-react'
import { api } from '../../api/client'

export function ApprovalNotificationPing() {
  const [pings, setPings] = useState([])
  const [busyId, setBusyId] = useState(null)
  const dismissedRef = useRef(new Set())

  const enqueuePing = item => {
    if (!item?.action_id || dismissedRef.current.has(item.action_id)) return
    setPings(prev => {
      if (prev.some(p => p.action_id === item.action_id)) return prev
      return [item, ...prev].slice(0, 3)
    })
  }

  useEffect(() => {
    let mounted = true

    async function pollPending() {
      try {
        const res = await api.getResponses('PENDING_APPROVAL')
        const list = Array.isArray(res) ? res : (res?.actions || [])
        if (!mounted) return
        list.slice(0, 3).forEach(act => {
          enqueuePing({
            action_id: act.action_id,
            incident_id: act.incident_id,
            action_type: act.action_type,
            target_value: act.target_value,
            reason: act.reason,
            low_confidence: /low confidence/i.test(act.reason || ''),
          })
        })
      } catch {
        // Ignore transient polling failures
      }
    }

    pollPending()
    const timer = setInterval(pollPending, 8000)

    const ws = api.connectWebSocket(msg => {
      if (!mounted || !msg || typeof msg !== 'object') return
      if (msg.type === 'RESPONSE_APPROVAL_NEEDED' && msg.data?.action_id) {
        enqueuePing(msg.data)
      }
    })

    return () => {
      mounted = false
      clearInterval(timer)
      if (ws && typeof ws.close === 'function') ws.close()
    }
  }, [])

  const dismiss = actionId => {
    dismissedRef.current.add(actionId)
    setPings(prev => prev.filter(p => p.action_id !== actionId))
  }

  const approve = async item => {
    setBusyId(item.action_id)
    try {
      await api.approveResponse(item.action_id, 'Approved via SOC side notification ping')
      dismiss(item.action_id)
    } catch {
      // Leave visible if approval failed
    } finally {
      setBusyId(null)
    }
  }

  if (!pings.length) return null

  return (
    <aside
      aria-label="Response approval notifications"
      className="pointer-events-none fixed bottom-4 right-4 z-50 flex w-80 max-w-[calc(100vw-2rem)] flex-col gap-3 sm:w-96"
    >
      <AnimatePresence initial={false}>
        {pings.map(item => (
          <motion.div
            key={item.action_id}
            initial={{ opacity: 0, x: 48, scale: 0.96 }}
            animate={{ opacity: 1, x: 0, scale: 1 }}
            exit={{ opacity: 0, x: 48, scale: 0.96 }}
            transition={{ type: 'spring', stiffness: 360, damping: 28 }}
            className="pointer-events-auto relative overflow-hidden rounded-xl border border-amber-400/40 bg-[#10192b]/95 p-4 shadow-[0_12px_40px_rgba(0,0,0,0.65)] backdrop-blur-md"
            role="alert"
          >
            <div className="flex items-start gap-3">
              <div className="relative mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border border-amber-400/30 bg-amber-400/15 text-amber-300">
                <span className="absolute -right-1 -top-1 flex h-2.5 w-2.5">
                  <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-amber-400 opacity-80" />
                  <span className="relative inline-flex h-2.5 w-2.5 rounded-full bg-amber-400" />
                </span>
                <BellRing size={17} aria-hidden="true" />
              </div>

              <div className="min-w-0 flex-1">
                <div className="flex items-center justify-between gap-2">
                  <span className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-amber-300">
                    <AlertTriangle size={12} aria-hidden="true" />
                    Approval Needed
                  </span>
                  <button
                    type="button"
                    onClick={() => dismiss(item.action_id)}
                    aria-label="Dismiss notification"
                    className="rounded p-0.5 text-slate-400 transition-colors hover:bg-slate-800 hover:text-white"
                  >
                    <X size={14} />
                  </button>
                </div>

                <p className="mt-1 text-sm font-semibold text-white">
                  {item.action_type?.replaceAll('_', ' ')} · <span className="font-mono text-cyan-300">{item.target_value}</span>
                </p>

                {item.low_confidence && (
                  <span className="mt-1 inline-flex items-center gap-1 rounded border border-violet-400/30 bg-violet-500/15 px-2 py-0.5 text-[11px] font-medium text-violet-200">
                    <ShieldAlert size={11} aria-hidden="true" />
                    Low confidence — human review required
                  </span>
                )}

                <p className="mt-1.5 line-clamp-2 text-xs text-slate-300">{item.reason}</p>

                <div className="mt-3 flex items-center gap-2">
                  <button
                    type="button"
                    disabled={busyId === item.action_id}
                    onClick={() => approve(item)}
                    className="inline-flex items-center gap-1.5 rounded-md bg-emerald-400 px-3 py-1.5 text-xs font-semibold text-[#062218] transition-colors hover:bg-emerald-300 disabled:opacity-50"
                  >
                    <Check size={13} aria-hidden="true" />
                    {busyId === item.action_id ? 'Approving…' : 'Approve'}
                  </button>
                  <Link
                    to="/responses"
                    onClick={() => dismiss(item.action_id)}
                    className="rounded-md border border-slate-700 bg-slate-800/80 px-3 py-1.5 text-xs font-medium text-slate-200 transition-colors hover:border-cyan-400/40 hover:text-white"
                  >
                    Review in SOAR
                  </Link>
                </div>
              </div>
            </div>
          </motion.div>
        ))}
      </AnimatePresence>
    </aside>
  )
}
