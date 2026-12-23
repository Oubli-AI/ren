/**
 * A search tool call in AI Elements' Chain of Thought: its queries and sources as `ChainOfThoughtSearchResults`, its
 * pictures and video stills as `ChainOfThoughtImage` (`lib/search-view.ts` reads them from the call). xAI's own tools
 * return no results: their calls are steps, and the answer's citations and pictures follow as steps of their own.
 */
import { GlobeIcon, ImageIcon, SearchIcon, SparklesIcon } from 'lucide-react'
import { ChainOfThoughtImage, ChainOfThoughtSearchResult, ChainOfThoughtSearchResults, ChainOfThoughtStep } from '@/components/ai-elements/chain-of-thought'
import { Image } from '@/components/ai-elements/image'
import { Task, TaskContent, TaskItem, TaskTrigger } from '@/components/ai-elements/task'
import { serverToolStep, type SearchView } from '@/lib/search-view'
import type { ServerToolCall } from '@/lib/panel-stream'

export const renderSearchPills = (items: SearchView['results']) => (
  <ChainOfThoughtSearchResults>
    {items.map((result, index) => (
      result.url ? (
        <a key={result.url} href={result.url} target="_blank" rel="noopener noreferrer" title={result.hint ?? result.url}>
          <ChainOfThoughtSearchResult>{result.label}</ChainOfThoughtSearchResult>
        </a>
      ) : (
        <ChainOfThoughtSearchResult key={`${result.label}-${index}`} title={result.hint}>
          {result.label}
        </ChainOfThoughtSearchResult>
      )
    ))}
  </ChainOfThoughtSearchResults>
)

/** Pictures side by side at one height, each whole; more than fit scroll sideways. One opens its page, or itself. */
export const renderSearchImages = (items: SearchView['images']) => items.length > 0 && (
  <div className="mt-2 flex snap-x gap-2 overflow-x-auto pb-1 scrollbar-thin">
    {items.map((img) => (
      <ChainOfThoughtImage key={img.url} caption={img.caption}
        className="mt-0 shrink-0 snap-start [&>div]:p-0 [&>p]:w-0 [&>p]:min-w-full [&>p]:truncate">
        <a href={img.originUrl ?? img.url} target="_blank" rel="noopener noreferrer" title={img.caption}>
          <Image src={img.url} alt={img.caption ?? 'Search result'} loading="lazy" referrerPolicy="no-referrer"
            className="h-44 w-auto min-w-24 max-w-80 rounded-none object-cover transition-transform duration-500 ease-smooth motion-safe:hover:scale-[1.03]" />
        </a>
      </ChainOfThoughtImage>
    ))}
  </div>
)

/** One of xAI's own tool calls. */
export function ServerToolCallStep({ call, active = false }: { call: ServerToolCall; active?: boolean }) {
  const step = serverToolStep(call)
  return (
    <ChainOfThoughtStep icon={SearchIcon} label={step.label} description={step.description} status={active ? 'active' : 'complete'}>
      {step.pills.length > 0 && renderSearchPills(step.pills.map((label) => ({ label })))}
      {renderSearchImages(step.images)}
    </ChainOfThoughtStep>
  )
}

/** The sources an answer cites and the pictures it embeds. */
export function AnswerResultSteps({ sources, images }: Pick<SearchView, 'images'> & { sources: SearchView['results'] }) {
  return <>
    {sources.length > 0 && (
      <ChainOfThoughtStep icon={GlobeIcon} label={`Sources (${sources.length})`}>{renderSearchPills(sources)}</ChainOfThoughtStep>
    )}
    {images.length > 0 && (
      <ChainOfThoughtStep icon={ImageIcon} label={`Images (${images.length})`}>{renderSearchImages(images)}</ChainOfThoughtStep>
    )}
  </>
}

/** What a model searched with its provider's own tools: its calls, the sources it cites and the pictures it embeds. */
export function ServerResearch({ calls, sources, images, streaming }: {
  calls: ServerToolCall[]; sources: SearchView['results']; images: SearchView['images']; streaming: boolean
}) {
  const count = (n: number, noun: string) => n ? `${n} ${noun}${n === 1 ? '' : 's'}` : ''
  return (
    <Task className="my-3" defaultOpen={streaming || images.length > 0}>
      <TaskTrigger title={calls.length ? 'Research & Grounding' : 'Grounded Sources'} status={streaming ? 'running' : 'success'}
        description={[count(calls.length, 'step'), count(sources.length, 'source'), count(images.length, 'image')].filter(Boolean).join(' · ') || undefined} />
      <TaskContent>
        {calls.map((call) => <ServerToolCallStep key={call.id} call={call} />)}
        <AnswerResultSteps sources={sources} images={images} />
      </TaskContent>
    </Task>
  )
}

/** What a search did, step by step. */
export function SearchSteps({ view }: { view: SearchView }) {
  const status = view.status === 'running' || view.status === 'pending' ? 'active' : 'complete'
  return <>
    {view.queries.length > 0 && (
      <ChainOfThoughtStep icon={SearchIcon} label="Queries" status={view.results.length ? 'complete' : status}>
        <ChainOfThoughtSearchResults>
          {view.queries.map((q) => <ChainOfThoughtSearchResult key={q}>{q}</ChainOfThoughtSearchResult>)}
        </ChainOfThoughtSearchResults>
      </ChainOfThoughtStep>
    )}
    {view.results.length > 0 && (
      <ChainOfThoughtStep icon={GlobeIcon} label={`Sources (${view.results.length})`} status={status}>
        {renderSearchPills(view.results)}
      </ChainOfThoughtStep>
    )}
    {view.images.length > 0 && (
      <ChainOfThoughtStep icon={ImageIcon} label={`Images (${view.images.length})`} status={status}>
        {renderSearchImages(view.images)}
      </ChainOfThoughtStep>
    )}
    {view.summary && (
      <ChainOfThoughtStep icon={SparklesIcon} label={view.status === 'error' ? 'Error' : 'Summary'} status="complete">
        <TaskItem>{view.summary}</TaskItem>
      </ChainOfThoughtStep>
    )}
  </>
}
