import React, { useState } from 'react'
import { AnimatePresence, motion } from 'framer-motion'
import { Activity, ChevronDown, FileOutput, FlaskConical, Monitor, Radio, ShieldCheck } from 'lucide-react'

const lessons = {
  scan: ['Several ports were checked', 'The sample shows one device checking multiple ports on the same server to learn which services might be reachable.'],
  banners: ['Service information was collected', 'The sample shows a device reading identifying information from three network services.'],
  ssh: ['A sign-in failed repeatedly', 'The sample shows repeated attempts to sign in with an unknown account.'],
  http: ['Web requests arrived in a burst', 'The sample shows a group of web requests reaching the same service close together.'],
  traffic: ['Network traffic spiked', 'The sample shows a burst of TCP and UDP traffic directed at one service.'],
  movement: ['Confidential report · Text file (.txt)', 'The sample represents the transfer of a confidential text document between two devices.'],
}

function observed(event) {
  const item = { id: event.event_id, timestamp: event.timestamp, kind: 'Observed', details: event.command_line }
  if (event.event_type !== 'file_transfer' || !event.file_path)
    return { ...item, title: 'The victim reported activity', description: event.command_line || event.event_type }
  const path = event.file_path.toLowerCase()
  const extension = path.split('/').pop().match(/\.([a-z0-9]{1,12})$/)?.[1]
  const formats = { txt: 'Text file', pdf: 'PDF document', doc: 'Word document', docx: 'Word document',
    xls: 'Excel spreadsheet', xlsx: 'Excel spreadsheet', csv: 'CSV table', zip: 'ZIP archive', exe: 'Executable' }
  const format = extension ? `${formats[extension] || 'File'} (.${extension})` : 'Unknown format'
  const category = path.endsWith('/confidential/quarterly-report.txt') ? 'Confidential report' :
    path.includes('/confidential/') ? 'Confidential file' : path.includes('/credentials/') ? 'Demo credential file' :
    path.endsWith('/public/product-brochure.txt') ? 'Public brochure' : path.includes('/public/') ? 'Public file' : 'Unclassified file'
  const bytes = /served (\d+) body bytes/i.exec(event.command_line || '')?.[1]
  return { ...item, title: `${category} · ${format}`, description: bytes
    ? `The victim sent ${bytes} bytes to the client.` : 'The victim reported a file transfer.',
    details: `Format identified from the filename extension. Fedora processing status: ${event.processing_status || 'unknown'}.`,
    label: 'Observed transfer' }
}

