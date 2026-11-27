/**
 * LiveTerminalLog – Scrolling terminal-style log viewer for soc-frontend.
 * Connects to the backend WebSocket via api.connectWebSocket and displays
 * all INGEST / DETECT / AGENT / INCIDENT / RESPONSE events in real time.
 */
import React, { useEffect, useRef, useState, useCallback } from 'react'
import { Terminal, Trash2, Pause, Play } from 'lucide-react'
import { api } from '../../api/client'

const TYPE_COLOR = {
  INGEST:   'text-sky-300',
  DETECT:   'text-amber-300',
  AGENT:    'text-purple-300',
  INCIDENT: 'text-rose-300',
  RESPONSE: 'text-emerald-300',
  SYSTEM:   'text-slate-500',
}

const TYPE_LABEL = {
  INGEST:   'INGEST  ',
  DETECT:   'DETECT  ',
  AGENT:    'AGENT   ',
  INCIDENT: 'INCIDENT',
  RESPONSE: 'RESPONSE',
  SYSTEM:   'SYSTEM  ',
}

const MAX = 200

function ts() {
  return new Date().toLocaleTimeString('en-IN', { hour12: false, hour: '2-digit', minute: '2-digit', second: '2-digit' })
}
function uid() { return `${Date.now()}-${Math.random().toString(36).slice(2, 7)}` }

export function LiveTerminalLog() {
  const [lines, setLines] = useState([{ id: uid(), ts: ts(), type: 'SYSTEM', text: 'SOC Terminal initialised — waiting for events…' }])
  const [paused, setPaused] = useState(false)
  const pausedRef = useRef(false)
  const bottomRef = useRef(null)
  const wsRef = useRef(null)

  pausedRef.current = paused

  const push = useCallback((type, text) => {
    if (pausedRef.current) return
    setLines(prev => [...prev.slice(-(MAX - 1)), { id: uid(), ts: ts(), type, text }])
  }, [])

  // Auto-scroll
  useEffect(() => {
    if (!paused) bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [lines, paused])

  // WebSocket connection
  useEffect(() => {
    const ws = api.connectWebSocket(
      (msg) => {
        if (!msg || typeof msg !== 'object') return
        const type = msg.type || ''
        const data = msg.data || msg

        if (type === 'EVENT_INGESTED' || msg.event_id) {
          const evt = type === 'EVENT_INGESTED' ? data : msg
          if (!evt?.event_id) return
          const src = evt.source_ip || evt.host || '—'
          const dst = evt.destination_ip || evt.host || '—'
          push('INGEST', `[${(evt.event_id || '????????').slice(0, 8)}] ${(evt.event_type || 'EVENT').toUpperCase()} · ${src} → ${dst}${evt.username ? ` (user: ${evt.username})` : ''}`)
        } else if (type === 'DETECTION_TRIGGERED') {
          push('DETECT', `${data.rule_id || data.rule_name || 'RULE-???'} · ${data.title || 'Detection'} · confidence ${Math.round((data.confidence || 0) * 100)}%`)
        } else if (type === 'AGENT_STATUS_CHANGED') {
          push('AGENT', `${data.name || 'Agent'} → ${(data.status || 'updated').toUpperCase()}${data.findings_count !== undefined ? ` · ${data.findings_count} finding(s)` : ''}`)
        } else if (type === 'INCIDENT_CREATED' || type === 'INCIDENT_UPDATED') {
          const prefix = type === 'INCIDENT_CREATED' ? 'NEW' : 'UPD'
          push('INCIDENT', `${prefix} ${data.incident_id || 'INC-???'} · severity ${data.severity || '?'} · risk ${data.risk_score ?? '?'}/100`)
        } else if (type === 'RESPONSE_ACTION_UPDATED') {
          push('RESPONSE', `${data.action_type || 'ACTION'} ${(data.action_id || '????????').slice(0, 8)} → ${data.status || '?'} · target: ${data.target || '—'}`)
        }
      },
      () => push('SYSTEM', 'WebSocket connected — live feed active.'),
      () => push('SYSTEM', 'WebSocket disconnected.')
    )
    wsRef.current = ws
    return () => {
      if (ws && ws.readyState === WebSocket.OPEN) ws.close()
    }
  }, [push])

  return (
    <div className="rounded-2xl border border-purple-500/20 overflow-hidden flex flex-col" style={{ background: '#06080f' }}>
      {/* Title bar */}
      <div className="flex items-center justify-between px-4 py-2.5 border-b border-[#1e2736]"
        style={{ background: 'rgba(139,92,246,0.07)' }}>
        <div className="flex items-center gap-2">
          <span className="w-3 h-3 rounded-full bg-rose-500/70" />
          <span className="w-3 h-3 rounded-full bg-amber-500/70" />
          <span className="w-3 h-3 rounded-full bg-emerald-500/70" />
          <Terminal className="w-4 h-4 text-purple-300 ml-3" />
          <span className="text-xs font-mono font-semibold text-slate-200">SOC Live Event Terminal</span>
          <span className="text-[10px] font-mono text-emerald-400 flex items-center gap-1 ml-2">
            <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse inline-block" />
            LIVE
          </span>
        </div>
        <div className="flex items-center gap-2">
          <span className="text-[10px] font-mono text-slate-500">{lines.length} lines</span>
          <button
            onClick={() => setPaused(p => !p)}
            className={`p-1.5 rounded-lg border text-xs transition ${paused
              ? 'border-amber-500/40 bg-amber-500/10 text-amber-300'
              : 'border-[#1e2736] bg-white/5 text-slate-400 hover:border-purple-500/40'}`}
            title={paused ? 'Resume' : 'Pause'}
          >
            {paused ? <Play className="w-3 h-3" /> : <Pause className="w-3 h-3" />}
          </button>
          <button
            onClick={() => setLines([{ id: uid(), ts: ts(), type: 'SYSTEM', text: 'Terminal cleared.' }])}
            className="p-1.5 rounded-lg border border-[#1e2736] bg-white/5 text-slate-400 hover:border-rose-500/40 hover:text-rose-300 transition"
            title="Clear"
          >
            <Trash2 className="w-3 h-3" />
          </button>
        </div>
      </div>

      {/* Log body */}
      <div className="font-mono text-[11px] leading-5 px-4 py-2.5 space-y-0.5 overflow-y-auto"
        style={{ minHeight: 150, maxHeight: 200 }}>
        {lines.map(line => (
          <div key={line.id} className="flex gap-2 hover:bg-white/[0.02] rounded px-1 -mx-1">
            <span className="text-slate-600 flex-shrink-0 select-none">{line.ts}</span>
            <span className={`flex-shrink-0 font-bold select-none ${TYPE_COLOR[line.type]}`}>[{TYPE_LABEL[line.type]}]</span>
            <span className="text-slate-300 break-all">{line.text}</span>
          </div>
        ))}
        <div ref={bottomRef} />
      </div>
    </div>
  )
}
