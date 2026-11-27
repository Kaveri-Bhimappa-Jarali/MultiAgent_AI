/**
 * PipelineFlowDiagram – Clean n8n-style 5-node visual workflow for soc-frontend.
 * Ingest → Detect → Analyze → Respond → Verify
 */
import React from 'react'
import { motion } from 'framer-motion'
import { Radio, Shield, GitMerge, Zap, CheckCircle2, ArrowRight, Brain } from 'lucide-react'

const STAGES = [
  { id: 'ingest',    num: 1, label: 'Ingest',  Icon: Radio,        color: 'text-sky-300',     border: 'border-sky-500/35',     bg: 'bg-sky-500/10',     countKey: 'eventCount',    unit: 'events' },
  { id: 'detect',    num: 2, label: 'Detect',  Icon: Shield,       color: 'text-amber-300',   border: 'border-amber-500/35',   bg: 'bg-amber-500/10',   countKey: 'findingCount',  unit: 'findings' },
  { id: 'correlate', num: 3, label: 'Analyze', Icon: GitMerge,     color: 'text-purple-300',  border: 'border-purple-500/35',  bg: 'bg-purple-500/10',  countKey: 'incidentCount', unit: 'incidents' },
  { id: 'respond',   num: 4, label: 'Respond', Icon: Zap,          color: 'text-rose-300',    border: 'border-rose-500/35',    bg: 'bg-rose-500/10',    countKey: 'responseCount', unit: 'actions' },
  { id: 'verify',    num: 5, label: 'Verify',  Icon: CheckCircle2, color: 'text-emerald-300', border: 'border-emerald-500/35', bg: 'bg-emerald-500/10', countKey: 'verifiedCount', unit: 'verified' },
]

export function PipelineFlowDiagram({ eventCount = 0, findingCount = 0, incidentCount = 0, responseCount = 0, verifiedCount = 0, pendingCount = 0 }) {
  const counts = { eventCount, findingCount, incidentCount, responseCount, verifiedCount }

  return (
    <div className="rounded-2xl border border-[#1e2736] bg-[#0b0f17] p-4 h-full flex flex-col justify-between">
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center gap-2">
          <Brain className="w-4 h-4 text-purple-400" />
          <h2 className="text-sm font-bold text-white">SOC Workflow</h2>
        </div>
        {pendingCount > 0 && (
          <span className="px-2 py-0.5 rounded-full text-[10px] font-mono bg-amber-500/15 text-amber-300 border border-amber-500/30">
            {pendingCount} awaiting approval
          </span>
        )}
      </div>

      <div className="flex items-center justify-between gap-1 overflow-x-auto py-2">
        {STAGES.map((s, idx) => {
          const count = counts[s.countKey] ?? 0
          const active = count > 0
          const { Icon } = s

          return (
            <React.Fragment key={s.id}>
              <div className={`flex-1 min-w-[82px] flex flex-col items-center rounded-xl border p-3 relative transition-all
                ${s.border} ${s.bg} ${active ? 'opacity-100' : 'opacity-50'}`}
              >
                <span className={`absolute -top-2 left-1/2 -translate-x-1/2 w-4 h-4 rounded-full border text-[9px] font-bold flex items-center justify-center bg-[#0b0f17] ${s.border} ${s.color}`}>
                  {s.num}
                </span>

                <Icon className={`w-4 h-4 mb-1.5 ${s.color}`} />
                <p className={`text-xs font-bold ${s.color}`}>{s.label}</p>
                <span className={`text-base font-bold font-mono mt-1 ${active ? 'text-white' : 'text-slate-500'}`}>
                  {count.toLocaleString()}
                </span>
                <p className="text-[9px] font-mono text-slate-400">{s.unit}</p>
              </div>

              {idx < STAGES.length - 1 && (
                <div className="flex items-center flex-shrink-0 px-0.5">
                  <div className="relative h-0.5 w-4 bg-purple-900/50 rounded overflow-hidden">
                    <motion.div
                      className="absolute inset-y-0 left-0 w-1/2 bg-purple-400 rounded"
                      animate={{ x: ['-100%', '200%'] }}
                      transition={{ duration: 1.4, repeat: Infinity, ease: 'linear' }}
                    />
                  </div>
                  <ArrowRight className="w-3 h-3 text-purple-500/60" />
                </div>
              )}
            </React.Fragment>
          )
        })}
      </div>
    </div>
  )
}
