/**
 * Oubli's first run: the show plays once on a fresh install, before the sign-in page, and again on demand with `#intro`
 * (Tim, 2026-12-26: "you should be programming that directly into the app's UI now so that it happens upon the first time
 * the user leverages this"). `#first-run` still plays it too. Finishing or skipping it marks it seen.
 */
import { lazy, Suspense, useCallback, useEffect, useState } from 'react'
import { createPortal } from 'react-dom'
import { INTRO_HASH, markIntroSeen, shouldPlayIntro } from '@/lib/intro'
import { useUserPreferencesStore } from '@/stores/userPreferencesStore'
import type { Finish } from './FirstRunOpening'

const FirstRunOpening = lazy(() => import('./FirstRunOpening').then((m) => ({ default: m.FirstRunOpening })))

const FIRST_RUN_HASH = '#first-run'
/** Read once, before the app renders, because a fresh install moves the hash on to `#signin` straight away. */
const ASKED = typeof window !== 'undefined' && (window.location.hash === FIRST_RUN_HASH || window.location.hash === INTRO_HASH)

const THEME = { paper: 'light', obsidian: 'dark', glass: 'glass' } as const

export function FirstRunGate() {
  const [playing, setPlaying] = useState(() => {
    try {
      return ASKED || shouldPlayIntro()
    } catch {
      return ASKED
    }
  })
  const { theme, setTheme } = useUserPreferencesStore()
  const finish: Finish = theme === 'dark' ? 'obsidian' : theme === 'glass' ? 'glass' : 'paper'
  useEffect(() => {
    const onHash = () => { if (window.location.hash === INTRO_HASH || window.location.hash === FIRST_RUN_HASH) setPlaying(true) }
    window.addEventListener('hashchange', onHash)
    return () => window.removeEventListener('hashchange', onHash)
  }, [])
  const done = useCallback(() => {
    try {
      markIntroSeen()
    } catch {
      /* storage unavailable: it simply plays again next time */
    }
    if (window.location.hash === FIRST_RUN_HASH || window.location.hash === INTRO_HASH) window.history.replaceState(null, '', `${window.location.pathname}${window.location.search}`)
    setPlaying(false)
  }, [])
  return playing ? createPortal(<Suspense fallback={null}><FirstRunOpening finish={finish} onFinish={(f) => setTheme(THEME[f])} onDone={done} /></Suspense>, document.body) : null
}
