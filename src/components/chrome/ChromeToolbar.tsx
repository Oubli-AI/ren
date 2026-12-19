import { ArrowLeft, ArrowRight, Home, RotateCcw, PanelLeft, Plus } from 'lucide-react'
import { UrlBar } from './UrlBar'
import { UserMenu } from './UserMenu'
import { ThemeToggle } from './ThemeToggle'
import { useAgentUi } from '@/context/AgentUiContext'
import { openNewHomeTab } from './TabBar'
import { useNavigationStore } from '@/stores/navigationStore'
import { useSearchStore } from '@/stores/searchStore'
import { cn } from '@/utils/cn'
import { useState, useEffect, type ReactNode } from 'react'
import { TeachSkill } from '@/components/agent-panel/TeachSkill'
import { useAuthStore } from '@/stores/authStore'
import { MOD_KEY } from '@/lib/shortcuts'

// Quiet 32px icon button used across the chrome. Hover is a translucent ink wash, so it reads on
// the paper chrome, the ink chrome and the Glass shell alike.
export function ChromeIconButton({
  onClick,
  label,
  children,
  disabled = false,
  pressed,
  title,
  className,
}: {
  onClick: () => void
  label: string
  children: ReactNode
  disabled?: boolean
  pressed?: boolean
  title?: string
  className?: string
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      disabled={disabled}
      aria-label={label}
      aria-pressed={pressed}
      title={title ?? label}
      className={cn(
        'flex h-8 w-8 flex-shrink-0 items-center justify-center rounded-lg transition-all duration-150 ease-smooth',
        'text-ink-secondary hover:bg-ink/[0.06] hover:text-ink active:scale-[0.95]',
        'dark:text-ink-inverse-secondary dark:hover:bg-white/[0.07] dark:hover:text-ink-inverse dark:active:bg-white/[0.11]',
        'disabled:pointer-events-none disabled:opacity-35',
        pressed && 'bg-ink/[0.08] text-ember-600 dark:bg-white/[0.09] dark:text-ember-400',
        className,
      )}
    >
      {children}
    </button>
  )
}

const ICON = 'h-4 w-4'
const STROKE = 1.75

