import React, { useEffect, useRef, useState } from 'react'
import { AnimatePresence, motion } from 'framer-motion'
import { CheckCircle2, Loader2, Terminal, X, XCircle } from 'lucide-react'

function buildCommandScript(scenario, replay, targetIp) {
  const victim = targetIp || '192.0.2.20'

  if (!replay) {
    const fileMap = {
      public: '/demo-data/public/product-brochure.txt',
      confidential: '/demo-data/confidential/quarterly-report.txt',
      credentials: '/demo-data/credentials/demo-passwords.txt',
    }
    const path = fileMap[scenario] || `/demo-data/${scenario}`
    return [
      { kind: 'cmd', text: `id && uname -a` },
      { kind: 'out', text: `uid=0(root) gid=0(root) groups=0(root) · Linux kali 6.8.11-amd64` },
      { kind: 'cmd', text: `curl -i -sS http://${victim}:8080${path}` },
      { kind: 'out', text: `HTTP/1.1 200 OK` },
      { kind: 'out', text: `Content-Type: text/plain; charset=utf-8` },
      { kind: 'cmd', text: `sha256sum $(basename "${path}")` },
      { kind: 'out', text: `a4f9c2e1...  ${path.split('/').pop()} [exfiltrated]` },
      { kind: 'sys', text: `Telemetry dispatched to SOC ingestion pipeline...` },
    ]
  }

  const scripts = {
    scan: [
      { kind: 'cmd', text: `nmap -sT -p 20-35 --open -T4 ${victim}` },
      { kind: 'out', text: `Starting Nmap 7.94 ( https://nmap.org )` },
      { kind: 'out', text: `Scanning ${victim} [16 ports]` },
      { kind: 'out', text: `Discovered open port 22/tcp on ${victim}` },
      { kind: 'out', text: `20/tcp-35/tcp sweep completed (16 TCP probes)` },
      { kind: 'sys', text: `Correlating port sweep telemetry in SOC blackboard...` },
    ],
    banners: [
      { kind: 'cmd', text: `nmap -sV -p 22,80,25 --version-intensity 3 ${victim}` },
      { kind: 'out', text: `22/tcp open  ssh     OpenSSH 9.6 (protocol 2.0)` },
      { kind: 'out', text: `80/tcp open  http    nginx/1.24.0` },
      { kind: 'out', text: `25/tcp open  smtp    Postfix smtpd` },
      { kind: 'cmd', text: `nc -nv -w 1 ${victim} 22 80 25` },
      { kind: 'sys', text: `3 service banners captured and forwarded to SOC...` },
    ],
    ssh: [
      { kind: 'cmd', text: `hydra -l demo-unknown -P /usr/share/wordlists/demo.txt ssh://${victim} -t 4` },
      { kind: 'out', text: `[ATTEMPT] target ${victim}:22 - login "demo-unknown" [1/8]` },
      { kind: 'out', text: `Failed password for invalid user demo-unknown from 192.0.2.10` },
      { kind: 'out', text: `[ATTEMPT] target ${victim}:22 - login "demo-unknown" [8/8]` },
      { kind: 'cmd', text: `journalctl -u ssh -n 3 --no-pager` },
      { kind: 'sys', text: `AuthenticationAgent evaluating brute-force burst (RULE-AUTH-001)...` },
    ],
    http: [
      { kind: 'cmd', text: `hey -n 20 -c 5 -m GET http://${victim}:80/` },
      { kind: 'out', text: `Dispatching 20 HTTP GET requests to http://${victim}:80/...` },
      { kind: 'out', text: `Status code distribution: [200] 20 responses` },
      { kind: 'out', text: `Requests/sec: 142.85 | Avg latency: 11.4ms` },
      { kind: 'sys', text: `EndpointAgent & AnomalyDetectionAgent analyzing HTTP burst...` },
    ],
    traffic: [
      { kind: 'cmd', text: `hping3 -S -p 8080 -c 10 --fast ${victim} && nping --udp -p 8080 -c 10 ${victim}` },
      { kind: 'out', text: `HPING ${victim}: S set, 40 headers + 0 data bytes (10 packets)` },
      { kind: 'out', text: `SENT (0.41s) 10 UDP packets to ${victim}:8080` },
      { kind: 'out', text: `Burst summary: 20 TCP/UDP flows emitted` },
      { kind: 'sys', text: `NetworkMonitoringAgent scoring flow spike (RULE-ML-001)...` },
    ],
    movement: [
      { kind: 'cmd', text: `curl -sS -O http://${victim}/demo-data/confidential/quarterly-report.txt` },
      { kind: 'out', text: `Connected to ${victim} port 80 (#0)` },
      { kind: 'out', text: `GET /demo-data/confidential/quarterly-report.txt HTTP/1.1 -> 200 OK` },
      { kind: 'cmd', text: `ls -lh quarterly-report.txt && wc -c quarterly-report.txt` },
      { kind: 'out', text: `37 quarterly-report.txt (confidential payload transferred)` },
      { kind: 'sys', text: `MaliciousBehaviourAgent & AttackPathAgent mapping lateral movement...` },
    ],
  }

  return scripts[scenario] || [
    { kind: 'cmd', text: `./run-scenario.sh --target ${victim} --scenario ${scenario}` },
    { kind: 'out', text: `Executing simulated scenario "${scenario}" against ${victim}...` },
    { kind: 'sys', text: `Forwarding telemetry to SOC backend...` },
  ]
}

