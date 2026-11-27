/**
 * ActiveAgentsHighlight – Displays the 10 SOC AI Agents and highlights
 * the exact agents activated when an attack is launched or when
 * AGENT_STATUS_CHANGED arrives over WebSocket.
 */
import React, { useEffect, useState } from 'react'
import { motion } from 'framer-motion'
import {
  Lock, Network, Terminal, Flame, Cpu, Crosshair,
  GitMerge, Layers, Eye, Zap, Bot
} from 'lucide-react'
import { api } from '../../api/client'

export const ALL_AGENTS = [
  { name: 'Authentication Agent',       short: 'Auth',         Icon: Lock,      color: 'text-amber-300',   border: 'border-amber-500/60',   bg: 'bg-amber-500/15',   glow: '0 0 16px rgba(245,158,11,0.35)' },
  { name: 'Network Monitoring Agent',   short: 'Network',      Icon: Network,   color: 'text-sky-300',     border: 'border-sky-500/60',     bg: 'bg-sky-500/15',     glow: '0 0 16px rgba(56,189,248,0.35)' },
  { name: 'Endpoint Agent',             short: 'Endpoint',     Icon: Terminal,  color: 'text-blue-300',    border: 'border-blue-500/60',    bg: 'bg-blue-500/15',    glow: '0 0 16px rgba(96,165,250,0.35)' },
  { name: 'Malicious Behaviour Agent',  short: 'Behaviour',    Icon: Flame,     color: 'text-rose-300',    border: 'border-rose-500/60',    bg: 'bg-rose-500/15',    glow: '0 0 16px rgba(244,63,94,0.35)' },
  { name: 'Anomaly Detection Agent',    short: 'Anomaly ML',   Icon: Cpu,       color: 'text-purple-300',  border: 'border-purple-500/60',  bg: 'bg-purple-500/15',  glow: '0 0 16px rgba(192,132,252,0.35)' },
  { name: 'Threat Intelligence Agent',  short: 'Threat Intel', Icon: Crosshair, color: 'text-emerald-300', border: 'border-emerald-500/60', bg: 'bg-emerald-500/15', glow: '0 0 16px rgba(52,211,153,0.35)' },
  { name: 'Correlation Agent',          short: 'Correlation',  Icon: GitMerge,  color: 'text-fuchsia-300', border: 'border-fuchsia-500/60', bg: 'bg-fuchsia-500/15', glow: '0 0 16px rgba(232,121,249,0.35)' },
  { name: 'Attack Path Agent',          short: 'Attack Path',  Icon: Layers,    color: 'text-indigo-300',  border: 'border-indigo-500/60',  bg: 'bg-indigo-500/15',  glow: '0 0 16px rgba(129,140,248,0.35)' },
  { name: 'Investigation Agent',        short: 'RCA / LLM',    Icon: Eye,       color: 'text-teal-300',    border: 'border-teal-500/60',    bg: 'bg-teal-500/15',    glow: '0 0 16px rgba(45,212,191,0.35)' },
  { name: 'Response Agent',             short: 'SOAR',         Icon: Zap,       color: 'text-yellow-300',  border: 'border-yellow-500/60',  bg: 'bg-yellow-500/15',  glow: '0 0 16px rgba(253,224,71,0.35)' },
]

export const ATTACK_AGENT_MAP = {
  brute_force:      ['Authentication Agent', 'Threat Intelligence Agent', 'Correlation Agent', 'Response Agent'],
  port_scan:        ['Network Monitoring Agent', 'Anomaly Detection Agent', 'Correlation Agent', 'Response Agent'],
  account_takeover: ['Authentication Agent', 'Correlation Agent', 'Investigation Agent', 'Response Agent'],
  priv_esc:         ['Endpoint Agent', 'Investigation Agent', 'Attack Path Agent', 'Response Agent'],
  data_exfil:       ['Malicious Behaviour Agent', 'Network Monitoring Agent', 'Investigation Agent', 'Response Agent'],
  lolbin:           ['Endpoint Agent', 'Malicious Behaviour Agent', 'Threat Intelligence Agent', 'Response Agent'],
}

export function ActiveAgentsHighlight({ activeAttack, activeAgents = [] }) {
  const [liveAgents, setLiveAgents] = useState(new Set())

  // Also listen to real WebSocket AGENT_STATUS_CHANGED events
  useEffect(() => {
    const ws = api.connectWebSocket((msg) => {
      if (msg?.type === 'AGENT_STATUS_CHANGED') {
        const name = msg.data?.name || msg.name
        if (!name) return
        setLiveAgents(prev => new Set([...prev, name]))
        setTimeout(() => {
          setLiveAgents(prev => {
            const next = new Set(prev)
            next.delete(name)
            return next
          })
        }, 10000)
      }
    })
    return () => {
      if (ws && ws.readyState === WebSocket.OPEN) ws.close()
    }
  }, [])

  const highlighted = new Set([...activeAgents, ...liveAgents])

  return (
    <div className="rounded-2xl border border-[#1e2736] bg-[#0b0f17] p-4">
      <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
        <div className="flex items-center gap-2">
          <Bot className="w-4 h-4 text-purple-400" />
          <h2 className="text-sm font-bold text-white">Activated AI Agents</h2>
          <span className="px-2 py-0.5 rounded-full text-[10px] font-mono bg-white/5 text-slate-400 border border-white/10">
            {highlighted.size} / {ALL_AGENTS.length} active
          </span>
        </div>

        {activeAttack ? (
          <span className="px-2.5 py-0.5 rounded-full text-[11px] font-mono bg-purple-500/20 text-purple-200 border border-purple-500/40 flex items-center gap-1.5">
            <span className="w-1.5 h-1.5 rounded-full bg-purple-400 animate-ping" />
            Responding to: <strong>{activeAttack}</strong>
          </span>
        ) : (
          <span className="text-[11px] font-mono text-slate-500">Launch an attack above to highlight responding agents</span>
        )}
      </div>

      <div className="grid grid-cols-2 sm:grid-cols-5 lg:grid-cols-10 gap-2">
        {ALL_AGENTS.map((agent) => {
          const isActive = highlighted.has(agent.name)
          const { Icon } = agent

          return (
            <motion.div
              key={agent.name}
              animate={{
                scale: isActive ? 1.04 : 1,
                opacity: highlighted.size === 0 ? 0.7 : isActive ? 1 : 0.3,
              }}
              transition={{ duration: 0.25 }}
              className={`rounded-xl border p-2.5 flex flex-col items-center text-center gap-1.5 relative transition-colors
                ${isActive ? `${agent.border} ${agent.bg}` : 'border-[#1e2736] bg-[#0d1117]'}
              `}
              style={isActive ? { boxShadow: agent.glow } : {}}
            >
              {isActive && (
                <span className="absolute top-1.5 right-1.5 w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse" />
              )}
              <Icon className={`w-4 h-4 ${isActive ? agent.color : 'text-slate-500'}`} />
              <span className={`text-[10px] font-mono font-bold leading-tight ${isActive ? agent.color : 'text-slate-400'}`}>
                {agent.short}
              </span>
              <span className={`text-[9px] font-mono ${isActive ? 'text-emerald-300' : 'text-slate-600'}`}>
                {isActive ? 'ACTIVE' : 'IDLE'}
              </span>
            </motion.div>
          )
        })}
      </div>
    </div>
  )
}
