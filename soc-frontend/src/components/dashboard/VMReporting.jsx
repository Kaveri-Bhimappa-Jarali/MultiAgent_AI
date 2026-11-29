import React from 'react'
import { Link } from 'react-router-dom'
import { motion } from 'framer-motion'
import { ArrowRight, Server } from 'lucide-react'
import { useVMNodes, isVMConnected } from '../../hooks/useVMNodes'

export function VMReporting() {
  const { nodes, deploymentMode, error, loading, connectedCount } = useVMNodes()
  return (
    <motion.section
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.3 }}
      aria-label="Lab machine status"
      className="flex flex-wrap items-center gap-3 rounded-xl border border-cyan-500/20 bg-[#0d121c]/90 px-4 py-3 text-xs shadow-sm"
    >
      <span className="inline-flex items-center gap-2 text-slate-400">
        <Server size={14} className="text-cyan-400" aria-hidden="true" />
        <span>{deploymentMode === 'docker' ? 'Docker containers reporting' : 'Machines reporting'}</span>
        <strong className="ml-0.5 font-mono text-emerald-300">{loading ? 'Checking…' : `${connectedCount} / ${nodes.length}`}</strong>
      </span>
      <div className="flex flex-wrap items-center gap-2">
        {nodes.map(node => {
          const online = isVMConnected(node)
          return (
            <span
              key={node.vm_id}
              className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 font-mono text-[10px] transition-colors ${
                online
                  ? 'border-emerald-500/30 bg-emerald-500/10 text-emerald-300'
                  : 'border-amber-500/30 bg-amber-500/10 text-amber-300'
              }`}
            >
              <span className="relative flex h-1.5 w-1.5" aria-hidden="true">
                {online && <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-emerald-400 opacity-70" />}
                <span className={`relative inline-flex h-1.5 w-1.5 rounded-full ${online ? 'bg-emerald-400' : 'bg-amber-400'}`} />
              </span>
              {deploymentMode === 'docker' ? node.name : node.role === 'ATTACKER' ? 'Attacker' : node.role === 'ENDPOINT' ? 'Victim' : node.name} · {node.ip_address} · {node.status.replace(/_/g, ' ')}
            </span>
          )
        })}
      </div>
      {error && <span role="alert" className="text-amber-300">VM status unavailable; retrying.</span>}
      <Link to="/virtual-lab" className="ml-auto inline-flex items-center gap-1 text-cyan-300 transition-colors hover:text-cyan-200 hover:underline">
        View lab <ArrowRight size={12} aria-hidden="true" />
      </Link>
    </motion.section>
  )
}
