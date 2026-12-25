/**
 * The first run's preview route: `#first-run` plays the new opening over the app (Tim's brief, 2026-12-25). It is read
 * once, before the app renders, because a fresh install moves the hash on to `#signin` straight away.
 */
import { lazy, Suspense, useCallback, useState } from 'react'
import { createPortal } from 'react-dom'
import { useUserPreferencesStore } from '@/stores/userPreferencesStore'
import type { Finish } from './FirstRunOpening'

const FirstRunOpening = lazy(() => import('./FirstRunOpening').then((m) => ({ default: m.FirstRunOpening })))

export const FIRST_RUN_HASH = '#first-run'
export const FIRST_RUN_ASKED = typeof window !== 'undefined' && window.location.hash === FIRST_RUN_HASH

const THEME = { paper: 'light', obsidian: 'dark', glass: 'glass' } as const

export function FirstRunGate() {
  const [playing, setPlaying] = useState(FIRST_RUN_ASKED)
  const { theme, setTheme } = useUserPreferencesStore()
  const finish: Finish = theme === 'dark' ? 'obsidian' : theme === 'glass' ? 'glass' : 'paper'
  const done = useCallback(() => {
    if (window.location.hash === FIRST_RUN_HASH) window.history.replaceState(null, '', `${window.location.pathname}${window.location.search}`)
    setPlaying(false)
  }, [])
  return playing ? createPortal(<Suspense fallback={null}><FirstRunOpening finish={finish} onFinish={(f) => setTheme(THEME[f])} onDone={done} /></Suspense>, document.body) : null
}
