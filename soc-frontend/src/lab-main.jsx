import React from 'react'
import { createRoot } from 'react-dom/client'
import { DockerLab } from './pages/DockerLab'
import './index.css'

const role = window.location.pathname.endsWith('/victim') ? 'victim' : 'attacker'
createRoot(document.getElementById('root')).render(<DockerLab role={role} />)
