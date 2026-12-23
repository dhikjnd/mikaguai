import { useState } from 'react'
import type { Conversation } from '../types'

interface Props {
  conversations: Conversation[]
  activeId: number | null
  username: string
  skin: boolean
  onToggleSkin: () => void
  onSelect: (id: number) => void
  onCreate: () => void
  onRename: (id: number, title: string) => void
  onDelete: (id: number) => void
  onLogout: () => void
}

export default function Sidebar({
  conversations, activeId, username, skin, onToggleSkin,
  onSelect, onCreate, onRename, onDelete, onLogout,
}: Props) {
  const [editingId, setEditingId] = useState<number | null>(null)
  const [draft, setDraft] = useState('')

  function startRename(conv: Conversation) {
    setEditingId(conv.id)
    setDraft(conv.title)
  }

  function commitRename(id: number) {
    const title = draft.trim()
    if (title) onRename(id, title)
    setEditingId(null)
  }

  return (
    <aside className="glass flex h-full w-56 shrink-0 flex-col border-r border-[var(--sk-border-soft)] bg-[var(--sk-sidebar)]">
      <div className="p-3">
        <button onClick={onCreate}
          className="w-full rounded-lg border border-[var(--sk-chip-active-border)] bg-[var(--sk-chip-active-bg)] py-2 text-sm font-medium text-[var(--sk-brand)] transition hover:opacity-90">
          + 新建会话
        </button>
      </div>
      <div className="flex-1 overflow-y-auto px-2">
        {conversations.map((conv) => (
          <div key={conv.id}
            className={`group mb-1 flex cursor-pointer items-center rounded-lg px-2 py-2 text-sm transition ${
              activeId === conv.id
                ? 'bg-[var(--sk-active-bg)] text-[var(--sk-brand)]'
                : 'text-[var(--sk-text-soft)] hover:bg-[var(--sk-hover)]'
            }`}
            onClick={() => activeId !== conv.id && onSelect(conv.id)}>
            {editingId === conv.id ? (
              <input autoFocus value={draft} onChange={(e) => setDraft(e.target.value)}
                onClick={(e) => e.stopPropagation()}
                onBlur={() => commitRename(conv.id)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter') commitRename(conv.id)
                  if (e.key === 'Escape') setEditingId(null)
                }}
                className="w-full rounded border border-[var(--sk-brand)] bg-transparent px-1.5 py-0.5 text-sm text-[var(--sk-text)] outline-none" />
            ) : (
              <>
                <span className="flex-1 truncate">{conv.title}</span>
                <div className="hidden shrink-0 gap-1 group-hover:flex">
                  <button title="重命名" onClick={(e) => { e.stopPropagation(); startRename(conv) }}
                    className="rounded px-1 text-xs text-[var(--sk-muted)] hover:bg-[var(--sk-hover)]">改名</button>
                  <button title="删除" onClick={(e) => {
                    e.stopPropagation()
                    if (window.confirm(`确定删除会话「${conv.title}」？`)) onDelete(conv.id)
                  }} className="rounded px-1 text-xs text-[var(--sk-muted)] hover:bg-red-500/20 hover:text-red-400">删</button>
                </div>
              </>
            )}
          </div>
        ))}
      </div>
      <div className="flex flex-col gap-2 border-t border-[var(--sk-border-soft)] px-4 py-3 text-xs text-[var(--sk-muted)]">
        <button onClick={onToggleSkin} title="切换鲸鱼娘视频背景"
          className="flex items-center gap-2 text-left transition hover:text-[var(--sk-text)]">
          <span className={`inline-block h-2 w-2 rounded-full ${skin ? 'bg-[#39ffd1]' : 'bg-[var(--sk-muted)]'}`} />
          鲸鱼娘背景 {skin ? '开' : '关'}
        </button>
        <div className="flex items-center justify-between">
          <span className="truncate">{username}</span>
          <button onClick={onLogout} className="transition hover:text-[var(--sk-text)]">退出</button>
        </div>
      </div>
    </aside>
  )
}