export function AttackTerminalModal({ session, apiResult, onClose }) {
  const [visibleCount, setVisibleCount] = useState(0)
  const [sequenceDone, setSequenceDone] = useState(false)
  const scrollRef = useRef(null)

  const lines = session ? buildCommandScript(session.scenario, session.replay, session.targetIp) : []
  const isFinished = sequenceDone && Boolean(apiResult)
  const isBlocked = isFinished && apiResult?.kind === 'blocked'
  const isFailed = isFinished && (apiResult?.kind === 'failed' || isBlocked)

  useEffect(() => {
    if (!session) return
    setVisibleCount(0)
    setSequenceDone(false)

    const total = lines.length
    let current = 0
    const interval = setInterval(() => {
      current += 1
      setVisibleCount(current)
      if (current >= total) {
        clearInterval(interval)
        setTimeout(() => setSequenceDone(true), 350)
      }
    }, 380)

    return () => clearInterval(interval)
  }, [session?.id])

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight
    }
  }, [visibleCount, isFinished])

  useEffect(() => {
    if (!session) return
    const onKeyDown = e => {
      if (e.key === 'Escape' && isFinished) onClose()
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [session, isFinished, onClose])

  const progress = lines.length
    ? isFinished
      ? 100
      : Math.min(92, Math.round((visibleCount / lines.length) * 90))
    : 0

  return (
    <AnimatePresence>
      {session && (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm"
          role="dialog"
          aria-modal="true"
          aria-label="Attack execution terminal"
        >
          <motion.div
            initial={{ opacity: 0, scale: 0.95, y: 16 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={{ opacity: 0, scale: 0.96, y: 12 }}
            transition={{ type: 'spring', stiffness: 360, damping: 28 }}
            className="w-full max-w-2xl overflow-hidden rounded-xl border border-cyan-500/30 bg-[#080d17] shadow-[0_24px_80px_rgba(0,0,0,0.75)]"
          >
            {/* Terminal Title Bar */}
            <div className="flex items-center justify-between border-b border-slate-800 bg-[#0f1726] px-4 py-3">
              <div className="flex items-center gap-3">
                <div className="flex items-center gap-1.5" aria-hidden="true">
                  <span className="h-2.5 w-2.5 rounded-full bg-rose-500/80" />
                  <span className="h-2.5 w-2.5 rounded-full bg-amber-400/80" />
                  <span className="h-2.5 w-2.5 rounded-full bg-emerald-400/80" />
                </div>
                <div className="flex items-center gap-2 font-mono text-xs text-slate-300">
                  <Terminal size={14} className="text-sky-400" aria-hidden="true" />
                  <span>root@kali: ~/exploits/{session.scenario}</span>
                </div>
              </div>
              <div className="flex items-center gap-2">
                <span className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 font-mono text-[11px] font-medium ${
                  !isFinished
                    ? 'border-cyan-400/30 bg-cyan-400/10 text-cyan-300'
                    : isFailed
                    ? 'border-rose-400/30 bg-rose-400/10 text-rose-300'
                    : 'border-emerald-400/30 bg-emerald-400/10 text-emerald-300'
                }`}>
                  {!isFinished ? (
                    <Loader2 size={12} className="animate-spin" aria-hidden="true" />
                  ) : isFailed ? (
                    <XCircle size={12} aria-hidden="true" />
                  ) : (
                    <CheckCircle2 size={12} aria-hidden="true" />
                  )}
                  {!isFinished ? 'RUNNING' : isBlocked ? 'BLOCKED' : isFailed ? 'FAILED' : 'COMPLETED'}
                </span>
                {isFinished && (
                  <button
                    type="button"
                    onClick={onClose}
                    aria-label="Close terminal"
                    className="rounded-md p-1 text-slate-400 transition-colors hover:bg-slate-800 hover:text-white"
                  >
                    <X size={16} />
                  </button>
                )}
              </div>
            </div>

            {/* Progress Bar */}
            <div className="h-1 w-full bg-slate-900">
              <motion.div
                className={`h-full ${isFailed ? 'bg-rose-500' : isFinished ? 'bg-emerald-400' : 'bg-cyan-400'}`}
                initial={{ width: '0%' }}
                animate={{ width: `${progress}%` }}
                transition={{ duration: 0.3 }}
              />
            </div>

            {/* Terminal Output Body */}
            <div ref={scrollRef} className="h-72 overflow-y-auto bg-[#060a12] p-4 font-mono text-xs leading-relaxed sm:text-[13px]">
              <p className="mb-3 text-slate-500">
                # Scenario: <span className="text-slate-300">{session.title}</span> · Target: <span className="text-cyan-300">{session.targetIp || '192.0.2.20'}</span>
              </p>

              <div className="space-y-1.5">
                {lines.slice(0, visibleCount).map((line, index) => (
                  <motion.div
                    key={index}
                    initial={{ opacity: 0, x: -4 }}
                    animate={{ opacity: 1, x: 0 }}
                    transition={{ duration: 0.15 }}
                    className="break-words"
                  >
                    {line.kind === 'cmd' ? (
                      <div>
                        <span className="text-sky-400">┌──(</span>
                        <span className="font-bold text-rose-400">root㉿kali</span>
                        <span className="text-sky-400">)-[</span>
                        <span className="text-slate-200">~/exploits/{session.scenario}</span>
                        <span className="text-sky-400">]</span>
                        <div className="flex items-start gap-2">
                          <span className="text-sky-400">└─#</span>
                          <span className="text-cyan-200">{line.text}</span>
                        </div>
                      </div>
                    ) : line.kind === 'sys' ? (
                      <div className="text-amber-300/90">[SOC] {line.text}</div>
                    ) : (
                      <div className="pl-4 text-slate-300">{line.text}</div>
                    )}
                  </motion.div>
                ))}

                {!isFinished && (
                  <div className="flex items-center gap-2 pt-1 text-cyan-300">
                    <span className="inline-block h-3.5 w-2 animate-pulse bg-cyan-300" aria-hidden="true" />
                    <span className="text-slate-400">Executing commands and streaming telemetry…</span>
                  </div>
                )}

                {isFinished && (
                  <motion.div
                    initial={{ opacity: 0, y: 4 }}
                    animate={{ opacity: 1, y: 0 }}
                    className={`mt-3 rounded-lg border p-3 ${
                      isFailed
                        ? 'border-rose-500/30 bg-rose-500/10 text-rose-200'
                        : 'border-emerald-500/30 bg-emerald-500/10 text-emerald-200'
                    }`}
                  >
                    {isBlocked && (
                      <div className="mb-1.5 font-mono text-rose-300">
                        connect() to {session.targetIp || '192.0.2.20'}: Network is unreachable (packet dropped by SOC firewall)
                      </div>
                    )}
                    <div className="font-semibold">
                      {isBlocked
                        ? '[BLOCKED] Unable to reach target — IP blocked by SOC'
                        : isFailed
                        ? '[EXIT 1] Attack execution failed'
                        : '[EXIT 0] Attack completed & telemetry ingested'}
                    </div>
                    <div className="mt-1 text-slate-200">{apiResult?.text}</div>
                  </motion.div>
                )}
              </div>
            </div>

            {/* Footer */}
            <div className="flex items-center justify-between border-t border-slate-800 bg-[#0f1726] px-4 py-2.5 text-xs text-slate-400">
              <span>{isFinished ? 'Press Esc or click Close to return.' : 'Please wait for execution to complete…'}</span>
              <button
                type="button"
                disabled={!isFinished}
                onClick={onClose}
                className="rounded-md bg-cyan-300 px-3.5 py-1.5 font-sans text-xs font-semibold text-[#08202a] transition-colors hover:bg-cyan-200 disabled:cursor-not-allowed disabled:opacity-40"
              >
                {isFinished ? 'Close terminal' : 'Running…'}
              </button>
            </div>
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  )
}