const when = timestamp => new Date(timestamp).toLocaleString(undefined, { month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit', second: '2-digit' })

export default function VictimMonitor({ snapshot, stale }) {
  const [filter, setFilter] = useState('All')
  const items = [...(snapshot?.events || []).map(observed), ...(snapshot?.simulations || []).map(run => ({
    id: run.id, timestamp: run.timestamp, kind: 'Simulation', title: lessons[run.scenario]?.[0] || 'Lab simulation',
    description: lessons[run.scenario]?.[1], details: `Fedora run ID · ${run.id}`,
  }))].sort((a, b) => Date.parse(b.timestamp) - Date.parse(a.timestamp))
  const recent = items.filter(item => filter === 'All' || item.kind === filter)
  const latest = recent[0]
  const victim = snapshot?.nodes?.find(node => node.vm_id === 'vm-endpoint-01')
  const connected = ['CONNECTED', 'RECEIVING_TELEMETRY'].includes(victim?.status)
  const unavailable = stale || snapshot?.backend_available === false
  const incomplete = snapshot && (!snapshot.events_available || !snapshot.simulations_available)
  const Icon = latest?.kind === 'Simulation' ? FlaskConical : FileOutput

  return (
    <div className="min-h-screen bg-[#f2f4f7] bg-[radial-gradient(ellipse_at_top_right,_rgba(20,184,166,0.08),_transparent_50%)] text-[#182d3a]">
      <header className="sticky top-0 z-20 bg-[#102e38]/95 text-white shadow-sm backdrop-blur-md">
        <div className="mx-auto flex max-w-5xl flex-wrap items-center justify-between gap-3 px-5 py-4 sm:px-8">
          <span className="flex items-center gap-2.5 font-semibold">
            <ShieldCheck size={22} className="text-teal-300" />
            <span>MultiAgent SOC</span>
            <span className="hidden rounded border border-teal-400/25 bg-teal-400/10 px-2 py-0.5 font-mono text-[10px] uppercase tracking-wider text-teal-200 sm:inline-block">
              Victim Monitor
            </span>
          </span>
          <span className="inline-flex items-center gap-2 rounded-full border border-white/10 bg-white/5 px-3 py-1 text-xs font-medium">
            <span className="relative flex h-2 w-2" aria-hidden="true">
              {!unavailable && snapshot && <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-teal-300 opacity-75" />}
              <span className={`relative inline-flex h-2 w-2 rounded-full ${unavailable ? 'bg-amber-300' : snapshot ? 'bg-teal-300' : 'bg-slate-400'}`} />
            </span>
            <Radio size={14} aria-hidden="true" className="text-teal-200" />
            {unavailable ? 'Connection interrupted' : snapshot ? 'Connected to Fedora' : 'Connecting…'}
          </span>
        </div>
      </header>

      <main className="mx-auto max-w-5xl px-5 py-7 sm:px-8 sm:py-10">
        <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.35 }}>
          <h1 className="text-4xl font-semibold tracking-tight sm:text-5xl">Victim monitor</h1>
          <p className="mt-2 text-base text-slate-600">Follow file transfers from the victim and see what each attack simulation represents.</p>
        </motion.div>

        {(unavailable || incomplete) && (
          <motion.p
            initial={{ opacity: 0, y: 6 }}
            animate={{ opacity: 1, y: 0 }}
            role="status"
            className="mt-4 rounded-lg border border-amber-300 bg-amber-100 p-3 text-sm text-amber-950"
          >
            {unavailable ? 'Live updates interrupted. Displayed activity may be out of date.' : 'Part of the activity feed is unavailable.'}
          </motion.p>
        )}

        <div role="group" aria-label="Filter activity" className="my-6 inline-flex flex-wrap gap-1.5 rounded-full border border-slate-200 bg-white p-1.5 shadow-sm">
          {['All', 'Observed', 'Simulation'].map(value => {
            const active = filter === value
            return (
              <button
                type="button"
                aria-pressed={active}
                key={value}
                onClick={() => setFilter(value)}
                className={`relative rounded-full px-4 py-1.5 text-sm font-semibold transition-colors ${active ? 'text-white' : 'text-slate-600 hover:text-slate-900'}`}
              >
                {active && (
                  <motion.span
                    layoutId="victim-filter-pill"
                    transition={{ type: 'spring', stiffness: 420, damping: 32 }}
                    className="absolute inset-0 rounded-full bg-[#184c50]"
                  />
                )}
                <span className="relative z-10">{{ All: 'All activity', Observed: 'Victim observations', Simulation: 'Simulations' }[value]}</span>
              </button>
            )
          })}
        </div>

        <div className="grid gap-4 md:grid-cols-[2fr_1fr]">
          <section className="relative min-w-0 overflow-hidden rounded-2xl bg-gradient-to-br from-[#163e46] via-[#13353d] to-[#0f2930] p-6 text-white shadow-lg sm:p-8">
            <div className="pointer-events-none absolute -right-12 -top-12 h-44 w-44 rounded-full bg-teal-400/10 blur-2xl" />
            <AnimatePresence mode="wait">
              <motion.div
                key={latest?.id || 'empty'}
                initial={{ opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -8 }}
                transition={{ duration: 0.25 }}
              >
                <div className="flex flex-wrap items-center gap-2 text-sm text-teal-100">
                  <span className="inline-flex h-8 w-8 items-center justify-center rounded-lg bg-white/10">
                    <Icon size={17} />
                  </span>
                  <span>Latest activity</span>
                  {latest && (
                    <span className="rounded-full border border-teal-300/25 bg-teal-400/15 px-2.5 py-0.5 text-xs font-medium text-teal-100">
                      {latest.label || latest.kind}
                    </span>
                  )}
                </div>
                <h2 className="mt-5 break-words text-3xl font-semibold tracking-tight">
                  {latest?.title || (unavailable || incomplete ? 'Activity unavailable' : snapshot ? 'Waiting for activity' : 'Loading activity…')}
                </h2>
                <p className="mt-3 break-words text-base leading-relaxed text-teal-50/90">
                  {latest?.description || 'Run a simulation or file transfer from the attacker portal to follow it here.'}
                </p>
                {latest && (
                  <time className="mt-5 inline-block rounded bg-black/20 px-2.5 py-1 font-mono text-xs text-teal-200" dateTime={latest.timestamp}>
                    {when(latest.timestamp)}
                  </time>
                )}
              </motion.div>
            </AnimatePresence>
          </section>

          <motion.aside
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.35, delay: 0.08 }}
            className="flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-6 shadow-sm transition-shadow hover:shadow-md"
          >
            <div>
              <div className="flex items-center justify-between">
                <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-teal-50 text-teal-700">
                  <Monitor size={22} />
                </div>
                <span className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-medium ${
                  unavailable || !victim
                    ? 'bg-slate-100 text-slate-600'
                    : connected
                    ? 'bg-emerald-50 text-emerald-700'
                    : 'bg-amber-50 text-amber-700'
                }`}>
                  <span className="relative flex h-2 w-2" aria-hidden="true">
                    {connected && !unavailable && <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-emerald-500 opacity-65" />}
                    <span className={`relative inline-flex h-2 w-2 rounded-full ${connected && !unavailable ? 'bg-emerald-500' : 'bg-amber-500'}`} />
                  </span>
                  {unavailable || !victim ? 'Offline' : connected ? 'Online' : 'Pending'}
                </span>
              </div>
              <h2 className="mt-4 text-xl font-semibold">Victim device</h2>
              <p className="mt-2 text-sm text-slate-600">
                {unavailable || !victim ? 'Device status unavailable' : connected ? 'Reporting to Fedora' : 'Waiting for the victim to report'}
              </p>
            </div>
            {victim?.last_heartbeat_at && (
              <p className="mt-4 border-t border-slate-100 pt-3 text-xs text-slate-500">
                Last check-in<br />
                <time className="font-mono text-sm text-slate-700">{when(victim.last_heartbeat_at)}</time>
              </p>
            )}
          </motion.aside>
        </div>

        <section className="mt-8">
          <h2 className="flex items-center gap-2 text-xl font-semibold">
            <Activity size={19} className="text-teal-700" />
            Activity history
            <span className="ml-1 rounded-full bg-slate-200/80 px-2.5 py-0.5 text-xs font-medium text-slate-700">{recent.length}</span>
          </h2>
          <ul className="mt-3 divide-y divide-slate-200 overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
            <AnimatePresence initial={false}>
              {recent.map((item, idx) => (
                <motion.li
                  key={item.id}
                  initial={{ opacity: 0, y: 8 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ duration: 0.2, delay: Math.min(idx * 0.03, 0.25) }}
                  className="px-5 py-4 transition-colors hover:bg-slate-50/80"
                >
                  <details className="group">
                    <summary className="flex cursor-pointer list-none flex-wrap items-center justify-between gap-2 break-words text-base font-semibold">
                      <span className="flex flex-wrap items-center gap-2">
                        <span className={`rounded-full px-2 py-0.5 text-[11px] font-semibold uppercase tracking-wide ${
                          item.kind === 'Simulation' ? 'bg-indigo-50 text-indigo-700' : 'bg-teal-50 text-teal-700'
                        }`}>
                          {item.kind}
                        </span>
                        <span>{item.title}</span>
                      </span>
                      <span className="flex items-center gap-2 text-xs font-normal text-slate-500">
                        <time className="font-mono">{when(item.timestamp)}</time>
                        <ChevronDown size={15} className="transition-transform group-open:rotate-180" aria-hidden="true" />
                      </span>
                    </summary>
                    <p className="mt-3 break-words text-sm text-slate-700">{item.description}</p>
                    {item.details && <p className="mt-2 break-all rounded bg-slate-100 px-2.5 py-1.5 font-mono text-xs text-slate-600">{item.details}</p>}
                  </details>
                </motion.li>
              ))}
            </AnimatePresence>
          </ul>
          {!recent.length && (
            <p className="py-4 text-sm text-slate-600">{unavailable || incomplete ? 'History unavailable.' : 'No entries to display yet.'}</p>
          )}
        </section>
      </main>
    </div>
  )
}