export function ChromeToolbar() {
  const { togglePanel, isPanelOpen } = useAgentUi()
  const user = useAuthStore((state) => state.user?.id || 'default')
  const isSidebarOpen = useNavigationStore((state) => state.isSidebarOpen)
  const toggleSidebar = useNavigationStore((state) => state.toggleSidebar)
  const [canGoBack, setCanGoBack] = useState(false)
  const [canGoForward, setCanGoForward] = useState(false)

  // Listen for navigation state changes
  useEffect(() => {
    if (typeof window !== 'undefined' && window.electron?.browser) {
      // Get initial state
      const initializeNavigationState = async () => {
        try {
          const [back, forward] = await Promise.all([
            window.electron.browser.canGoBack(),
            window.electron.browser.canGoForward(),
          ])
          setCanGoBack(back)
          setCanGoForward(forward)
        } catch (error) {
          console.error('Failed to get navigation state:', error)
        }
      }

      initializeNavigationState()

      // Listen for URL changes
      const unsubscribe = window.electron.browser.onUrlChanged(() => {
        // Update navigation button states
        window.electron.browser.canGoBack().then(setCanGoBack).catch(console.error)
        window.electron.browser.canGoForward().then(setCanGoForward).catch(console.error)
      })

      return unsubscribe
    }
    return undefined
  }, [])

  const handleHome = async () => {
    useSearchStore.getState().clearSearch()
    useNavigationStore.getState().setActiveTab('home')
    if (typeof window !== 'undefined' && window.electron?.browser) {
      await window.electron.browser.navigate('ron://home')
    }
  }

  const handleBack = async () => {
    if (typeof window !== 'undefined' && window.electron?.browser) {
      await window.electron.browser.goBack()
    }
  }

  const handleForward = async () => {
    if (typeof window !== 'undefined' && window.electron?.browser) {
      await window.electron.browser.goForward()
    }
  }

  const handleReload = async () => {
    if (typeof window !== 'undefined' && window.electron?.browser) {
      await window.electron.browser.reload()
    }
  }

  const handleNewTab = async () => {
    await openNewHomeTab()
  }

  return (
    <div className="flex h-11 items-center gap-1 pl-3 pr-2.5 drag-region">
      {/* Traffic lights space (macOS) — they live in the sidebar's top row while it is open */}
      {!isSidebarOpen && <div className="w-[68px] flex-shrink-0" />}

      <div className="flex items-center gap-0.5 no-drag">
        <ChromeIconButton
          onClick={toggleSidebar}
          label={isSidebarOpen ? 'Hide sidebar' : 'Show sidebar'}
          title={`${isSidebarOpen ? 'Hide' : 'Show'} sidebar  ${MOD_KEY}\\`}
          pressed={isSidebarOpen}
        >
          <PanelLeft className={ICON} strokeWidth={STROKE} />
        </ChromeIconButton>
        <div className="mx-1.5 h-4 w-px bg-surface-300 dark:bg-surface-700" aria-hidden />
        <ChromeIconButton onClick={handleBack} label="Go back" disabled={!canGoBack}>
          <ArrowLeft className={ICON} strokeWidth={STROKE} />
        </ChromeIconButton>
        <ChromeIconButton onClick={handleForward} label="Go forward" disabled={!canGoForward}>
          <ArrowRight className={ICON} strokeWidth={STROKE} />
        </ChromeIconButton>
        <ChromeIconButton onClick={handleReload} label="Reload page">
          <RotateCcw className="h-[15px] w-[15px]" strokeWidth={STROKE} />
        </ChromeIconButton>
        <ChromeIconButton onClick={handleHome} label="Home">
          <Home className={ICON} strokeWidth={STROKE} />
        </ChromeIconButton>
      </div>

      {/* URL Bar — centred, comfortable measure */}
      <div className="mx-3 flex min-w-0 flex-1 justify-center no-drag">
        <div className="w-full max-w-[720px]">
          <UrlBar />
        </div>
      </div>

      {/* Right side actions */}
      <div className="flex items-center gap-1 no-drag">
        <ChromeIconButton onClick={handleNewTab} label="New tab">
          <Plus className={ICON} strokeWidth={STROKE} />
        </ChromeIconButton>
        <ThemeToggle />
        <TeachSkill key={user} userId={user} agentId="panel" chrome />

        {/* Agent Panel trigger — smoked glass capsule at rest, incandescent electric orange when active. */}
        <button
          type="button"
          onClick={togglePanel}
          aria-label="Open Agent Panel"
          aria-pressed={isPanelOpen}
          title={`ask oubli  ${MOD_KEY}J`}
          className={cn(
            'ml-1 flex h-8 items-center gap-2 rounded-full pl-3 pr-1.5 font-display text-[13px] font-semibold tracking-[-0.015em] transition-all duration-200 ease-smooth',
            isPanelOpen
              ? 'oubli-cta text-[#101115]'
              : 'border border-surface-200 bg-surface-0/90 text-ink hover:border-ember-500/50 hover:bg-surface-0 dark:border-white/[0.1] dark:bg-surface-850/80 dark:text-ink-inverse dark:shadow-[inset_0_1px_0_rgba(255,255,255,0.08)] dark:backdrop-blur-md dark:hover:border-ember-400/50 dark:hover:bg-surface-800/90',
          )}
        >
          <span className="flex items-center gap-1.5">
            <span
              aria-hidden
              className={cn(
                'h-1.5 w-1.5 rounded-full transition-shadow duration-200',
                isPanelOpen
                  ? 'bg-[#101115]'
                  : 'bg-ember-500 shadow-[0_0_8px_rgba(255,107,26,0.9)]',
              )}
            />
            <span>ask oubli</span>
          </span>
          <kbd className={cn(
            'ml-0.5 rounded-full px-1.5 font-mono text-[10px] font-normal leading-4 tracking-normal',
            isPanelOpen
              ? 'bg-[#101115]/15 text-[#101115]'
              : 'bg-ink/[0.06] text-ink-muted dark:bg-white/[0.08] dark:text-ink-inverse-muted',
          )}>
            {MOD_KEY}J
          </kbd>
        </button>

        <div className="ml-1">
          <UserMenu />
        </div>
      </div>
    </div>
  )
}
