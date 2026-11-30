import React, { useState, useEffect } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { useNavigate } from 'react-router-dom'
import { Badge } from '../components/ui/Badge'
import { Button } from '../components/ui/Button'
import { SearchInput } from '../components/ui/SearchInput'
import { api } from '../api/client'
import { mapBackendIncident } from '../api/incidentMapper'
import {
  Flame,
  Clock,
  User,
  ArrowRight,
  GitMerge,
  BrainCircuit,
  ShieldAlert,
  ChevronDown,
  ChevronUp,
  Server,
  Crosshair,
  ShieldCheck,
  RefreshCw
} from 'lucide-react'

export function Incidents() {
  const navigate = useNavigate()
  const [search, setSearch] = useState('')
  const [incidents, setIncidents] = useState([])
  const [selectedIncident, setSelectedIncident] = useState(null)
  const [expandedId, setExpandedId] = useState(null)
  const [isBackendLoaded, setIsBackendLoaded] = useState(false)
  const [loading, setLoading] = useState(true)

  const loadIncidents = async () => {
    try {
      setLoading(true)
      const rawList = await api.getIncidents()
      if (Array.isArray(rawList)) {
        const mapped = rawList.map(mapBackendIncident).filter(Boolean)
        setIncidents(mapped)
        if (mapped.length > 0) {
          setSelectedIncident(prev => (prev ? mapped.find(i => i.id === prev.id) || mapped[0] : mapped[0]))
          setExpandedId(prev => (prev || mapped[0].id))
        } else {
          setSelectedIncident(null)
          setExpandedId(null)
        }
        setIsBackendLoaded(true)
      }
    } catch (err) {
      console.info('[Incidents] Query error:', err.message)
      setIncidents([])
      setSelectedIncident(null)
      setIsBackendLoaded(false)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    let isMounted = true
    loadIncidents()

    const interval = setInterval(() => {
      if (isMounted) loadIncidents()
    }, 5000)

    let debounceTimer = null
    const ws = api.connectWebSocket(
      (msg) => {
        if (!msg) return
        const msgType = msg.type || msg.event
        if (['INCIDENT_CREATED', 'INCIDENT_UPDATED', 'SIMULATION_COMPLETED'].includes(msgType)) {
          clearTimeout(debounceTimer)
          debounceTimer = setTimeout(() => {
            if (isMounted) loadIncidents()
          }, 300)
        }
      },
      () => {},
      () => {}
    )

    return () => {
      isMounted = false
      clearInterval(interval)
      clearTimeout(debounceTimer)
      if (ws && ws.readyState === WebSocket.OPEN) {
        ws.close()
      }
    }
  }, [])

  const filtered = incidents.filter(inc =>
    String(inc.id || '').toLowerCase().includes(search.toLowerCase()) ||
    String(inc.title || '').toLowerCase().includes(search.toLowerCase()) ||
    String(inc.threatName || '').toLowerCase().includes(search.toLowerCase()) ||
    String(inc.sourceIp || '').includes(search)
  )

  const toggleExpand = (id) => {
    setExpandedId(prev => (prev === id ? null : id))
  }

  return (
    <div className="p-4 lg:p-8 space-y-6">
      {/* Page Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-2 border-b border-[#182130]">
        <div>
          <div className="flex items-center gap-2">
            <span className="p-1.5 rounded-lg bg-rose-500/20 text-rose-400">
              <Flame className="w-5 h-5" />
            </span>
            <h1 className="text-xl font-black tracking-tight text-white uppercase">
              Incident Management & Forensics
            </h1>
            {isBackendLoaded && (
              <span className="px-2 py-0.5 rounded-full bg-emerald-500/20 border border-emerald-500/40 text-emerald-300 text-[10px] font-mono font-bold flex items-center gap-1">
                <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse" />
                Live Incidents ({incidents.length})
              </span>
            )}
          </div>
          <p className="text-xs text-slate-400 mt-1">
            Correlated multi-agent incident clusters with verified evidence provenance and single-case consolidation
          </p>
        </div>

        <div className="flex items-center gap-3">
          <Button variant="secondary" onClick={loadIncidents} disabled={loading}>
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
            <span>Refresh</span>
          </Button>
          <div className="w-full md:w-72">
            <SearchInput
              value={search}
              onChange={setSearch}
              placeholder="Search incident, IP, user..."
            />
          </div>
        </div>
      </div>

      {/* Incidents List & Forensics Timeline Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Incidents Cards Column */}
        <div className="lg:col-span-2 space-y-4">
          {filtered.length === 0 ? (
            <div className="rounded-2xl p-12 bg-[#0d121c] border border-[#1e2736] text-center text-slate-500 font-mono text-xs shadow-xl">
              <ShieldCheck className="w-10 h-10 text-emerald-400/60 mx-auto mb-3" />
              <p className="font-bold text-white text-sm">0 Correlated Incidents</p>
              <p className="text-xs text-slate-400 mt-1.5 max-w-md mx-auto">
                No active multi-agent incidents. The Correlation Agent requires cross-domain corroboration from at least two specialized agents before generating an incident.
              </p>
              <div className="mt-4 inline-flex items-center gap-2 px-3 py-1.5 rounded-xl bg-purple-950/40 border border-purple-500/30 text-purple-300 text-[11px]">
                <Crosshair className="w-3.5 h-3.5 text-purple-400" />
                <span>Trigger a Multi-Stage Attack in the Lab to observe synthesis</span>
              </div>
            </div>
          ) : (
            filtered.map(inc => {
              const isSelected = selectedIncident?.id === inc.id
              const isExpanded = expandedId === inc.id

              return (
                <motion.div
                  key={inc.id}
                  layout
                  className={`rounded-2xl p-5 bg-[#0d121c] border transition-all duration-200 ${
                    isSelected
                      ? 'border-purple-500/60 shadow-[0_0_20px_rgba(168,85,247,0.25)]'
                      : 'border-[#1e2736] hover:border-purple-500/30'
                  }`}
                >
                  <div
                    className="cursor-pointer"
                    onClick={() => {
                      setSelectedIncident(inc)
                      toggleExpand(inc.id)
                    }}
                  >
                    <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 mb-2">
                      <div className="flex items-center gap-2">
                        <span className="font-mono font-bold text-xs text-purple-300 bg-purple-950/50 px-2.5 py-1 rounded-lg border border-purple-800/40">
                          {inc.id}
                        </span>
                        <h2 className="font-bold text-white text-sm hover:text-purple-300 transition-colors">
                          {inc.title}
                        </h2>
                      </div>
                      <div className="flex items-center gap-2">
                        <Badge type={inc.severity}>{inc.severity}</Badge>
                        <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-[#111827] text-purple-300 border border-purple-800/30 font-bold">
                          Risk: {inc.riskScore}/100
                        </span>
                        {isExpanded ? (
                          <ChevronUp className="w-4 h-4 text-slate-400" />
                        ) : (
                          <ChevronDown className="w-4 h-4 text-slate-400" />
                        )}
                      </div>
                    </div>

                    <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 text-xs font-mono text-slate-400 pt-2 border-t border-[#182130]">
                      <div>
                        <span className="text-slate-500 text-[10px] uppercase">Origin IP:</span>{' '}
                        <span className="text-white font-semibold">{inc.sourceIp}</span>
                      </div>
                      <div>
                        <span className="text-slate-500 text-[10px] uppercase">Target Entity:</span>{' '}
                        <span className="text-white font-semibold">{inc.target}</span>
                      </div>
                      <div>
                        <span className="text-slate-500 text-[10px] uppercase">Signals Linked:</span>{' '}
                        <span className="text-purple-300 font-bold">{inc.relatedEventsCount} events</span>
                      </div>
                      <div>
                        <span className="text-slate-500 text-[10px] uppercase">Confidence:</span>{' '}
                        <span className="text-emerald-400 font-bold">{inc.correlationConfidence}%</span>
                      </div>
                    </div>
                  </div>

                  {/* Expanded Forensics Details */}
                  <AnimatePresence>
                    {isExpanded && (
                      <motion.div
                        initial={{ opacity: 0, height: 0 }}
                        animate={{ opacity: 1, height: 'auto' }}
                        exit={{ opacity: 0, height: 0 }}
                        className="mt-4 pt-4 border-t border-[#182130] space-y-4"
                      >
                        {/* LLM Synthesis Box */}
                        <div className="p-3.5 rounded-xl bg-purple-950/20 border border-purple-500/30 text-xs">
                          <div className="flex items-center gap-2 text-purple-300 font-bold mb-1">
                            <BrainCircuit className="w-4 h-4" />
                            <span>Multi-Agent AI Diagnostic Synthesis</span>
                          </div>
                          <p className="leading-relaxed text-[11px] text-slate-300">
                            {inc.llmObservation}
                          </p>
                        </div>

                        <div className="flex flex-wrap gap-2 pt-1">
                          <Button
                            variant="glow"
                            size="xs"
                            onClick={() => navigate(`/incidents/${inc.id}`)}
                            className="flex items-center gap-1.5"
                          >
                            <ShieldAlert className="w-3.5 h-3.5" />
                            <span>Deep RCA & DAG Graph</span>
                          </Button>
                          <Button
                            variant="primary"
                            size="xs"
                            onClick={() => navigate('/ai-analysis', { state: { incidentId: inc.id } })}
                            className="flex items-center gap-1.5"
                          >
                            <BrainCircuit className="w-3.5 h-3.5" />
                            <span>Open Full AI Threat Reasoning</span>
                          </Button>
                          <Button
                            variant="secondary"
                            size="xs"
                            onClick={() => navigate('/correlation')}
                            className="flex items-center gap-1.5"
                          >
                            <GitMerge className="w-3.5 h-3.5" />
                            <span>View Graph Topology</span>
                          </Button>
                        </div>
                      </motion.div>
                    )}
                  </AnimatePresence>
                </motion.div>
              )
            })
          )}
        </div>

        {/* Selected Incident Lifecycle Timeline */}
        <div className="lg:col-span-1">
          {selectedIncident ? (
            <div className="rounded-2xl p-5 bg-[#0d121c] border border-[#1e2736] shadow-xl sticky top-24 space-y-4">
              <div className="flex items-center justify-between border-b border-[#182130] pb-3">
                <div className="flex items-center gap-2">
                  <span className="p-1 rounded bg-purple-500/20 text-purple-400">
                    <Clock className="w-4 h-4" />
                  </span>
                  <h3 className="text-sm font-bold text-white uppercase tracking-wider">
                    Incident Timeline
                  </h3>
                </div>
                <span className="font-mono text-xs text-purple-300 font-bold">
                  {selectedIncident.id}
                </span>
              </div>

              <p className="text-[11px] text-slate-400">
                Sequential lifecycle demonstrating end-to-end signal progression from initial ingestion to automated triage:
              </p>

              {/* Timeline Vertical Stack */}
              <div className="space-y-4 relative pl-3 pt-2">
                <div className="absolute left-6 top-3 bottom-3 w-0.5 bg-gradient-to-b from-purple-500 via-fuchsia-500 to-rose-500" />

                {selectedIncident.timeline?.map((step, idx) => (
                  <div key={idx} className="relative flex items-start gap-3">
                    <div className="w-7 h-7 rounded-full bg-[#111827] border border-purple-500/50 flex items-center justify-center text-xs flex-shrink-0 z-10 shadow-md">
                      {step.icon || '●'}
                    </div>

                    <div className="flex-1 bg-[#090d16] p-2.5 rounded-xl border border-[#1e2736] text-xs">
                      <div className="flex items-center justify-between mb-0.5">
                        <span className="font-bold text-white text-[11px]">{step.stage}</span>
                        <span className="font-mono text-[10px] text-purple-300">{step.time}</span>
                      </div>
                      <p className="text-[11px] text-slate-400 leading-relaxed">
                        {step.detail}
                      </p>
                    </div>
                  </div>
                ))}
              </div>

              {/* Response Outcome Badge */}
              <div className="p-3 rounded-xl bg-rose-950/20 border border-rose-500/30 text-xs flex items-center justify-between pt-3 mt-4">
                <span className="text-slate-400">Recommended Action:</span>
                <span className="font-bold text-rose-300 font-mono">
                  {selectedIncident.recommendedDecision}
                </span>
              </div>
            </div>
          ) : (
            <div className="rounded-2xl p-8 bg-[#0d121c] border border-[#1e2736] text-center text-slate-500 text-xs font-mono shadow-xl">
              <Clock className="w-6 h-6 text-slate-600 mx-auto mb-2" />
              <p>Select an incident to view forensic timeline</p>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
