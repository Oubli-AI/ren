/**
 * The prompt window Control+Shift+Space opens over any app (`electron/main.ts` `toggleQuickAgent`, loaded at `#quick`):
 * the browser's prompt bar, with the composer's own context picker and attachment cards (`useComposerAttachments`,
 * `ContextPicker`, `ComposerAttachmentTray`), an agent picker (Oubli, the user's specialists, each project's agent) and
 * the panel's model picker, on the ElevenLabs agents by default. Sending hands the prompt to the main window's Agent
 * Panel (`window.electron.quickAgent.send`, `QuickAgentRequest`), which starts a new chat with that agent on that model
 * and answers there. Enter sends, Shift+Enter is a new line, Escape hides the window.
 */
import { useCallback, useEffect, useMemo, useRef, useState, type SubmitEvent, type KeyboardEvent } from 'react'
import { motion, useReducedMotion } from 'framer-motion'
import { ArrowUp, Check, ChevronDown, Loader2 } from 'lucide-react'
import { useTheme } from '@/hooks/useTheme'
import { useAuthStore } from '@/stores/authStore'
import { useElevenLabsStore } from '@/stores/elevenLabsStore'
import { useProjectsStore } from '@/stores/projectsStore'
import { articleDraftKey } from '@/stores/articleDraftStore'
import { OubliMark } from '@/components/brand'
import { ContextPicker } from '@/components/agent-panel/ContextPicker'
import { ComposerAttachmentTray } from '@/components/agent-panel/PromptAttachments'
import { useComposerAttachments } from '@/components/agent-panel/useComposerAttachments'
import { MODEL_SELECTOR_CLASS } from '@/components/agent-panel/AgentPanel'
import { DEFAULT_SELECTION, ModelSelector, useAgentModels, withElevenLabs, type AgentModelSelection } from '@/components/agent-panel/ModelSelector'
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover'
import { Command, CommandEmpty, CommandInput, CommandItem, CommandList } from '@/components/ui/command'
import { PROPERTY_ITEM, PROPERTY_POPOVER, PROPERTY_SEARCH } from '@/components/projects/IssueProperties'
import { projectChoices, RON_AGENT, sameAgent, specialistChoices, type AgentChoice } from '@/lib/panel-agents'
import { createContextClient } from '@/lib/context-api'
import { ELEVENLABS_PROVIDER } from '@/lib/elevenlabs-agents'
import { API_BASE_URL } from '@/lib/api-base'
import { cn } from '@/utils/cn'

export const QUICK_AGENT_HASH = '#quick'

const EASE = [0.16, 1, 0.3, 1] as const
const agentKey = (agent: AgentChoice) => `${agent.kind}:${agent.id}`
const AGENT_GROUP: Record<AgentChoice['kind'], string> = { ron: 'Oubli', specialist: 'Specialist', project: 'Project agent' }
const hide = () => window.electron?.quickAgent?.hide()

/** The agent's mark: Oubli's tile, or the agent's initial on an ink square (as the panel's header draws it). */
function AgentMark({ agent, className }: { agent: AgentChoice; className?: string }) {
  if (agent.kind === 'ron') return <OubliMark className={cn('h-[18px] w-[18px] rounded-[5px]', className)} />
  return <span aria-hidden className={cn('flex h-[18px] w-[18px] shrink-0 items-center justify-center rounded-[5px] bg-ink font-display text-[10.5px] font-medium text-surface-0 dark:bg-ink-inverse dark:text-ink', className)}>
    {agent.name.charAt(0).toUpperCase()}
  </span>
}

