/** The types of the voice screen design's own `states.js` (unchanged, see SOURCE.txt). */
import type { PanelLine, PanelMoment, PanelWho } from '../../agent-panel/voice-screen/js/panel.js'

export interface VoiceState extends Omit<PanelMoment, 'says' | 'lines' | 'now' | 'press' | 'length'> {
  id: string
  group: string
  name: string
  for?: number
  say?: readonly [PanelWho, string, number, boolean?]
  loud?: number
  heard: number
  tap?: number
  since?: number
}
export const STATES: readonly VoiceState[]
export const LINES: readonly PanelLine[]
