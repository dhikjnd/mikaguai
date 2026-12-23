import type { SearchSource } from '../types'

interface Props {
  sources: SearchSource[] | null | undefined
  available?: boolean
}

export default function SearchSources({ sources, available = true }: Props) {
  if (!sources?.length) {
    return available ? null : (
      <div className="mb-3 rounded-lg border border-amber-500/40 bg-amber-500/10 px-3 py-2 text-xs text-amber-500">
        联网搜索暂不可用，已使用模型自身知识回答
      </div>
    )
  }
  return (
    <div className="glass mb-3 rounded-lg border border-[var(--sk-border-soft)] bg-[var(--sk-panel-soft)] px-3 py-2">
      <div className="mb-1.5 text-xs font-medium text-[var(--sk-text-soft)]">联网搜索来源</div>
      <div className="space-y-1.5">
        {sources.map((s, i) => (
          <a key={`${s.url}-${i}`} href={s.url} target="_blank" rel="noreferrer"
            className="block rounded-md border border-transparent bg-[var(--sk-panel)] px-2.5 py-1.5 text-xs transition hover:border-[var(--sk-border)]">
            <div className="font-medium text-[var(--sk-brand)]">{i + 1}. {s.title || s.url}</div>
            {s.snippet && <div className="mt-0.5 line-clamp-2 text-[var(--sk-muted)]">{s.snippet}</div>}
          </a>
        ))}
      </div>
    </div>
  )
}