/** Who the prompt is for: Oubli, one of the user's specialists, or a project's agent. */
function AgentPicker({ value, agents, onChange }: { value: AgentChoice; agents: AgentChoice[]; onChange: (agent: AgentChoice) => void }) {
  const [open, setOpen] = useState(false)
  return <Popover open={open} onOpenChange={setOpen}>
    <PopoverTrigger asChild>
      <button type="button" aria-label={`Agent: ${value.name}`} title={value.description}
        className="group inline-flex h-8 min-w-0 max-w-[200px] items-center gap-2 rounded-full border border-surface-200 bg-surface-50 pl-1.5 pr-2.5 text-[12px] font-medium text-ink transition-colors duration-150 ease-out hover:border-surface-300 hover:bg-surface-100 dark:border-surface-700 dark:bg-surface-800/70 dark:text-ink-inverse dark:hover:border-surface-600 dark:hover:bg-surface-800">
        <AgentMark agent={value} />
        <span className="min-w-0 truncate">{value.name}</span>
        <ChevronDown className="h-3.5 w-3.5 shrink-0 text-ink-muted transition-transform duration-150 group-data-[state=open]:rotate-180 dark:text-ink-inverse-muted" aria-hidden />
      </button>
    </PopoverTrigger>
    <PopoverContent align="start" sideOffset={8} collisionPadding={12} className={cn(PROPERTY_POPOVER, 'w-72')}>
      <Command loop className="bg-transparent text-inherit [&_[cmdk-input-wrapper]]:border-border">
        {agents.length > 6 && <CommandInput placeholder="Search agents…" className={PROPERTY_SEARCH} />}
        <CommandList className="max-h-72 p-0.5">
          <CommandEmpty className="py-5 text-center text-[13px] text-ink-muted dark:text-ink-inverse-muted">No agents match</CommandEmpty>
          {agents.map((agent) => (
            <CommandItem key={agentKey(agent)} value={`${agent.name} ${AGENT_GROUP[agent.kind]} ${agentKey(agent)}`}
              className={cn(PROPERTY_ITEM, 'h-auto py-2')} onSelect={() => { onChange(agent); setOpen(false) }}>
              <AgentMark agent={agent} className="h-6 w-6 rounded-[7px] text-[12px]" />
              <span className="min-w-0 flex-1">
                <span className="block truncate font-medium">{agent.name}</span>
                <span className="block truncate text-[11.5px] text-ink-muted dark:text-ink-inverse-muted">{AGENT_GROUP[agent.kind]}{agent.description ? ` · ${agent.description}` : ''}</span>
              </span>
              <Check className={cn('size-3.5 shrink-0 text-blurple-600 dark:text-blurple-400', sameAgent(agent, value) ? 'opacity-100' : 'opacity-0')} aria-hidden />
            </CommandItem>
          ))}
        </CommandList>
      </Command>
    </PopoverContent>
  </Popover>
}

