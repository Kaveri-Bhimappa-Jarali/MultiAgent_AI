import VictimMonitor from './VictimMonitor'
import React, { useEffect, useState } from 'react'
import { AnimatePresence, motion } from 'framer-motion'
import {
  Activity, ArrowDownToLine, ArrowUpRight, Box, FileText, Fingerprint,
  List, Loader2, Network, Server, Shield, Terminal, Waypoints, Zap,
} from 'lucide-react'
import { AttackTerminalModal } from '../components/lab/AttackTerminalModal'

const fixtureDetails = {
  public: { icon: FileText, path: 'public/product-brochure.txt', description: 'A baseline transfer for comparison.', accent: 'text-emerald-300 border-emerald-500/20 bg-emerald-500/10' },
  confidential: { icon: Shield, path: 'confidential/quarterly-report.txt', description: 'A transfer from the protected demo folder.', accent: 'text-amber-300 border-amber-500/20 bg-amber-500/10' },
  credentials: { icon: Fingerprint, path: 'credentials/demo-passwords.txt', description: 'A transfer from the demo credentials folder.', accent: 'text-rose-300 border-rose-500/20 bg-rose-500/10' },
}

const dateLabel = value => value ? new Date(value).toLocaleString() : 'Unavailable'
const stateLabel = value => value?.replaceAll('_', ' ').toLowerCase() || 'unavailable'
const nodeOnline = node => ['CONNECTED', 'RECEIVING_TELEMETRY'].includes(node?.status)

function Status({ children, tone = 'neutral' }) {
  const tones = {
    good: 'border-emerald-400/25 bg-emerald-400/10 text-emerald-300',
    warn: 'border-amber-400/25 bg-amber-400/10 text-amber-200',
    neutral: 'border-slate-700 bg-slate-900 text-slate-300',
  }
  return (
    <span className={`inline-flex w-fit items-center gap-2 rounded-full border px-3 py-1 text-xs font-medium ${tones[tone]}`}>
      <span className="relative flex h-2 w-2" aria-hidden="true">
        {tone === 'good' && <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-current opacity-65" />}
        <span className="relative inline-flex h-2 w-2 rounded-full bg-current" />
      </span>
      {children}
    </span>
  )
}

function NodeCard({ node, name, icon: Icon, delay = 0 }) {
  const online = nodeOnline(node)
  return (
    <motion.article
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.35, delay }}
      className="group relative overflow-hidden rounded-xl border border-[#29364c] bg-[#121b2b]/90 p-5 transition-colors hover:border-cyan-500/40"
    >
      <div className="pointer-events-none absolute -right-10 -top-10 h-28 w-28 rounded-full bg-cyan-500/5 blur-2xl transition-opacity group-hover:opacity-100" />
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className={`rounded-lg border p-2.5 transition-colors ${online ? 'border-cyan-500/30 bg-cyan-500/10 text-cyan-200' : 'border-slate-700 bg-slate-800/60 text-slate-400'}`}>
            <Icon size={19} aria-hidden="true" />
          </div>
          <div>
            <h3 className="font-semibold text-white">{node?.name || name}</h3>
            <p className="font-mono text-xs text-slate-400">{node?.ip_address || 'Address unavailable'}</p>
          </div>
        </div>
        <Status tone={online ? 'good' : 'warn'}>{stateLabel(node?.status)}</Status>
      </div>
      <dl className="mt-5 grid gap-x-5 gap-y-3 border-t border-slate-700/70 pt-4 text-xs sm:grid-cols-2">
        <div>
          <dt className="text-slate-400">HTTP service</dt>
          <dd className="mt-1 font-medium text-slate-100">{!node ? 'Unavailable' : node.service_available ? 'Responding' : 'Unavailable'}</dd>
        </div>
        <div>
          <dt className="text-slate-400">Last heartbeat</dt>
          <dd className="mt-1 font-mono text-slate-200">{dateLabel(node?.last_heartbeat_at)}</dd>
        </div>
        <div>
          <dt className="text-slate-400">Collector sources</dt>
          <dd className="mt-1 text-slate-200">{node?.active_collectors?.join(', ') || 'Unavailable'}</dd>
        </div>
        <div>
          <dt className="text-slate-400">Last telemetry</dt>
          <dd className="mt-1 font-mono text-slate-200">{dateLabel(node?.last_telemetry_at)}</dd>
        </div>
      </dl>
    </motion.article>
  )
}

