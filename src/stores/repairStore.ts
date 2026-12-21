import { create } from 'zustand'
import { createJSONStorage, persist } from 'zustand/middleware'
import type { RepairInvestigation } from '../lib/panel-stream.ts'

/**
 * Mirror of the Agent Panel's current tool-repair investigation for surfaces that do not own
 * the panel's SSE stream: the native repair surface bridge (`RepairBridge`) and anything that
 * needs to know a repair is waiting while the panel is closed. `usePanelChat` publishes here and
 * registers the decision performer; the bridge only reads and calls it.
 */
export type RepairDecisionKind = 'approve' | 'decline' | 'cancel' | 'rollback' | 'dismiss'

interface RepairStore {
  /** The investigation the owning panel chat currently tracks, keyed by session so stale sessions do not linger. */
  repair?: RepairInvestigation | undefined
  sessionId?: string | undefined
  /** Performs a decision against the API (bound by the panel chat that owns the session). */
  decide?: ((kind: RepairDecisionKind, repair: RepairInvestigation) => Promise<boolean>) | undefined
  /** Fixer notices the user closed (`rev:state`), kept across restarts so a closed notice stays closed. */
  closed: string[]
  publish: (sessionId: string, repair: RepairInvestigation | undefined, decide: RepairStore['decide']) => void
  clear: (sessionId: string) => void
  close: (repair: RepairInvestigation) => void
}

export const closedKey = (repair: RepairInvestigation): string => `${repair.rev}:${repair.state}`

export const useRepairStore = create<RepairStore>()(persist((set, get) => ({
  closed: [],
  publish: (sessionId, repair, decide) => set({ sessionId, repair, decide }),
  clear: (sessionId) => { if (get().sessionId === sessionId) set({ sessionId: undefined, repair: undefined, decide: undefined }) },
  close: (repair) => set({ closed: [...get().closed.filter((key) => key !== closedKey(repair)), closedKey(repair)] }),
}), { name: 'ron-closed-fixer-notices-v1', storage: createJSONStorage(() => localStorage), partialize: (store) => ({ closed: store.closed }) }))
