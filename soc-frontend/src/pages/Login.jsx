import React, { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Shield } from 'lucide-react'
import { api } from '../api/client'

export function Login() {
  const navigate = useNavigate()
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function signIn(event) {
    event.preventDefault()
    setError('')
    setBusy(true)
    try {
      const session = await api.login({ username: username.trim(), password })
      localStorage.setItem('soc_token', session.access_token)
      navigate('/', { replace: true })
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  return <main className="grid min-h-screen place-items-center bg-[#0a111e] p-5">
    <section className="w-full max-w-md rounded-2xl border border-slate-700 bg-[#121d2e] p-7 sm:p-9">
      <Shield className="mb-5 text-cyan-300" size={28} aria-hidden="true" />
      <h1 className="text-2xl font-semibold text-white">Sign in to the SOC</h1>
      <form onSubmit={signIn} className="mt-6 space-y-4">
        <label className="block text-sm text-slate-200">Username
          <input name="username" autoComplete="username" required value={username} onChange={e => setUsername(e.target.value)}
            className="mt-1 block w-full rounded-lg border border-slate-600 bg-slate-950 p-3 text-white" />
        </label>
        <label className="block text-sm text-slate-200">Password
          <input name="password" type="password" autoComplete="current-password" required value={password} onChange={e => setPassword(e.target.value)}
            className="mt-1 block w-full rounded-lg border border-slate-600 bg-slate-950 p-3 text-white" />
        </label>
        {error && <p role="alert" className="text-sm text-rose-300">{error}</p>}
        <button disabled={busy} className="w-full rounded-lg bg-cyan-300 p-3 text-sm font-semibold text-slate-950 disabled:opacity-50">
          {busy ? 'Signing in…' : 'Sign in'}
        </button>
      </form>
    </section>
  </main>
}
