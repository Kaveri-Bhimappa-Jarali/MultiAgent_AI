import VictimMonitor from './VictimMonitor'
import React, { useEffect, useState } from 'react'
import {
  ArrowDownToLine, ArrowUpRight, Box, FileText, Fingerprint,
  List, Network, Server, Shield, Terminal, Waypoints,
} from 'lucide-react'

const fixtureDetails = {
  public: { icon: FileText, path: 'public/product-brochure.txt', description: 'A baseline transfer for comparison.' },
  confidential: { icon: Shield, path: 'confidential/quarterly-report.txt', description: 'A transfer from the protected demo folder.' },
  credentials: { icon: Fingerprint, path: 'credentials/demo-passwords.txt', description: 'A transfer from the demo credentials folder.' },
}

const dateLabel = value => value ? new Date(value).toLocaleString() : 'Unavailable'
const stateLabel = value => value?.replaceAll('_', ' ').toLowerCase() || 'unavailable'
const nodeOnline = node => ['CONNECTED', 'RECEIVING_TELEMETRY'].includes(node?.status)

function Status({ children, tone = 'neutral' }) {
  const tones = {
    good: 'border-emerald-400/20 bg-emerald-400/10 text-emerald-300',
    warn: 'border-amber-400/20 bg-amber-400/10 text-amber-200',
    neutral: 'border-slate-700 bg-slate-900 text-slate-300',
  }
  return <span className={`inline-flex w-fit items-center gap-2 rounded-full border px-3 py-1 text-xs font-medium ${tones[tone]}`}>
    <span aria-hidden="true" className="h-1.5 w-1.5 rounded-full bg-current" />{children}
  </span>
}

function NodeCard({ node, name, icon: Icon }) {
  return <article className="rounded-xl border border-[#29364c] bg-[#121b2b] p-5">
    <div className="flex flex-wrap items-center justify-between gap-3">
      <div className="flex items-center gap-3">
        <div className="rounded-lg border border-cyan-500/20 bg-cyan-500/10 p-2.5 text-cyan-200"><Icon size={19} aria-hidden="true" /></div>
        <div><h3 className="font-semibold text-white">{node?.name || name}</h3>
          <p className="font-mono text-xs text-slate-400">{node?.ip_address || 'Address unavailable'}</p></div>
      </div>
      <Status tone={nodeOnline(node) ? 'good' : 'warn'}>{stateLabel(node?.status)}</Status>
    </div>
    <dl className="mt-5 grid gap-x-5 gap-y-3 border-t border-slate-700/70 pt-4 text-xs sm:grid-cols-2">
      <div><dt className="text-slate-400">HTTP service</dt><dd className="mt-1 text-slate-100">{!node ? 'Unavailable' : node.service_available ? 'Responding' : 'Unavailable'}</dd></div>
      <div><dt className="text-slate-400">Last heartbeat</dt><dd className="mt-1 font-mono">{dateLabel(node?.last_heartbeat_at)}</dd></div>
      <div><dt className="text-slate-400">Collector sources</dt><dd className="mt-1">{node?.active_collectors?.join(', ') || 'Unavailable'}</dd></div>
      <div><dt className="text-slate-400">Last telemetry</dt><dd className="mt-1 font-mono">{dateLabel(node?.last_telemetry_at)}</dd></div>
    </dl>
  </article>
}

function PanelHeading({ icon: Icon, title, children }) {
  return <div className="flex flex-wrap items-start justify-between gap-3">
    <h2 className="flex items-center gap-2 text-lg font-semibold tracking-tight text-white"><Icon size={18} className="text-cyan-200" aria-hidden="true" />{title}</h2>
    {children}
  </div>
}