function PanelHeading({ icon: Icon, title, children }) {
  return (
    <div className="flex flex-wrap items-start justify-between gap-3">
      <h2 className="flex items-center gap-2 text-lg font-semibold tracking-tight text-white">
        <Icon size={18} className="text-cyan-300" aria-hidden="true" />
        {title}
      </h2>
      {children}
    </div>
  )
}

function TransferControls({ scenarios, executions, ready, active, result, onTransfer }) {
  return (
    <div className="grid gap-5 lg:grid-cols-[minmax(0,1.6fr)_minmax(0,1fr)]">
      <motion.section
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.35, delay: 0.15 }}
        className="rounded-xl border border-[#29364c] bg-[#121b2b]/90 p-5 sm:p-6"
      >
        <PanelHeading icon={ArrowDownToLine} title="File transfer controls" />
        <p className="mt-2 text-sm text-slate-400">The client requests a bundled file from the victim. The SOC evaluates the resulting telemetry independently.</p>
        {!ready && (
          <p role="status" className="mt-4 rounded-lg border border-amber-400/20 bg-amber-400/10 p-3 text-sm text-amber-200">
            Waiting for both container services and collectors.
          </p>
        )}
        <div className="mt-4 space-y-3">
          {Object.entries(scenarios).map(([id, title]) => {
            const fixture = fixtureDetails[id]
            if (!fixture) return null
            const Icon = fixture.icon
            const isTransferring = active === id
            return (
              <motion.article
                key={id}
                whileHover={ready && !active ? { y: -2 } : undefined}
                transition={{ type: 'spring', stiffness: 400, damping: 28 }}
                className={`relative flex flex-wrap items-center gap-3 overflow-hidden rounded-lg border p-4 transition-colors ${
                  isTransferring ? 'border-cyan-400/60 bg-[#112238]' : 'border-[#2d3b52] bg-[#0e1726] hover:border-cyan-500/40'
                }`}
              >
                {isTransferring && (
                  <div className="pointer-events-none absolute inset-0 w-1/2 bg-gradient-to-r from-transparent via-cyan-400/10 to-transparent animate-shimmer" />
                )}
                <div className={`shrink-0 rounded-lg border p-2 ${fixture.accent}`}>
                  <Icon size={18} aria-hidden="true" />
                </div>
                <div className="min-w-0 flex-1 basis-48">
                  <h3 className="font-medium text-white">{title}</h3>
                  <code className="break-all text-xs text-slate-400">{fixture.path}</code>
                  <p className="mt-1 text-xs text-slate-300">{fixture.description}</p>
                </div>
                <button
                  type="button"
                  aria-label={`Run transfer: ${title}`}
                  disabled={!ready || Boolean(active)}
                  onClick={() => onTransfer(id)}
                  className="inline-flex min-h-10 items-center gap-2 rounded-md bg-cyan-300 px-4 text-sm font-semibold text-[#08202a] transition-all hover:bg-cyan-200 active:scale-[0.98] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-cyan-300 disabled:cursor-not-allowed disabled:opacity-45"
                >
                  {isTransferring ? (
                    <>
                      <Loader2 size={15} className="animate-spin" aria-hidden="true" />
                      Transferring…
                    </>
                  ) : (
                    <>
                      Run transfer
                      <ArrowUpRight size={15} aria-hidden="true" />
                    </>
                  )}
                </button>
              </motion.article>
            )
          })}
        </div>
        <AnimatePresence mode="wait">
          {result && (
            <motion.p
              key={result.text}
              initial={{ opacity: 0, y: 6 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -4 }}
              role={result.kind === 'failed' ? 'alert' : 'status'}
              className={`mt-4 rounded-lg border p-3 text-sm ${
                result.kind === 'failed'
                  ? 'border-red-400/25 bg-red-400/10 text-red-200'
                  : 'border-cyan-400/25 bg-cyan-400/10 text-cyan-100'
              }`}
            >
              {result.text}
            </motion.p>
          )}
        </AnimatePresence>
      </motion.section>
      <div className="space-y-5">
        <motion.section
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.35, delay: 0.2 }}
          className="rounded-xl border border-[#29364c] bg-[#121b2b]/90 p-5"
        >
          <PanelHeading icon={List} title="Transfer history" />
          {executions.length === 0 && <p className="mt-3 text-sm text-slate-400">No transfers in this portal session.</p>}
          <ul className="mt-2 max-h-80 divide-y divide-slate-700/70 overflow-auto">
            <AnimatePresence initial={false}>
              {executions.map(item => (
                <motion.li
                  key={item.id}
                  initial={{ opacity: 0, x: -8 }}
                  animate={{ opacity: 1, x: 0 }}
                  className="py-3"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="text-sm font-medium text-slate-100">{scenarios[item.scenario] || item.scenario}</span>
                    <Status tone={item.state === 'received' ? 'good' : item.state === 'failed' ? 'warn' : 'neutral'}>{stateLabel(item.state)}</Status>
                  </div>
                  <p className="mt-1 font-mono text-xs text-slate-400">
                    {dateLabel(item.started_at)}
                    {item.result?.bytes_received != null ? ` · ${item.result.bytes_received} bytes received` : ''}
                  </p>
                </motion.li>
              ))}
            </AnimatePresence>
          </ul>
        </motion.section>
      </div>
    </div>
  )
}

