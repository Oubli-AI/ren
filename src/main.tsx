import React from 'react'
import ReactDOM from 'react-dom/client'
// Oubli self-hosted editorial typography (DESIGN.md): Panchang, Clash Display, Switzer, Fragment Mono.
import './styles/fonts.css'
import { App } from './App'
import { QuickAgent, QUICK_AGENT_HASH } from './QuickAgent'
import { OpeningSequenceGate } from './components/brand/OpeningSequence'
import { FirstRunGate } from './components/first-run/FirstRunGate'
import { ScreenSharePicker } from './components/shared/ScreenSharePicker'
import './index.css'

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    {window.location.hash === QUICK_AGENT_HASH ? <QuickAgent /> : <>
      <App />
      <FirstRunGate />
      <OpeningSequenceGate />
      <ScreenSharePicker />
    </>}
  </React.StrictMode>,
)
