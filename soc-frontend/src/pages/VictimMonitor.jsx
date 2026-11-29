import React, { useState } from 'react'
import { Activity, FileOutput, FlaskConical, Monitor, Radio, ShieldCheck } from 'lucide-react'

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

  return <div className="min-h-screen bg-[#f2f4f7] text-[#182d3a]">
    <header className="bg-[#102e38] text-white"><div className="mx-auto flex max-w-5xl flex-wrap items-center justify-between gap-3 px-5 py-4 sm:px-8">
      <span className="flex items-center gap-2 font-semibold"><ShieldCheck size={22} className="text-teal-300" /> MultiAgent SOC</span>
      <span className="flex items-center gap-2 text-sm"><Radio size={15} aria-hidden="true" />{unavailable ? 'Connection interrupted' : snapshot ? 'Connected to Fedora' : 'Connecting…'}</span>
    </div></header>
    <main className="mx-auto max-w-5xl px-5 py-7 sm:px-8 sm:py-10">
      <h1 className="text-4xl font-semibold tracking-tight sm:text-5xl">Victim monitor</h1>
      <p className="mt-2 text-base text-slate-600">Follow file transfers from the victim and see what each attack simulation represents.</p>
      {(unavailable || incomplete) && <p role="status" className="mt-4 rounded-lg bg-amber-100 p-3 text-sm text-amber-950">{unavailable ? 'Live updates interrupted. Displayed activity may be out of date.' : 'Part of the activity feed is unavailable.'}</p>}
      <div role="group" aria-label="Filter activity" className="my-6 flex flex-wrap gap-2">{['All', 'Observed', 'Simulation'].map(value =>
        <button type="button" aria-pressed={filter === value} key={value} onClick={() => setFilter(value)}
          className={`rounded-full border px-4 py-2 text-sm font-semibold ${filter === value ? 'border-[#184c50] bg-[#184c50] text-white' : 'border-slate-300 bg-white'}`}>
          {{All: 'All activity', Observed: 'Victim observations', Simulation: 'Simulations'}[value]}</button>)}</div>
      <div className="grid gap-4 md:grid-cols-[2fr_1fr]">
        <section className="min-w-0 rounded-2xl bg-[#163e46] p-6 text-white sm:p-8">
          <div className="flex flex-wrap items-center gap-2 text-sm text-teal-100"><Icon size={19} />Latest activity{latest && <span className="rounded bg-white/10 px-2 py-1">{latest.label || latest.kind}</span>}</div>
          <h2 className="mt-5 break-words text-3xl font-semibold tracking-tight">{latest?.title || (unavailable || incomplete ? 'Activity unavailable' : snapshot ? 'Waiting for activity' : 'Loading activity…')}</h2>
          <p className="mt-3 break-words text-base leading-relaxed text-teal-50">{latest?.description || 'Run a simulation or file transfer from the attacker portal to follow it here.'}</p>
          {latest && <time className="mt-5 block text-sm text-teal-200" dateTime={latest.timestamp}>{when(latest.timestamp)}</time>}
        </section>
        <aside className="rounded-2xl border border-slate-200 bg-white p-6"><Monitor size={24} className="text-teal-700" /><h2 className="mt-4 text-xl font-semibold">Victim device</h2>
          <p className="mt-2 text-sm text-slate-600">{unavailable || !victim ? 'Device status unavailable' : connected ? 'Reporting to Fedora' : 'Waiting for the victim to report'}</p>
          {victim?.last_heartbeat_at && <p className="mt-4 border-t pt-3 text-sm text-slate-600">Last check-in<br/><time>{when(victim.last_heartbeat_at)}</time></p>}
        </aside>
      </div>
      <section className="mt-8"><h2 className="flex items-center gap-2 text-xl font-semibold"><Activity size={19}/> Activity history</h2>
        <ul className="mt-3 divide-y divide-slate-200 rounded-xl border border-slate-200 bg-white">{recent.map(item => <li key={item.id} className="px-5 py-4">
          <details><summary className="cursor-pointer break-words text-base font-semibold"><span className="mr-2 text-xs font-semibold uppercase tracking-wide text-teal-700">{item.kind}</span>{item.title}
            <time className="mt-1 block text-xs font-normal text-slate-500 sm:float-right sm:ml-3">{when(item.timestamp)}</time></summary>
            <p className="mt-3 break-words text-sm">{item.description}</p>{item.details && <p className="mt-2 break-all font-mono text-xs text-slate-500">{item.details}</p>}
          </details></li>)}</ul>
        {!recent.length && <p className="py-4 text-sm text-slate-600">{unavailable || incomplete ? 'History unavailable.' : 'No entries to display yet.'}</p>}
      </section>
    </main></div>
}