function QuickPrompt() {
  const reduced = useReducedMotion()
  const user = useAuthStore((state) => state.user?.id || 'default')
  const attachments = useComposerAttachments(articleDraftKey(user, 'panel', 'quick'), user)
  const { refresh: refreshModels, ...modelCatalogue } = useAgentModels()
  // Opens on the backend's default model (Mistral 5 Flash); the owner's ElevenLabs agents stay a choice.
  const [selection, setSelection] = useState<AgentModelSelection>(DEFAULT_SELECTION)
  const [agent, setAgent] = useState<AgentChoice>(RON_AGENT)
  const [specialists, setSpecialists] = useState<AgentChoice[]>([])
  const projects = useProjectsStore().projects
  const agents = useMemo(() => [RON_AGENT, ...specialists, ...projectChoices(projects.filter((project) => project.lifecycle !== 'archived'))], [specialists, projects])
  const [input, setInput] = useState('')
  const [sending, setSending] = useState(false)
  const [error, setError] = useState('')
  const [focused, setFocused] = useState(true)
  const inputRef = useRef<HTMLTextAreaElement>(null)
  const cardRef = useRef<HTMLDivElement>(null)
  const [cardRight, setCardRight] = useState<number>()

  const focusInput = useCallback(() => requestAnimationFrame(() => inputRef.current?.focus()), [])
  useEffect(() => { focusInput() }, [focusInput])
  useEffect(() => window.electron?.quickAgent?.onShown(focusInput), [focusInput])
  useEffect(() => {
    void createContextClient(API_BASE_URL, user).agents()
      .then((result) => setSpecialists(specialistChoices(result.agents)))
      .catch(() => setSpecialists([]))
  }, [user])
  // The field grows with what is typed, up to the card's own limit, then scrolls.
  useEffect(() => {
    const element = inputRef.current
    if (!element) return
    element.style.height = 'auto'
    element.style.height = `${element.scrollHeight}px`
  }, [input])

  const message = attachments.messageFor(input).trim()
  const canSend = Boolean(message || attachments.count) && !sending

  const send = async () => {
    if (!canSend) return
    setSending(true)
    setError('')
    try {
      const picked = await attachments.forSend()
      // The main window opens the chat on the model picked here.
      if (selection.provider === ELEVENLABS_PROVIDER) await useElevenLabsStore.getState().saved('text')
      await window.electron?.quickAgent?.send({ text: message, attachments: picked, agent, selection })
      for (const pasted of attachments.pasted) attachments.removePasted(pasted.id)
      attachments.clearContexts()
      setInput('')
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : String(cause))
    } finally {
      setSending(false)
    }
  }

  const onSubmit = (event: SubmitEvent) => { event.preventDefault(); void send() }
  const onKeyDown = (event: KeyboardEvent<HTMLTextAreaElement>) => {
    if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) { event.preventDefault(); void send() }
  }
  // Escape hides the window unless a picker is open (it closes the picker first).
  useEffect(() => {
    const onEscape = (event: globalThis.KeyboardEvent) => {
      if (event.key === 'Escape' && !event.defaultPrevented && !document.querySelector('[data-radix-popper-content-wrapper]')) hide()
    }
    window.addEventListener('keydown', onEscape)
    return () => window.removeEventListener('keydown', onEscape)
  }, [])

  return (
    <div className="flex h-screen w-screen items-start justify-center bg-transparent p-4">
      <motion.form
        role="search"
        onSubmit={onSubmit}
        initial={reduced ? false : { opacity: 0, y: -8, scale: 0.985 }}
        animate={{ opacity: 1, y: 0, scale: 1 }}
        transition={{ duration: 0.22, ease: EASE }}
        className="relative w-full"
      >
        <div ref={cardRef} className={cn(
          'ron-field relative overflow-hidden rounded-[22px] border shadow-float transition-[border-color,box-shadow] duration-150 ease-out',
          'bg-surface-0 dark:bg-surface-900',
          focused
            ? 'border-blurple-500/60 ring-blurple-500/10 dark:border-blurple-400/60 dark:ring-blurple-400/15'
            : 'border-surface-200 dark:border-surface-800',
        )}>
          <ComposerAttachmentTray attachments={attachments} className="px-5 pt-4" />
          <label className="flex items-start gap-3.5 px-5 pb-3 pt-[18px]">
            <OubliMark className="mt-[3px] h-7 w-7 rounded-[8px]" />
            <span className="sr-only">Ask {agent.name}</span>
            <textarea
              ref={inputRef}
              rows={1}
              value={input}
              onChange={(event) => setInput(event.target.value)}
              onPaste={attachments.onPaste}
              onKeyDown={onKeyDown}
              onFocus={() => setFocused(true)}
              onBlur={() => setFocused(false)}
              placeholder={agent.kind === 'ron' ? 'Ask Oubli anything…' : `Ask ${agent.name}…`}
              spellCheck={false}
              className="max-h-[168px] min-h-[34px] min-w-0 flex-1 resize-none overflow-y-auto bg-transparent py-[3px] font-display text-[21px] font-medium leading-[28px] tracking-[-0.015em] text-ink outline-none placeholder:font-medium placeholder:text-ink-muted focus-visible:ring-0 focus-visible:ring-offset-0 dark:text-ink-inverse dark:placeholder:text-ink-inverse-muted"
            />
          </label>
          <div className="flex items-center gap-1.5 border-t border-surface-200/70 px-3 py-2.5 dark:border-surface-800/80">
            {/* The composer's context button: tabs, past conversations, issues, projects, dates, interests, pages and files. */}
            <span onPointerDownCapture={() => setCardRight(cardRef.current?.getBoundingClientRect().right)} onKeyDownCapture={() => setCardRight(cardRef.current?.getBoundingClientRect().right)}>
              <ContextPicker selectedContexts={attachments.contexts} onContextsChange={attachments.setContexts} anchor="bottom" width={320} maxListHeight={240} boundsRight={cardRight} />
            </span>
            <AgentPicker value={agent} agents={agents} onChange={(next) => { setAgent(next); focusInput() }} />
            <ModelSelector value={selection.model} provider={selection.provider} effort={selection.effort} {...withElevenLabs(modelCatalogue)}
              onChange={(model, provider, effort) => { setSelection({ model, provider, effort }); focusInput() }}
              onOpen={refreshModels} className={MODEL_SELECTOR_CLASS} />
            <div className="flex-1" />
            <span aria-hidden className="hidden items-center gap-1 pr-1 font-mono text-[10.5px] uppercase tracking-[0.08em] text-ink-muted sm:flex dark:text-ink-inverse-muted">
              <kbd className="rounded border border-surface-200 px-1 py-px dark:border-surface-700">esc</kbd>
            </span>
            <button
              type="submit"
              disabled={!canSend}
              aria-label={`Send to ${agent.name}`}
              title={`Send to ${agent.name}`}
              className={cn(
                'flex h-9 w-9 shrink-0 items-center justify-center rounded-full transition-colors duration-150 ease-out',
                canSend
                  ? 'bg-blurple-600 text-white hover:bg-blurple-700 active:bg-blurple-800 dark:bg-blurple-400 dark:text-ink dark:hover:bg-blurple-300'
                  : 'bg-surface-100 text-ink-muted dark:bg-surface-800 dark:text-ink-inverse-muted',
              )}
            >
              {sending ? <Loader2 className="h-[18px] w-[18px] animate-spin" aria-hidden /> : <ArrowUp className="h-[18px] w-[18px]" strokeWidth={2.25} />}
            </button>
          </div>
        </div>
        {error && <p role="alert" className="mt-3 px-2 text-center text-[12.5px] text-red-600 dark:text-red-400">{error}</p>}
      </motion.form>
    </div>
  )
}

export function QuickAgent() {
  useTheme()
  const { isInitialized, initialize } = useAuthStore()
  const [hydrated, setHydrated] = useState(() => useAuthStore.persist.hasHydrated())
  useEffect(() => {
    void initialize()
    return useAuthStore.persist.onFinishHydration(() => setHydrated(true))
  }, [initialize])
  // The window is transparent: only the card is drawn.
  useEffect(() => {
    document.documentElement.style.background = 'transparent'
    document.body.style.background = 'transparent'
  }, [])
  if (!hydrated || !isInitialized) return <div role="status" aria-label="Loading Oubli" />
  return <QuickPrompt />
}