function TransferControls({ scenarios, executions, ready, active, result, onTransfer }) {
  return <div className="grid gap-5 lg:grid-cols-[minmax(0,1.6fr)_minmax(0,1fr)]">
    <section className="rounded-xl border border-[#29364c] bg-[#121b2b] p-5 sm:p-6">
      <PanelHeading icon={ArrowDownToLine} title="File transfer controls" />
      <p className="mt-2 text-sm text-slate-400">The client requests a bundled file from the victim. The SOC evaluates the resulting telemetry independently.</p>
      {!ready && <p role="status" className="mt-4 rounded-lg border border-amber-400/20 bg-amber-400/10 p-3 text-sm text-amber-200">Waiting for both container services and collectors.</p>}
      <div className="mt-4 space-y-3">{Object.entries(scenarios).map(([id, title]) => {
        const fixture = fixtureDetails[id]
        if (!fixture) return null
        const Icon = fixture.icon
        return <article key={id} className="flex flex-wrap items-center gap-3 rounded-lg border border-[#2d3b52] bg-[#0e1726] p-4">
          <Icon className="shrink-0 text-cyan-300" size={20} aria-hidden="true" />
          <div className="min-w-0 flex-1 basis-48">
            <h3 className="font-medium text-white">{title}</h3>
            <code className="break-all text-xs text-slate-400">{fixture.path}</code>
            <p className="mt-1 text-xs text-slate-300">{fixture.description}</p>
          </div>
          <button type="button" aria-label={`Run transfer: ${title}`} disabled={!ready || Boolean(active)} onClick={() => onTransfer(id)}
            className="inline-flex min-h-10 items-center gap-2 rounded-md bg-cyan-300 px-4 text-sm font-semibold text-[#08202a] hover:bg-cyan-200 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-cyan-300 disabled:cursor-not-allowed disabled:opacity-45">
            {active === id ? 'Transferring…' : 'Run transfer'} <ArrowUpRight size={15} aria-hidden="true" />
          </button>
        </article>
      })}</div>
      {result && <p role={result.kind === 'failed' ? 'alert' : 'status'} className={`mt-4 rounded-lg border p-3 text-sm ${result.kind === 'failed' ? 'border-red-400/25 bg-red-400/10 text-red-200' : 'border-cyan-400/20 bg-cyan-400/10 text-cyan-100'}`}>
        {result.text}
      </p>}
    </section>
    <div className="space-y-5">
      <section className="rounded-xl border border-[#29364c] bg-[#121b2b] p-5">
        <PanelHeading icon={List} title="Transfer history" />
        {executions.length === 0 && <p className="mt-3 text-sm text-slate-400">No transfers in this portal session.</p>}
        <ul className="mt-2 max-h-80 divide-y divide-slate-700/70 overflow-auto">{executions.map(item => <li key={item.id} className="py-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="text-sm font-medium">{scenarios[item.scenario] || item.scenario}</span>
            <Status tone={item.state === 'received' ? 'good' : item.state === 'failed' ? 'warn' : 'neutral'}>{stateLabel(item.state)}</Status>
          </div>
          <p className="mt-1 font-mono text-xs text-slate-400">{dateLabel(item.started_at)}{item.result?.bytes_received != null ? ` · ${item.result.bytes_received} bytes received` : ''}</p>
        </li>)}</ul>
      </section>

    </div>
  </div>
}

