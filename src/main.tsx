import React from 'react'
import ReactDOM from 'react-dom/client'
// Oubli self-hosted editorial typography (DESIGN.md): Panchang, Clash Display, Switzer, Fragment Mono.
import './styles/fonts.css'
import { App } from './App'
import { OpeningSequenceGate } from './components/brand/OpeningSequence'
import { ScreenSharePicker } from './components/shared/ScreenSharePicker'
import './index.css'

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <App />
    <OpeningSequenceGate />
    <ScreenSharePicker />
  </React.StrictMode>,
)
