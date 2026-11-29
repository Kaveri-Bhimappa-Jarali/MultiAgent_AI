import React from 'react'
import { NavLink } from 'react-router-dom'
import { ChevronDown, LogOut, Shield } from 'lucide-react'

const groups = {
  Overview: [['/', 'Dashboard'], ['/virtual-lab', 'Lab Machines']],
  Operations: [['/events', 'Events'], ['/detections', 'Detections'], ['/incidents', 'Incidents'], ['/responses', 'Responses']],
  Investigation: [['/agents', 'Agents'], ['/pipeline', 'Pipeline'], ['/correlation', 'Correlation'],
    ['/ai-analysis', 'AI Analysis'], ['/intelligence', 'Threat Intelligence']],
  Administration: [['/evaluation', 'Evaluation'], ['/reports', 'Reports'], ['/health-monitor', 'Ingestion Health'],
    ['/settings', 'Settings'], ['/demo', 'Demo Lab'], ['/simulation', 'VM Simulator']],
}

export function Navbar({ user, onSignOut }) {
  return <header className="border-b border-slate-800 bg-[#111b2b]">
    <div className="mx-auto flex max-w-[1560px] flex-wrap items-center gap-x-6 gap-y-3 px-4 py-3 sm:px-6">
      <NavLink to="/" className="mr-auto flex items-center gap-2 font-semibold text-white">
        <Shield size={19} className="text-cyan-300" aria-hidden="true" /> MultiAgent SOC
      </NavLink>
      <nav aria-label="SOC navigation" className="order-last flex w-full flex-wrap gap-1 lg:order-none lg:w-auto">
        {Object.entries(groups).map(([group, links]) => <details key={group} className="relative">
          <summary className="flex cursor-pointer list-none items-center gap-1 rounded-md px-2.5 py-2 text-sm text-slate-200 hover:bg-slate-800">
            {group}<ChevronDown size={13} aria-hidden="true" />
          </summary>
          <div className="absolute left-0 z-20 mt-1 w-44 rounded-lg border border-slate-700 bg-[#111b2b] p-1 shadow-xl">
            {links.map(([to,label]) => <NavLink key={to} to={to} end={to === '/'}
              onClick={e => { e.currentTarget.closest('details').open = false }}
              className={({isActive}) => `block rounded px-3 py-2 text-sm ${isActive ? 'bg-cyan-500/10 text-cyan-200' : 'text-slate-200 hover:bg-slate-800'}`}>
              {label}
            </NavLink>)}
          </div>
        </details>)}
      </nav>
      <div className="ml-auto flex items-center gap-3">
        <div className="text-right text-xs"><p className="font-medium text-white">{user.username}</p><p className="text-slate-400">{user.role}</p></div>
        <button type="button" onClick={onSignOut} className="inline-flex items-center gap-1 rounded-md border border-slate-700 px-2.5 py-2 text-sm hover:bg-slate-800">
          <LogOut size={15} aria-hidden="true" /> Sign out
        </button>
      </div>
    </div>
  </header>
}
