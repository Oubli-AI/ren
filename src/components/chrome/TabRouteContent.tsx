import { navigateTabByIdOrActive, useTabPane } from '@/context/TabPaneContext'
import {
  getSearchContextFromRonUrl,
  getSearchLevelFromRonUrl,
  getSearchQueryFromRonUrl,
} from '@/components/chrome/UrlBar'
import { BuildWorkbenchPage } from '@/components/build'
import { SearchHome } from '@/components/home/SearchHome'
import { SearchChat } from '@/components/search-results'
import { SuperAgentInterface } from '@/components/superagent/SuperAgentInterface'
import { ErrorBoundary } from '@/components/ui/ErrorBoundary'
import { parseResearchUrl } from '@/lib/deep-research-api'
import { parseDocumentsLibraryUrl } from '@/lib/project-documents'
import { DEFAULT_SEARCH_LEVEL, type SearchLevel } from '@/lib/search-api'
import { ArticleReaderPage } from '@/pages/ArticleReaderPage'
import { CalendarPage } from '@/pages/CalendarPage'
import { DeepResearchPage } from '@/pages/DeepResearchPage'
import { DocumentsPage } from '@/pages/DocumentsPage'
import { ExecutePage } from '@/pages/ExecutePage'
import { DiscoverPage } from '@/pages/HomePage'
import { LibraryPage } from '@/pages/LibraryPage'
import { ProjectHomePage } from '@/pages/ProjectHomePage'
import { ProjectsIndexPage } from '@/pages/ProjectsIndexPage'
import { SearchResultsPage } from '@/pages/SearchResultsPage'
import { useAuthStore } from '@/stores/authStore'
import { selectShowChat, selectShowFullResults, useSearchStore } from '@/stores/searchStore'

export interface TabRouteContentProps {
  tabId: string | null
  url: string | undefined
  /** Optional dev/hash overrides active only for single-pane top-level view. */
  singleSearchOverride?: {
    forceResults?: boolean
    query?: string | null
    level?: SearchLevel | null
    contextId?: string | null
  }
}

export function TabRouteContent({ tabId, url, singleSearchOverride }: TabRouteContentProps) {
  const { isSplitPane } = useTabPane()
  const userId = useAuthStore((state) => state.user?.id)
  const searchStore = useSearchStore()
  const preferredSearchLevel = searchStore.level

  const isHomeUrl = !url || url === 'ron://home' || url === 'ron://home/'
  const isRonSearchUrl = Boolean(url?.startsWith('ron://search'))
  const urlSearchQuery = url ? getSearchQueryFromRonUrl(url) : null
  const urlSearchLevel = url ? getSearchLevelFromRonUrl(url) : null
  const urlSearchContext = url ? getSearchContextFromRonUrl(url) : null

  const showSingleOverrideSearch =
    !isSplitPane &&
    isHomeUrl &&
    Boolean(
      singleSearchOverride?.forceResults ||
        selectShowFullResults(searchStore) ||
        singleSearchOverride?.query,
    )

  if (isRonSearchUrl || showSingleOverrideSearch) {
    const query =
      (urlSearchQuery && urlSearchQuery.trim() ? urlSearchQuery : null) ||
      singleSearchOverride?.query ||
      (!isSplitPane ? searchStore.query : '') ||
      ''
    const level =
      urlSearchLevel ??
      singleSearchOverride?.level ??
      preferredSearchLevel ??
      DEFAULT_SEARCH_LEVEL
    const contextId = urlSearchContext ?? singleSearchOverride?.contextId ?? null

    return (
      <div className="h-full overflow-y-auto">
        <SearchResultsPage
          query={query}
          level={level}
          contextId={contextId}
          onBack={() => {
            if (!isSplitPane) searchStore.clearSearch()
            navigateTabByIdOrActive(tabId, 'ron://home')
          }}
        />
      </div>
    )
  }

  if (!isSplitPane && isHomeUrl && selectShowChat(searchStore) && searchStore.query) {
    return (
      <SearchChat
        searchResult={{
          query: searchStore.query,
          answer: searchStore.quickResult?.answer,
          sources: searchStore.quickResult?.sources,
        }}
        onBack={() => {
          searchStore.setPhase(searchStore.isStreaming ? 'answering' : 'complete')
        }}
      />
    )
  }

  if (url === 'ron://projects' || url === 'ron://projects/') {
    return <ProjectsIndexPage key={userId} />
  }

  const projectRoute = url?.match(/^ron:\/\/project\/([^/?#]+)(?:\/docs\/([^/?#]+))?\/?$/)
  if (projectRoute && projectRoute[1]) {
    return (
      <ProjectHomePage
        key={`${userId}:${projectRoute[1]}`}
        projectKey={projectRoute[1]}
        {...(projectRoute[2] !== undefined ? { documentId: projectRoute[2] } : {})}
      />
    )
  }

  const documentsRoute = parseDocumentsLibraryUrl(url)
  if (documentsRoute) {
    return (
      <DocumentsPage
        key={`${userId}:${tabId ?? 'single'}`}
        documentId={documentsRoute.documentId}
      />
    )
  }

  const researchRoute = parseResearchUrl(url)
  if (researchRoute) {
    return (
      <DeepResearchPage
        key={`${userId}:${tabId ?? 'single'}`}
        sessionId={researchRoute.sessionId}
      />
    )
  }

  if (url?.startsWith('ron://read?')) {
    return <ArticleReaderPage key={url} href={url} />
  }

  if (url === 'ron://discover' || url === 'ron://discover/') {
    return <DiscoverPage />
  }

  if (url === 'ron://calendar' || url === 'ron://calendar/') {
    return (
      <div className="h-full overflow-auto bg-surface-0 text-ink dark:bg-surface-900 dark:text-ink-inverse">
        <ErrorBoundary componentName="Calendar"><CalendarPage /></ErrorBoundary>
      </div>
    )
  }

  if (url === 'ron://vibe' || url === 'ron://vibe/') {
    return (
      <div className="h-full overflow-auto bg-surface-0 text-ink dark:bg-surface-900 dark:text-ink-inverse">
        <ErrorBoundary componentName="SuperAgentInterface"><SuperAgentInterface /></ErrorBoundary>
      </div>
    )
  }

  if (url === 'ron://build' || url === 'ron://build/') {
    return <BuildWorkbenchPage />
  }

  if (url === 'ron://library' || url === 'ron://library/' || url?.startsWith('ron://library?')) {
    return <LibraryPage key={`${userId}:${tabId ?? 'single'}`} url={url} />
  }

  if (url === 'ron://execute' || url === 'ron://execute/') {
    return <ExecutePage />
  }

  // `ron://home` (including every newly added tab) always opens the Home search page.
  return <ErrorBoundary componentName="SearchHome"><SearchHome /></ErrorBoundary>
}
