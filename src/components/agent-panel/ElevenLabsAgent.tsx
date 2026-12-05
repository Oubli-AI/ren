import { useCallback, useEffect, useRef, useState, type ReactNode } from 'react'
import { useConversation, type ClientTools } from '@elevenlabs/react'
import { PhoneIcon, PhoneOffIcon } from 'lucide-react'
import { Matrix, chevronLeft, chevronRight, digits, loader, pulse, snake, wave, type Frame } from '@/elevenlabs/components/ui/matrix'
import { buildSearchRonUrl, looksLikeUrl } from '@/components/chrome/UrlBar'
import { toNavigableUrl } from '@/lib/navigable-url'
import { useSearchStore } from '@/stores/searchStore'
import type { PanelMessage } from '@/lib/panel-stream'
import {
  approvalResult, BROWSER_TOOLS, chosenMatrix, followVoice, frequencyLevels, MATRIX_BANDS, sessionVariables, TEXT_AGENT_ID, VOICE_AGENT_ID,
  type MatrixShow,
} from '@/lib/elevenlabs-agents'
import { cn } from '@/utils/cn'
import './elevenlabs-matrix.css'

/** How often the Matrix reads the agent's audio while it speaks, as ElevenLabs UI's `useMultibandVolume` does. */
const LEVELS_MS = 32

interface Approval { action: string; details: string }

function message(role: PanelMessage['role'], text: string): PanelMessage {
  return { id: `elevenlabs-${crypto.randomUUID()}`, role, parts: [{ kind: 'text', key: crypto.randomUUID(), path: [], text }] }
}

const words = (value: unknown) => typeof value === 'string' ? value : value === undefined ? '' : JSON.stringify(value)

/** The address a browser tool opens: a URL as the address bar takes it, anything else as a search at the user's level. */
function address(parameters: Record<string, unknown>): Record<string, unknown> {
  const url = typeof parameters['url'] === 'string' ? parameters['url'].trim() : ''
  if (!url) return parameters
  return { ...parameters, url: looksLikeUrl(url) ? toNavigableUrl(url) : buildSearchRonUrl(url, useSearchStore.getState().level) }
}

/**
 * The owner's ElevenLabs agents in the agent panel, through ElevenLabs' own SDK and nothing between: typing talks to
 * the text agent (a text-only session, opened by the first message), the voice view to the voice agent. The desktop
 * answers the client tools it can: the 12 `browser_*` tools on this window's tabs, `request_approval` as a card, and
 * `matrix_show` for the voice agent. The phone's tools stay unregistered, so the SDK tells the agent they aren't
 * defined here. Must be used inside a `ConversationProvider`.
 */
export function useElevenLabsAgents(userId: string) {
  const [messages, setMessages] = useState<PanelMessage[]>([])
  const [error, setError] = useState('')
  const [approval, setApproval] = useState<Approval | null>(null)
  const [tools, setTools] = useState<ReadonlySet<string>>(new Set())
  const [chosen, setChosen] = useState<MatrixShow | null>(null)
  const [levels, setLevels] = useState<number[]>(() => Array.from({ length: MATRIX_BANDS }, () => 0))
  const [voice, setVoice] = useState(false)
  const spoken = useRef(false)
  const queued = useRef<string[]>([])
  const answer = useRef<((approved: boolean) => void) | null>(null)
  const add = useCallback((role: PanelMessage['role'], text: string) => {
    if (text.trim()) setMessages((list) => [...list, message(role, text)])
  }, [])
  const decide = useCallback((approved: boolean) => {
    answer.current?.(approved)
    answer.current = null
    setApproval(null)
  }, [])
  const sendRef = useRef<(text: string) => void>(() => {})
  const conversation = useConversation({
    onConnect: () => { for (const text of queued.current.splice(0)) sendRef.current(text) },
    // A typed message shows when it is sent; a spoken one when the agent hears it.
    onMessage: ({ message: text, role }) => { if (role === 'agent') add('assistant', text); else if (spoken.current) add('user', text) },
    onAgentToolRequest: ({ tool_call_id }) => setTools((running) => new Set(running).add(tool_call_id)),
    onAgentToolResponse: ({ tool_call_id }) => setTools((running) => { const next = new Set(running); next.delete(tool_call_id); return next }),
    onError: (text) => setError(text),
    onDisconnect: (details) => {
      setTools(new Set())
      setChosen(null)
      decide(false)
      if (details.reason === 'error') setError(`ElevenLabs ended the conversation: ${details.message}`)
    },
  })
  sendRef.current = conversation.sendUserMessage
  const { status, isSpeaking, getOutputByteFrequencyData, startSession, endSession } = conversation

  const start = useCallback((isVoice: boolean) => {
    setError('')
    setVoice(isVoice)
    spoken.current = isVoice
    const run = (name: string) => (parameters: Record<string, unknown>) => {
      const browser = window.electron?.agentBrowser
      if (!browser) throw new Error("Ren's browser isn't available here.")
      return browser.run(name, address(parameters))
    }
    const clientTools: ClientTools = {
      ...Object.fromEntries(BROWSER_TOOLS.map((name) => [name, run(name)])),
      request_approval: (parameters) => new Promise<string>((resolve) => {
        answer.current?.(false)
        answer.current = (approved) => resolve(approvalResult(approved))
        setApproval({ action: words(parameters['action_type']), details: words(parameters['details']) })
      }),
      ...(isVoice ? {
        matrix_show: (parameters: Record<string, unknown>) => {
          const result = chosenMatrix(parameters)
          if ('error' in result) throw new Error(result.error)
          setChosen(result.show)
          return 'Shown.'
        },
      } : {}),
    }
    startSession({
      agentId: isVoice ? VOICE_AGENT_ID : TEXT_AGENT_ID, textOnly: !isVoice, userId, dynamicVariables: sessionVariables(userId),
      clientTools, stripAudioTags: true,
    })
  }, [startSession, userId])

  /** Sends a typed message to the text agent, opening its session first when none is open. */
  const send = useCallback((text: string) => {
    add('user', text)
    if (status === 'connected' && !voice) { sendRef.current(text); return }
    queued.current.push(text)
    if (status === 'connected' || status === 'connecting') {
      if (!voice) return
      endSession()
    }
    start(false)
  }, [add, status, voice, endSession, start])

  const end = useCallback(() => {
    queued.current = []
    endSession()
  }, [endSession])
  /** A new chat: the session ends and the conversation clears. */
  const reset = useCallback(() => {
    end()
    setMessages([])
    setError('')
  }, [end])
  useEffect(() => () => endSession(), [endSession])

  const speaking = voice && status === 'connected' && isSpeaking
  useEffect(() => {
    if (!speaking) return
    const timer = setInterval(() => setLevels(frequencyLevels(getOutputByteFrequencyData())), LEVELS_MS)
    return () => clearInterval(timer)
  }, [speaking, getOutputByteFrequencyData])
  const matrix = chosen ?? followVoice({ connecting: status === 'connecting', tools: tools.size, speaking, levels })

  return { messages, status, error, voice, approval, decide, send, start, end, reset, matrix }
}

