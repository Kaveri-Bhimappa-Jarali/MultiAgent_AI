/**
 * AttackLaunchpad – Compact 6-card attack launcher placed at the top of the Dashboard.
 * Shows only essential info: Icon, Name, MITRE ID, Severity, Target, and Launch button.
 */
import React, { useState } from 'react'
import { motion } from 'framer-motion'
import { Play, CheckCircle2, Loader2, Lock, Scan, UserX, ArrowUpCircle, Archive, Cpu } from 'lucide-react'
import { api } from '../../api/client'

const SCENARIOS = [
  { id: 1, key: 'brute_force',      name: 'SSH Brute-Force',     mitre: 'T1110',          target: 'AUTH-SRV-01:22',    severity: 'HIGH',     Icon: Lock,          color: 'text-amber-300',  border: 'border-amber-500/30',  bg: 'bg-amber-500/10' },
  { id: 2, key: 'port_scan',        name: 'Network Recon',       mitre: 'T1046',          target: 'WEB-PROD-01',       severity: 'MEDIUM',   Icon: Scan,          color: 'text-cyan-300',   border: 'border-cyan-500/30',   bg: 'bg-cyan-500/10' },
  { id: 3, key: 'account_takeover', name: 'Account Takeover',    mitre: 'T1078',          target: 'VPN-GW-01',         severity: 'HIGH',     Icon: UserX,         color: 'text-orange-300', border: 'border-orange-500/30', bg: 'bg-orange-500/10' },
  { id: 3, key: 'priv_esc',         name: 'Priv Escalation',     mitre: 'T1548',          target: 'DB-FIN-01 (root)',  severity: 'CRITICAL', Icon: ArrowUpCircle, color: 'text-rose-300',   border: 'border-rose-500/30',   bg: 'bg-rose-500/10' },
  { id: 4, key: 'data_exfil',       name: 'Data Exfiltration',   mitre: 'T1005',          target: 'DB-FIN-01 backups', severity: 'CRITICAL', Icon: Archive,       color: 'text-purple-300', border: 'border-purple-500/30', bg: 'bg-purple-500/10' },
  { id: 4, key: 'lolbin',           name: 'LOLBin & Ransomware', mitre: 'T1059 / T1490',  target: 'WS-DEV-108',        severity: 'CRITICAL', Icon: Cpu,           color: 'text-red-300',    border: 'border-red-500/30',    bg: 'bg-red-500/10' },
]

const SEV_BADGE = {
  CRITICAL: 'bg-red-500/20 text-red-300 border-red-500/40',
  HIGH:     'bg-orange-500/20 text-orange-300 border-orange-500/40',
  MEDIUM:   'bg-amber-500/20 text-amber-300 border-amber-500/40',
  LOW:      'bg-blue-500/20 text-blue-300 border-blue-500/40',
}

export function AttackLaunchpad({ onLaunch }) {
  const [busy, setBusy] = useState(null)
  const [launched, setLaunched] = useState(new Set())

  const handleClick = async (s) => {
    if (busy) return
    setBusy(s.key)
    try {
      if (onLaunch) await onLaunch(s.id, s.name, s.key)
      else await api.triggerScenario(s.id)
      setLaunched(prev => new Set([...prev, s.key]))
      setTimeout(() => setLaunched(prev => { const n = new Set(prev); n.delete(s.key); return n }), 6000)
    } catch (e) {
      console.warn('Attack launch error:', e)
    } finally {
      setBusy(null)
    }
  }

  return (
    <div className="rounded-2xl border border-[#1e2736] bg-[#0b0f17] p-4">
      <div className="flex items-center justify-between mb-3">
        <div className="flex items-center gap-2">
          <Play className="w-4 h-4 text-purple-400 fill-purple-400" />
          <h2 className="text-sm font-bold text-white">Attack Scenarios</h2>
          <span className="px-2 py-0.5 rounded-full text-[10px] font-mono bg-purple-500/15 text-purple-300 border border-purple-500/30">
            6 Vectors
          </span>
        </div>
        <span className="text-[11px] font-mono text-slate-500 hidden sm:inline">Click any card to simulate attack</span>
      </div>

      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
        {SCENARIOS.map((s) => {
          const isBusy = busy === s.key
          const isDone = launched.has(s.key)
          const { Icon } = s

          return (
            <motion.button
              key={s.key}
              type="button"
              whileHover={{ scale: 1.02 }}
              whileTap={{ scale: 0.98 }}
              disabled={!!busy}
              onClick={() => handleClick(s)}
              className={`text-left p-3 rounded-xl border transition-all flex flex-col justify-between gap-2.5
                ${s.border} ${s.bg}
                ${isBusy ? 'opacity-65 cursor-wait' : 'cursor-pointer hover:brightness-110'}
                ${isDone ? 'ring-1 ring-emerald-500/60' : ''}
              `}
            >
              <div className="flex items-center justify-between gap-1">
                <Icon className={`w-4 h-4 ${s.color}`} />
                <span className={`text-[9px] font-mono font-bold px-1.5 py-0.5 rounded-full border ${SEV_BADGE[s.severity]}`}>
                  {s.severity}
                </span>
              </div>

              <div>
                <p className={`text-xs font-bold leading-tight ${s.color}`}>{s.name}</p>
                <p className="text-[10px] font-mono text-slate-400 mt-0.5 truncate">{s.target}</p>
                <span className="inline-block mt-1 text-[9px] font-mono text-slate-500">{s.mitre}</span>
              </div>

              <div className={`w-full py-1 rounded-lg text-[11px] font-mono font-semibold flex items-center justify-center gap-1 border
                ${isDone
                  ? 'bg-emerald-500/20 text-emerald-300 border-emerald-500/40'
                  : 'bg-black/25 text-slate-200 border-white/10'
                }`}
              >
                {isBusy ? (
                  <><Loader2 className="w-3 h-3 animate-spin" /><span>Sending</span></>
                ) : isDone ? (
                  <><CheckCircle2 className="w-3 h-3" /><span>Sent</span></>
                ) : (
                  <><Play className="w-3 h-3 fill-current" /><span>Attack</span></>
                )}
              </div>
            </motion.button>
          )
        })}
      </div>
    </div>
  )
}
