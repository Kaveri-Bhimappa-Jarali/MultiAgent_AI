import React, { useEffect, useState } from 'react'
import { Navigate, Outlet } from 'react-router-dom'
import { api } from '../../api/client'
import { Navbar } from './Navbar'
import { ApprovalNotificationPing } from './ApprovalNotificationPing'

export function DashboardLayout() {
  const [user, setUser] = useState(undefined)
  const [error, setError] = useState('')
  const [retry, setRetry] = useState(0)

  useEffect(() => {
    let mounted = true
    const expire = () => { if (mounted) setUser(null) }
    window.addEventListener('soc-session-expired', expire)
    if (!localStorage.getItem('soc_token')) expire()
    else api.getMe().then(profile => { if (mounted) setUser(profile) }).catch(err => {
      if (!mounted) return
      if (err.status === 401) expire()
      else setError(err.message)
    })
    return () => { mounted = false; window.removeEventListener('soc-session-expired', expire) }
  }, [retry])

  async function signOut() {
    try {
      await api.logout()
      localStorage.removeItem('soc_token')
      localStorage.removeItem('soc_user')
      setUser(null)
    } catch (err) {
      if (err.status !== 401) setError('Sign-out failed. Please retry when the SOC is available.')
    }
  }

  if (user === null) return <Navigate to="/login" replace />
  if (!user) return <main className="p-8 text-slate-200">
    {error ? <><p role="alert">{error}</p><button className="mt-3 underline" onClick={() => { setError(''); setRetry(n => n + 1) }}>Retry</button></> :
      <p role="status">Checking your SOC session…</p>}
  </main>

  return <div className="min-h-screen bg-[#0a111e] text-slate-100">
    <Navbar user={user} onSignOut={signOut} />
    <main className="mx-auto max-w-[1560px] pb-12">
      {error && <p role="alert" className="m-4 text-rose-300">{error}</p>}
      <Outlet context={{ user }} />
    </main>
    <ApprovalNotificationPing />
  </div>
}
