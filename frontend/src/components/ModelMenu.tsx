import { useEffect, useRef, useState } from 'react'
import type { ModelId, ReasoningLevel } from '../types'

interface Props {
  model: ModelId
  onModelChange: (model: ModelId) => void
  reasoning: ReasoningLevel
  onReasoningChange: (level: ReasoningLevel) => void
  webSearch: boolean
  onWebSearchChange: (enabled: boolean) => void
}

const MODEL_LABEL: Record<ModelId, string> = {
  flash: 'DeepSeek-V4.1-Flash',
  'v4 Pro': 'DeepSeek-V4-Pro',
}
const LEVEL_LABEL: Record<ReasoningLevel, string> = { low: 'Low', high: 'High', max: 'Max' }

type Submenu = 'model' | 'level' | 'search' | null

export default function ModelMenu({
  model, onModelChange, reasoning, onReasoningChange, webSearch, onWebSearchChange,
}: Props) {
  const [open, setOpen] = useState(false)
  const [submenu, setSubmenu] = useState<Submenu>(null)
  const rootRef = useRef<HTMLDivElement | null>(null)

  useEffect(() => {
    if (!open) return
    const onDown = (e: MouseEvent) => {
      if (rootRef.current && !rootRef.current.contains(e.target as Node)) {
        setOpen(false)
        setSubmenu(null)
      }
    }
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') { setOpen(false); setSubmenu(null) }
    }
    document.addEventListener('mousedown', onDown)
    document.addEventListener('keydown', onKey)
    return () => {
      document.removeEventListener('mousedown', onDown)
      document.removeEventListener('keydown', onKey)
    }
  }, [open])

  const toggleSub = (name: Exclude<Submenu, null>) => setSubmenu((s) => (s === name ? null : name))

  return (
    <div ref={rootRef} className="relative">
      <button type="button" onClick={() => { setOpen((v) => !v); setSubmenu(null) }}
        className="flex items-center gap-1.5 rounded-full px-2 py-1 text-xs text-[var(--sk-text)] hover:bg-[var(--sk-hover)]">
        {model === 'flash' && <Badge>1214</Badge>}
        <span>{MODEL_LABEL[model]}</span>
        <span className="text-[var(--sk-muted)]">{LEVEL_LABEL[reasoning]}</span>
        <Chevron open={open} />
      </button>

      {open && (
        <div className="absolute bottom-full right-0 z-30 mb-2 flex items-end gap-1.5">
          {submenu && (
            <div className="w-56 rounded-2xl border border-[var(--sk-border)] bg-[var(--sk-popup-bg)] p-1.5 shadow-xl">
              {submenu === 'model' && (
                <>
                  <Option selected={model === 'flash'} onClick={() => { onModelChange('flash'); setSubmenu(null); setOpen(false) }}>
                    DeepSeek-V4.1-Flash <Badge>1214</Badge>
                  </Option>
                  <Option selected={model === 'v4 Pro'} onClick={() => { onModelChange('v4 Pro'); setSubmenu(null); setOpen(false) }}>
                    DeepSeek-V4-Pro
                  </Option>
                </>
              )}
              {submenu === 'level' && (
                <>
                  {(['low', 'high', 'max'] as ReasoningLevel[]).map((lv) => (
                    <Option key={lv} selected={reasoning === lv}
                      onClick={() => { onReasoningChange(lv); setSubmenu(null); setOpen(false) }}>
                      {LEVEL_LABEL[lv]}
                    </Option>
                  ))}
                </>
              )}
              {submenu === 'search' && (
                <>
                  <Option selected={webSearch} onClick={() => { onWebSearchChange(true); setSubmenu(null); setOpen(false) }}>开启</Option>
                  <Option selected={!webSearch} onClick={() => { onWebSearchChange(false); setSubmenu(null); setOpen(false) }}>关闭</Option>
                </>
              )}
            </div>
          )}

          <div className="w-72 rounded-2xl border border-[var(--sk-border)] bg-[var(--sk-popup-bg)] p-1.5 shadow-xl">
            <MenuRow label="模型" value={MODEL_LABEL[model]} badge={model === 'flash' ? '1214' : undefined}
              active={submenu === 'model'} onClick={() => toggleSub('model')} />
            <MenuRow label="推理等级" value={LEVEL_LABEL[reasoning]}
              active={submenu === 'level'} onClick={() => toggleSub('level')} />
            <MenuRow label="联网搜索" value={webSearch ? '开启' : '关闭'}
              active={submenu === 'search'} onClick={() => toggleSub('search')} />
          </div>
        </div>
      )}
    </div>
  )
}

function Badge({ children }: { children: React.ReactNode }) {
  return (
    <span className="rounded-full bg-[var(--sk-chip-active-bg)] px-1.5 py-0.5 text-[10px] font-medium text-[var(--sk-brand)]">{children}</span>
  )
}

function Chevron({ open }: { open: boolean }) {
  return (
    <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"
      strokeLinecap="round" strokeLinejoin="round" className={`text-[var(--sk-muted)] transition-transform ${open ? '' : 'rotate-180'}`}>
      <path d="M6 15l6-6 6 6" />
    </svg>
  )
}

function MenuRow({ label, value, badge, active, onClick }: {
  label: string; value: string; badge?: string; active: boolean; onClick: () => void
}) {
  return (
    <button type="button" onClick={onClick}
      className={`flex w-full items-center justify-between rounded-xl px-3 py-2.5 text-left text-sm transition ${
        active ? 'bg-[var(--sk-hover)]' : 'hover:bg-[var(--sk-hover)]'
      }`}>
      <span className="font-medium text-[var(--sk-text)]">{label}</span>
      <span className="flex items-center gap-1.5 text-[var(--sk-muted)]">
        {value}
        {badge && <Badge>{badge}</Badge>}
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"
          strokeLinecap="round" strokeLinejoin="round" className="text-[var(--sk-muted)]">
          <path d="M9 6l6 6-6 6" />
        </svg>
      </span>
    </button>
  )
}

function Option({ selected, onClick, children }: {
  selected: boolean; onClick: () => void; children: React.ReactNode
}) {
  return (
    <button type="button" onClick={onClick}
      className={`flex w-full items-center justify-between rounded-xl px-3 py-2.5 text-left text-sm text-[var(--sk-text)] transition ${
        selected ? 'bg-[var(--sk-hover)] font-medium' : 'hover:bg-[var(--sk-hover)]'
      }`}>
      <span className="flex items-center gap-1.5">{children}</span>
      {selected && (
        <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2"
          strokeLinecap="round" strokeLinejoin="round" className="text-[var(--sk-text)]">
          <path d="M5 13l4 4L19 7" />
        </svg>
      )}
    </button>
  )
}