export type ElevenLabsAgents = ReturnType<typeof useElevenLabsAgents>

const PRESETS: Record<Exclude<MatrixShow['preset'], 'vu' | 'digit' | 'pattern'>, Frame[]> = {
  loader, pulse, wave, snake, chevron_left: [chevronLeft], chevron_right: [chevronRight],
}

/** The voice agent as ElevenLabs UI's Matrix, driven only by the Matrix's own props, in volt, 7 by 7. */
export function AgentMatrix({ show }: { show: MatrixShow }) {
  const digit = show.preset === 'digit' ? digits[show.digit ?? 0] : undefined
  const frame = show.preset === 'pattern' ? show.pattern : digit
  const frames = show.preset === 'vu' || show.preset === 'digit' || show.preset === 'pattern' ? undefined : PRESETS[show.preset]
  return <div className="elevenlabs-matrix flex justify-center py-6 text-volt-600 dark:text-volt-400">
    <Matrix rows={7} cols={show.preset === 'digit' ? 5 : 7} size={16} gap={6} ariaLabel="Ren"
      mode={show.preset === 'vu' ? 'vu' : 'default'} {...(show.preset === 'vu' && show.levels ? { levels: show.levels } : {})}
      {...(frame ? { pattern: frame } : {})} {...(frames ? { frames } : {})}
      {...(show.brightness !== undefined ? { brightness: show.brightness } : {})}
      {...(show.fps !== undefined ? { fps: show.fps } : {})} {...(show.loop !== undefined ? { loop: show.loop } : {})} />
  </div>
}

/** `request_approval` as a card: what the agent wants to do, with Approve and Deny. */
export function ElevenLabsApproval({ agents }: { agents: ElevenLabsAgents }) {
  if (!agents.approval) return null
  return <div role="alertdialog" aria-label="Ren needs your OK" className="mx-4 mt-3 rounded-xl border border-surface-200 bg-surface-0 p-3 text-xs dark:border-surface-800 dark:bg-surface-900">
    <p className="font-semibold text-ink dark:text-ink-inverse">Ren needs your OK{agents.approval.action ? `: ${agents.approval.action.replaceAll('_', ' ')}` : ''}</p>
    {agents.approval.details && <p className="mt-1 whitespace-pre-wrap break-words text-ink-secondary dark:text-ink-inverse-secondary">{agents.approval.details}</p>}
    <div className="mt-2.5 flex justify-end gap-2">
      <button type="button" onClick={() => agents.decide(false)} className="rounded-lg border border-surface-200 px-3 py-1.5 font-medium hover:bg-surface-100 dark:border-surface-700 dark:hover:bg-surface-800">Deny</button>
      <button type="button" onClick={() => agents.decide(true)} className="rounded-lg bg-ink px-3 py-1.5 font-semibold text-white hover:opacity-90 dark:bg-ink-inverse dark:text-surface-900">Approve</button>
    </div>
  </div>
}

/** The voice view for the ElevenLabs voice agent: the Matrix, what was said, and Talk or End. */
export function ElevenLabsVoice({ agents, transcript }: { agents: ElevenLabsAgents; transcript: ReactNode }) {
  const live = agents.voice && (agents.status === 'connected' || agents.status === 'connecting')
  return <div className="flex min-h-0 w-full flex-1 flex-col gap-3 overflow-y-auto px-4 py-4 scrollbar-thin">
    {live && <AgentMatrix show={agents.matrix} />}
    <button type="button" onClick={() => live ? agents.end() : agents.start(true)} disabled={agents.status === 'connecting' && !live}
      className={cn('inline-flex h-10 w-full shrink-0 items-center justify-center gap-2 rounded-xl text-[13px] font-semibold transition-colors disabled:opacity-40',
        live ? 'bg-surface-100 text-ink hover:bg-surface-200 dark:bg-surface-800 dark:text-ink-inverse' : 'bg-blurple-600 text-white hover:bg-blurple-700 dark:bg-blurple-400 dark:text-ink')}>
      {live ? <PhoneOffIcon className="h-4 w-4" /> : <PhoneIcon className="h-4 w-4" />}
      {agents.status === 'connecting' && agents.voice ? 'Connecting…' : live ? 'End' : 'Talk to Ren'}
    </button>
    {agents.error && <p role="alert" className="text-xs text-amber-700 dark:text-amber-300">{agents.error}</p>}
    {transcript}
  </div>
}
