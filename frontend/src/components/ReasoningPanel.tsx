import { useEffect, useState } from 'react'

interface Props {
  content: string
  streaming: boolean
}

export default function ReasoningPanel({ content, streaming }: Props) {
  const [expanded, setExpanded] = useState(true)

  useEffect(() => {
    if (streaming) setExpanded(true)
  }, [streaming])

  if (!content) return null
  return (
    <div className="glass mb-3 rounded-lg border border-[var(--sk-border-soft)] bg-[var(--sk-panel-soft)] text-xs text-[var(--sk-muted)]">
      <button type="button" onClick={() => setExpanded((v) => !v)}
        className="flex w-full items-center justify-between px-3 py-2 text-left font-medium text-[var(--sk-text-soft)]">
        <span className="flex items-center gap-1.5">
          <span className="inline-block h-2 w-2 rounded-full bg-[var(--sk-brand)]" />
          深度思考{streaming ? '中…' : ''}
        </span>
        <span>{expanded ? '收起' : '展开'}</span>
      </button>
      {expanded && (
        <div className="whitespace-pre-wrap border-t border-[var(--sk-border-soft)] px-3 py-2 leading-relaxed text-[var(--sk-text-soft)]">
          {content}
        </div>
      )}
    </div>
  )
}