export function DockerLab({ role }) {
  const [snapshot, setSnapshot] = useState(null)
  const [stale, setStale] = useState(false)
  const [active, setActive] = useState(null)
  const [result, setResult] = useState(null)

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

  async function transfer(scenario, replay = false) {
    setActive(scenario)
    setResult({ kind: 'pending', replay, text: replay ? 'Submitting simulated events…' : 'Waiting for the client to receive the file…' })
    try {
      // getRandomValues is also available on the lab's HTTP origin.
      const values = crypto.getRandomValues(new Uint8Array(16))
      const hex = Array.from(values, value => value.toString(16).padStart(2, '0')).join('')
      const requestId = [hex.slice(0, 8), hex.slice(8, 12), hex.slice(12, 16), hex.slice(16, 20), hex.slice(20)].join('-')
      const res = await fetch(`/lab/attacker/api/${replay ? 'replay' : 'transfer'}/${scenario}`, { method: 'POST', headers: { 'X-Lab-Request': requestId } })
      const data = await res.json()
      if (!res.ok) throw new Error(typeof data.detail === 'string' ? data.detail : 'The request failed.')
      const text = replay ? `${data.records} simulated events stored. In Fedora Events, search for ${data.run_id}.` : data.state === 'received' ? `Client received ${data.result.bytes_received} bytes.` : String(data.result)
      setResult({ kind: data.state, text, replay })
    } catch (error) {
      setResult({ kind: 'failed', replay, text: error.message || 'The request failed.' })
    } finally {
      setActive(null)
    }
  }

  if (isVictim) return <VictimMonitor snapshot={snapshot} stale={stale} />

  return <div className="min-h-screen bg-[#0c1320] text-slate-100">
    <header className="border-b border-[#263349] bg-[#101929]">
      <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3 px-4 py-4 sm:px-8">
        <div className="flex items-center gap-2 font-semibold tracking-tight"><Shield size={21} className="text-cyan-300" aria-hidden="true" /> MultiAgent SOC</div>
        <Status tone={live ? 'good' : stale ? 'warn' : 'neutral'}>{live ? 'SOC connected' : stale ? 'Connection interrupted' : 'Checking SOC connection'}</Status>
      </div>
    </header>
    <main className="mx-auto max-w-6xl space-y-6 px-4 py-7 sm:px-8 sm:py-10">
      <section className="rounded-xl border border-[#2a3b52] bg-gradient-to-br from-[#17273e] to-[#101929] p-5 sm:p-8">
        <div className="mb-3 flex items-center gap-2 text-sm text-cyan-200"><Box aria-hidden="true" size={16} /> Docker lab on Fedora</div>
        <h1 className="text-3xl font-semibold tracking-tight text-white sm:text-4xl">Client control room</h1>
        <p className="mt-3 max-w-xl text-sm leading-relaxed text-slate-300">Run controlled file transfers and track what the client actually received.</p>
      </section>
      {(stale || snapshot?.backend_available === false) && <p role="status" className="rounded-lg border border-amber-400/20 bg-amber-400/10 p-3 text-sm text-amber-200">
        {stale ? 'Connection interrupted. Displayed records are from the last successful poll.' : 'The portal has not received a response from the SOC.'}
      </p>}
      <section className="space-y-3">
        <PanelHeading icon={Waypoints} title="Container status" />
        <div className="grid gap-3 md:grid-cols-2">
          <NodeCard node={nodes.find(node => node.vm_id === 'vm-attacker-01')} name="Client container" icon={Network} />
          <NodeCard node={nodes.find(node => node.vm_id === 'vm-endpoint-01')} name="Victim container" icon={Server} />
        </div>
      </section>
      <section className="rounded-xl border border-[#29364c] bg-[#121b2b] p-5">
        <PanelHeading icon={Terminal} title="Attack simulations" />
        <p className="mt-2 text-sm text-slate-400">Send sample telemetry to the Fedora SOC for analysis. Each event is marked simulated.</p>
        <div className="mt-4 grid gap-3 sm:grid-cols-2">{Object.entries(snapshot?.replays || {}).map(([id, name]) =>
          <button type="button" key={id} disabled={!live || Boolean(active)} onClick={() => transfer(id, true)}
            className="rounded-lg border border-cyan-400/30 bg-[#0e1726] p-4 text-left hover:border-cyan-300 disabled:opacity-50">
            <span className="block font-medium">{name}</span><span className="text-sm text-cyan-300">{active === id ? 'Submitting…' : 'Run simulation'}</span>
          </button>)}</div>
        {result?.replay && <p role="status" className="mt-3 break-words text-sm">{result.text}</p>}
      </section>
        <TransferControls scenarios={snapshot?.scenarios || {}} executions={snapshot?.executions || []}
          ready={ready} active={active} result={result?.replay ? null : result} onTransfer={transfer} />
    </main>
  </div>
}
