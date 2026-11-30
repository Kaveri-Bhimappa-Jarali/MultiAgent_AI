import React, { useState } from 'react'
import { api } from '../api/client'
import { Badge } from '../components/ui/Badge'
import { Button } from '../components/ui/Button'
import {
  FlaskConical,
  Play,
  RotateCcw,
  CheckCircle2,
  AlertTriangle,
  Zap,
  Flame,
  ShieldAlert,
  Server,
  Crosshair,
  Terminal,
  Network,
  Copy,
  Check
} from 'lucide-react'

export function DemoLab() {
  const [triggering, setTriggering] = useState(null)
  const [resetting, setResetting] = useState(false)
  const [result, setResult] = useState(null)
  const [copiedCmd, setCopiedCmd] = useState(null)

  const scenarios = [
    {
      num: 1,
      id: 'A',
      name: 'Scenario A: Network Reconnaissance & Port Sweep',
      mitre: 'T1046 (Network Service Discovery)',
      description: 'Injects a rapid TCP SYN port scan targeting 9 unique service ports (21, 22, 23, 80, 443, 445, 1433, 3389, 8080).',
      expected: 'Only Network Monitoring Agent activates -> Flags port sweep finding. Other 9 agents remain IDLE.',
      color: 'border-cyan-500/40 bg-cyan-950/20 text-cyan-300'
    },
    {
      num: 2,
      id: 'B',
      name: 'Scenario B: Authentication Brute Force Burst',
      mitre: 'T1110.001 (Password Guessing)',
      description: 'Simulates high-frequency failed authentication attempts (5 failures in narrow window) targeting user sarah.connor.',
      expected: 'Only Authentication Agent activates -> Flags credential brute force spray. Other agents remain IDLE.',
      color: 'border-amber-500/40 bg-amber-950/20 text-amber-300'
    },
    {
      num: 3,
      id: 'C',
      name: 'Scenario C: Suspicious Login Sequence (Account Takeover)',
      mitre: 'T1078.003 (Valid Accounts / Takeover)',
      description: 'Simulates 3 failed login attempts followed immediately by a successful authentication from malicious CTI indicator IP 185.220.101.45.',
      expected: 'Authentication Agent + Threat Intelligence Agent corroborate -> Flags Probable Account Takeover finding.',
      color: 'border-rose-500/40 bg-rose-950/20 text-rose-300'
    },
    {
      num: 4,
      id: 'D',
      name: 'Scenario D: Full Multi-Stage Attack Chain (Kill-Chain)',
      mitre: 'T1046 → T1110 → T1548.003 → T1059.004',
      description: 'Coordinated attack: Network port scan → SSH brute force → Sudo privilege escalation → Interactive reverse shell spawn.',
      expected: 'Network, Auth, Endpoint & Malicious Behaviour detect → Correlation Agent synthesizes ONE unified Incident → Downstream RCA & SOAR trigger.',
      color: 'border-[#6D5AE6]/40 bg-purple-950/20 text-purple-300'
    }
  ]

  const handleTrigger = async (num) => {
    try {
      setTriggering(num)
      setResult(null)
      const res = await api.triggerScenario(num)
      setResult({
        success: true,
        message: `Scenario ${num} injected! Generated ${res.events_injected || 12} events, evaluated strictly by domain agents.`
      })
    } catch (err) {
      setResult({
        success: false,
        message: `Failed to trigger scenario: ${err.message}`
      })
    } finally {
      setTriggering(null)
    }
  }

  const handleReset = async () => {
    if (!window.confirm('Reset all demo events, agent findings, and active incidents to a clean zero-state baseline?')) return
    try {
      setResetting(true)
      await api.resetDemoLab()
      setResult({
        success: true,
        message: 'Demo lab database reset to baseline clean state (0 events, 0 findings, 0 incidents).'
      })
    } catch (err) {
      setResult({
        success: false,
        message: `Reset failed: ${err.message}`
      })
    } finally {
      setResetting(false)
    }
  }

  const copyToClipboard = (text, id) => {
    navigator.clipboard.writeText(text)
    setCopiedCmd(id)
    setTimeout(() => setCopiedCmd(null), 2000)
  }

  return (
    <div className="p-4 lg:p-8 space-y-7">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-2">
        <div>
          <div className="flex items-center gap-2.5">
            <h1 className="text-2xl font-black tracking-tight text-white flex items-center gap-2">
              <FlaskConical className="w-6 h-6 text-[#6D5AE6]" />
              <span>Two-PC Real-Time Attack Simulation Lab</span>
            </h1>
            <span className="px-2.5 py-0.5 rounded-full bg-purple-950/60 border border-[#6D5AE6]/40 text-purple-300 font-mono text-xs font-bold">
              Controlled Security Testbed
            </span>
          </div>
          <p className="text-xs text-slate-400 mt-1 font-medium">
            Execute 4 safe, reproducible attack scenarios to test multi-agent detection, single-incident correlation, and SOAR containment
          </p>
        </div>

        <Button variant="danger" onClick={handleReset} disabled={resetting}>
          <RotateCcw className={`w-3.5 h-3.5 ${resetting ? 'animate-spin' : ''}`} />
          <span>{resetting ? 'Resetting...' : 'Reset Lab to Zero Baseline'}</span>
        </Button>
      </div>

      {result && (
        <div
          className={`p-4 rounded-xl border text-xs font-mono flex items-center gap-2 ${
            result.success
              ? 'bg-emerald-950/30 border-emerald-500/40 text-emerald-300'
              : 'bg-rose-950/30 border-rose-500/40 text-rose-300'
          }`}
        >
          {result.success ? <CheckCircle2 className="w-4 h-4 flex-shrink-0" /> : <AlertTriangle className="w-4 h-4 flex-shrink-0" />}
          <span>{result.message}</span>
        </div>
      )}

      {/* Two-PC Architecture & Setup Guide */}
      <div className="p-5 rounded-2xl bg-[#111A2E] border border-[#6D5AE6]/30 shadow-xl space-y-4">
        <div className="flex items-center justify-between border-b border-[#182130] pb-3">
          <div className="flex items-center gap-2">
            <Network className="w-4 h-4 text-[#D8B875]" />
            <h2 className="text-sm font-bold text-white uppercase tracking-wider">
              Two-PC Live Demonstration Instructions
            </h2>
          </div>
          <span className="text-[10px] font-mono text-emerald-400 font-bold">RFC1918 Lab Safe</span>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs font-mono">
          <div className="p-3.5 rounded-xl bg-[#0B1020] border border-[#1e2736] space-y-2">
            <div className="flex items-center justify-between text-purple-300 font-bold">
              <span className="flex items-center gap-1.5"><Server className="w-3.5 h-3.5 text-cyan-400" /> PC 1 (Victim System & SOC Host)</span>
              <span className="text-[10px] text-emerald-400">Listener Node</span>
            </div>
            <p className="text-slate-400 font-sans text-[11px]">
              Runs the FastAPI SOC backend, SQLite database, and Web Dashboard. Receives guest telemetry.
            </p>
            <div className="relative group">
              <pre className="p-2 rounded bg-black/50 text-[10px] text-slate-300 overflow-x-auto">
{`# Terminal 1: Backend
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000

# Terminal 2: Guest Collector (Victim Daemon)
python virtual-lab/guest-agent/vm_telemetry_collector.py --host http://127.0.0.1:8000`}
              </pre>
            </div>
          </div>

          <div className="p-3.5 rounded-xl bg-[#0B1020] border border-[#1e2736] space-y-2">
            <div className="flex items-center justify-between text-purple-300 font-bold">
              <span className="flex items-center gap-1.5"><Crosshair className="w-3.5 h-3.5 text-amber-400" /> PC 2 (Attacker System / VM)</span>
              <span className="text-[10px] text-amber-400">Adversary Node</span>
            </div>
            <p className="text-slate-400 font-sans text-[11px]">
              Executes controlled security probes against PC 1. (Replace 192.168.1.10 with PC 1's actual IP).
            </p>
            <div className="relative group">
              <pre className="p-2 rounded bg-black/50 text-[10px] text-slate-300 overflow-x-auto">
{`# Execute Scenario A (Recon):
python virtual-lab/attacker/attacker_toolkit.py --target 192.168.1.10 -s recon

# Execute Scenario D (Multi-Stage):
python virtual-lab/attacker/attacker_toolkit.py --target 192.168.1.10 -s multi_stage`}
              </pre>
            </div>
          </div>
        </div>
      </div>

      {/* 4 Interactive Scenarios Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
        {scenarios.map((scen) => {
          const isCurrent = triggering === scen.num

          return (
            <div
              key={scen.num}
              className="p-6 rounded-2xl bg-[#111A2E] border border-[#1e2736] hover:border-[#6D5AE6]/50 transition-all flex flex-col justify-between shadow-xl"
            >
              <div>
                <div className="flex items-center justify-between mb-3">
                  <span className={`px-2.5 py-0.5 rounded-lg border font-mono text-xs font-bold ${scen.color}`}>
                    {scen.mitre}
                  </span>
                  <span className="text-xs font-mono text-[#D8B875] font-bold">Scenario {scen.id}</span>
                </div>

                <h3 className="text-base font-bold text-white">{scen.name}</h3>
                <p className="text-xs text-slate-300 mt-2 leading-relaxed">{scen.description}</p>

                <div className="mt-4 p-3 rounded-xl bg-[#0B1020] border border-[#182130] text-[11px] font-mono text-slate-400">
                  <span className="text-purple-300 font-bold block mb-0.5">Expected Agent Behavior:</span>
                  <span>{scen.expected}</span>
                </div>
              </div>

              <div className="mt-5 pt-3 border-t border-[#182130] flex justify-end">
                <Button
                  variant="primary"
                  onClick={() => handleTrigger(scen.num)}
                  disabled={isCurrent || triggering !== null}
                >
                  <Play className={`w-3.5 h-3.5 ${isCurrent ? 'animate-spin' : ''}`} />
                  <span>{isCurrent ? 'Executing Attack Sequence...' : 'Launch Simulation'}</span>
                </Button>
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}