export function DockerLab({ role }) {
  const [snapshot, setSnapshot] = useState(null)
  const [stale, setStale] = useState(false)
  const [active, setActive] = useState(null)
  const [result, setResult] = useState(null)
  const [terminalSession, setTerminalSession] = useState(null)
  const [terminalApiResult, setTerminalApiResult] = useState(null)
  const [terminalHistory, setTerminalHistory] = useState([])

  useEffect(() => {
    let running = true
    let timer
    const controller = new AbortController()
    async function refresh() {
      try {
        const res = await fetch(`/lab/${role}/api/status`, { cache: 'no-store', signal: controller.signal })
        if (!res.ok) throw new Error(`HTTP ${res.status}`)
        const data = await res.json()
        if (running) {
          setSnapshot(data)
          setStale(false)
        }
      } catch {
        if (running) setStale(true)
      } finally {
        if (running) timer = setTimeout(refresh, 2500)
      }
    }
    refresh()
    return () => { running = false; controller.abort(); clearTimeout(timer) }
  }, [role])

  const nodes = snapshot?.nodes || []
  const live = !stale && snapshot?.backend_available
  const ready = live && nodes.length === 2 && nodes.every(node => node.service_available && nodeOnline(node))
  const isVictim = role === 'victim'

  const victimNode = nodes.find(node => node.vm_id === 'vm-endpoint-01')
  const blockedIps = snapshot?.blocked_ips || []
  const isBlocked = blockedIps.length > 0

  useEffect(() => {
    if (!isBlocked && result?.kind === 'blocked') {
      setResult(null)
    }
  }, [isBlocked, result?.kind])

  async function transfer(scenario, replay = false) {
    const title = replay
      ? (snapshot?.replays?.[scenario] || scenario)
      : (snapshot?.scenarios?.[scenario] || scenario)
    setActive(scenario)
    setTerminalApiResult(null)
    setTerminalSession({
      id: `${scenario}-${Date.now()}`,
      scenario,
      replay,
      title,
      targetIp: victimNode?.ip_address || '192.0.2.20',
    })
    setResult({ kind: 'pending', replay, text: replay ? 'Submitting simulated events…' : 'Waiting for the client to receive the file…' })
    try {
      // getRandomValues is also available on the lab's HTTP origin.
      const values = crypto.getRandomValues(new Uint8Array(16))
      const hex = Array.from(values, value => value.toString(16).padStart(2, '0')).join('')
      const requestId = [hex.slice(0, 8), hex.slice(8, 12), hex.slice(12, 16), hex.slice(16, 20), hex.slice(20)].join('-')
      const res = await fetch(`/lab/attacker/api/${replay ? 'replay' : 'transfer'}/${scenario}`, { method: 'POST', headers: { 'X-Lab-Request': requestId } })
      const data = await res.json()
      if (res.status === 403) {
        const msg = typeof data.detail === 'string' ? data.detail : 'Unable to reach target: IP blocked by SOC firewall.'
        const outcome = { kind: 'blocked', replay, text: msg }
        setResult(outcome)
        setTerminalApiResult(outcome)
        setTerminalHistory(prev => [
          { id: `${scenario}-${Date.now()}`, scenario, title, replay, status: 'blocked', text: msg, at: new Date().toLocaleTimeString() },
          ...prev,
        ].slice(0, 6))
        return
      }
      if (!res.ok) throw new Error(typeof data.detail === 'string' ? data.detail : 'The request failed.')
      const text = replay ? `${data.records} simulated events stored. In Fedora Events, search for ${data.run_id}.` : data.state === 'received' ? `Client received ${data.result.bytes_received} bytes.` : String(data.result)
      const outcome = { kind: data.state, text, replay }
      setResult(outcome)
      setTerminalApiResult(outcome)
      setTerminalHistory(prev => [
        { id: `${scenario}-${Date.now()}`, scenario, title, replay, status: data.state, text, at: new Date().toLocaleTimeString() },
        ...prev,
      ].slice(0, 6))
    } catch (error) {
      const outcome = { kind: 'failed', replay, text: error.message || 'The request failed.' }
      setResult(outcome)
      setTerminalApiResult(outcome)
      setTerminalHistory(prev => [
        { id: `${scenario}-${Date.now()}`, scenario, title, replay, status: 'failed', text: outcome.text, at: new Date().toLocaleTimeString() },
        ...prev,
      ].slice(0, 6))
    } finally {
      setActive(null)
    }
  }

  if (isVictim) return <VictimMonitor snapshot={snapshot} stale={stale} />

  return (
    <div className="min-h-screen bg-[#070b12] bg-[radial-gradient(ellipse_at_top_left,_rgba(54,123,240,0.12),_transparent_45%),radial-gradient(ellipse_at_bottom_right,_rgba(244,63,94,0.08),_transparent_45%)] text-slate-100">
      <header className="sticky top-0 z-20 border-b border-sky-500/20 bg-[#0b111c]/95 backdrop-blur-md">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3 px-4 py-3.5 sm:px-8">
          <div className="flex items-center gap-3 font-semibold tracking-tight">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg border border-sky-500/40 bg-sky-500/15 text-sky-300">
              <Terminal size={17} aria-hidden="true" />
            </div>
            <span>Kali Linux</span>
            <span className="rounded border border-rose-500/30 bg-rose-500/10 px-2 py-0.5 font-mono text-[11px] font-medium text-rose-300">
              root㉿kali
            </span>
            <span className="hidden rounded border border-sky-500/20 bg-sky-500/10 px-2 py-0.5 font-mono text-[10px] uppercase tracking-wider text-sky-300 sm:inline-block">
              Red Team Console
            </span>
          </div>
          <Status tone={live ? 'good' : stale ? 'warn' : 'neutral'}>{live ? 'SOC connected' : stale ? 'Connection interrupted' : 'Checking SOC connection'}</Status>
        </div>
      </header>
      <main className="mx-auto max-w-6xl space-y-6 px-4 py-7 sm:px-8 sm:py-10">
        <motion.section
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.35 }}
          className="relative overflow-hidden rounded-xl border border-sky-500/25 bg-gradient-to-br from-[#101a2d] via-[#0b1220] to-[#080d17] p-5 sm:p-8"
        >
          <div className="pointer-events-none absolute right-0 top-0 h-44 w-44 rounded-full bg-sky-500/10 blur-3xl" />
          <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2 font-mono text-xs text-sky-300"><Box aria-hidden="true" size={15} /> KALI-ROLLING · vm-attacker-01</div>
            <div className="flex items-center gap-2 rounded-full border border-slate-700/80 bg-[#070b12]/90 px-3 py-1 text-xs text-slate-300">
              <Activity size={13} className={ready ? 'text-emerald-400' : 'text-amber-300'} aria-hidden="true" />
              <span>{ready ? 'Target link ready' : 'Awaiting nodes'}</span>
            </div>
          </div>
          <h1 className="text-3xl font-semibold tracking-tight text-white sm:text-4xl">Attacker Terminal &amp; Control Room</h1>
          <p className="mt-2 max-w-2xl text-sm leading-relaxed text-slate-300">Click any attack module or file transfer below to launch a live Kali terminal session against the victim.</p>
          {/* Animated link indicator between Attacker & Victim */}
          <div className="mt-5 flex items-center gap-3 rounded-lg border border-slate-700/60 bg-[#070b12]/80 px-4 py-2.5 text-xs">
            <span className="font-mono text-rose-300">root㉿kali (vm-attacker-01)</span>
            <svg className="h-3 flex-1" viewBox="0 0 200 12" preserveAspectRatio="none" aria-hidden="true">
              <line
                x1="0" y1="6" x2="200" y2="6"
                stroke={active ? '#f43f5e' : ready ? '#38bdf8' : '#475569'}
                strokeWidth="2"
                className={ready || active ? 'animate-flow-dash' : ''}
              />
            </svg>
            <span className="font-mono text-emerald-300">{victimNode?.ip_address || '192.0.2.20'} (vm-endpoint-01)</span>
          </div>

          {/* Embedded Kali Terminal Dock */}
          <div className="mt-4 overflow-hidden rounded-lg border border-slate-800 bg-[#05080f] font-mono text-xs">
            <div className="flex items-center justify-between border-b border-slate-800/90 bg-[#0d1422] px-3 py-2 text-[11px] text-slate-400">
              <span className="flex items-center gap-2">
                <span className="h-2 w-2 rounded-full bg-rose-500/80" />
                <span className="h-2 w-2 rounded-full bg-amber-400/80" />
                <span className="h-2 w-2 rounded-full bg-emerald-400/80" />
                <span className="ml-1 text-slate-300">qterminal — root@kali:~/exploits</span>
              </span>
              <span className="text-sky-400">Interactive dialog opens on attack</span>
            </div>
            <div className="space-y-1.5 p-3 text-slate-300">
              <div>
                <span className="text-sky-400">┌──(</span>
                <span className="font-bold text-rose-400">root㉿kali</span>
                <span className="text-sky-400">)-[</span>
                <span className="text-slate-200">~/exploits</span>
                <span className="text-sky-400">]</span>
              </div>
              <div className="flex items-center gap-2">
                <span className="text-sky-400">└─#</span>
                <span className="text-cyan-200">
                  {terminalHistory.length
                    ? `last_run: "${terminalHistory[0].title}" [${terminalHistory[0].status}]`
                    : 'ready — select an attack module below to execute in terminal'}
                </span>
                <span className="inline-block h-3.5 w-1.5 animate-pulse bg-sky-400" aria-hidden="true" />
              </div>
              {terminalHistory.slice(0, 3).map(entry => (
                <div key={entry.id} className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-800/60 pt-1 text-[11px] text-slate-400">
                  <span>[{entry.at}] {entry.title}</span>
                  <span className={entry.status === 'failed' ? 'text-rose-400' : 'text-emerald-400'}>
                    {entry.status === 'failed' ? 'EXIT 1' : 'EXIT 0'} · {entry.text}
                  </span>
                </div>
              ))}
            </div>
          </div>
        </motion.section>

        {(stale || snapshot?.backend_available === false) && (
          <p role="status" className="rounded-lg border border-amber-400/20 bg-amber-400/10 p-3 text-sm text-amber-200">
            {stale ? 'Connection interrupted. Displayed records are from the last successful poll.' : 'The portal has not received a response from the SOC.'}
          </p>
        )}

        {isBlocked && (
          <p role="alert" className="rounded-lg border border-rose-500/40 bg-rose-500/15 p-3.5 text-sm text-rose-200">
            <strong className="font-semibold text-rose-100">Unable to reach target — Firewall block active:</strong>{' '}
            SOC blocked IP(s) <span className="font-mono text-rose-100">{blockedIps.join(', ')}</span>. Reset blocks in SOC <strong>Responses</strong> to restore connectivity.
          </p>
        )}

        <section className="space-y-3">
          <PanelHeading icon={Waypoints} title="Container status" />
          <div className="grid gap-3 md:grid-cols-2">
            <NodeCard node={nodes.find(node => node.vm_id === 'vm-attacker-01')} name="Client container" icon={Network} delay={0.05} />
            <NodeCard node={nodes.find(node => node.vm_id === 'vm-endpoint-01')} name="Victim container" icon={Server} delay={0.1} />
          </div>
        </section>

        <motion.section
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.35, delay: 0.12 }}
          className="rounded-xl border border-[#29364c] bg-[#121b2b]/90 p-5 sm:p-6"
        >
          <PanelHeading icon={Terminal} title="Attack simulations" />
          <p className="mt-2 text-sm text-slate-400">Send sample telemetry to the Fedora SOC for analysis. Each event is marked simulated.</p>
          <div className="mt-4 grid gap-3 sm:grid-cols-2">
            {Object.entries(snapshot?.replays || {}).map(([id, name]) => {
              const isRunning = active === id
              return (
                <motion.button
                  type="button"
                  key={id}
                  whileHover={live && !active ? { y: -2, borderColor: 'rgba(34,211,238,0.6)' } : undefined}
                  whileTap={live && !active ? { scale: 0.99 } : undefined}
                  disabled={!live || Boolean(active)}
                  onClick={() => transfer(id, true)}
                  className="group relative flex items-center justify-between gap-3 overflow-hidden rounded-lg border border-cyan-400/25 bg-[#0e1726] p-4 text-left transition-colors hover:bg-[#111d30] disabled:opacity-50"
                >
                  <div>
                    <span className="block font-medium text-white">{name}</span>
                    <span className="mt-1 inline-flex items-center gap-1.5 text-sm text-cyan-300">
                      {isRunning ? (
                        <>
                          <Loader2 size={13} className="animate-spin" aria-hidden="true" />
                          Submitting…
                        </>
                      ) : (
                        <>
                          <Zap size={13} aria-hidden="true" />
                          Run simulation
                        </>
                      )}
                    </span>
                  </div>
                  <ArrowUpRight size={16} className="shrink-0 text-slate-500 transition-transform group-hover:translate-x-0.5 group-hover:-translate-y-0.5 group-hover:text-cyan-300" aria-hidden="true" />
                </motion.button>
              )
            })}
          </div>
          <AnimatePresence mode="wait">
            {result?.replay && (
              <motion.p
                key={result.text}
                initial={{ opacity: 0, y: 6 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0 }}
                role="status"
                className="mt-3 break-words rounded-lg border border-cyan-400/20 bg-cyan-400/10 p-3 text-sm text-cyan-100"
              >
                {result.text}
              </motion.p>
            )}
          </AnimatePresence>
        </motion.section>

        <TransferControls
          scenarios={snapshot?.scenarios || {}}
          executions={snapshot?.executions || []}
          ready={ready}
          active={active}
          result={result?.replay ? null : result}
          onTransfer={transfer}
        />
      </main>
      <AttackTerminalModal
        session={terminalSession}
        apiResult={terminalApiResult}
        onClose={() => {
          setTerminalSession(null)
          setTerminalApiResult(null)
        }}
      />
    </div>
  )
}
