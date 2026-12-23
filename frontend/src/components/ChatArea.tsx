import { useEffect, useRef, useState } from 'react'
import { api, streamChat } from '../api'
import type { Conversation, Message, ModelId, ReasoningLevel } from '../types'
import MarkdownView from './MarkdownView'
import ModelMenu from './ModelMenu'
import ReasoningPanel from './ReasoningPanel'
import SearchSources from './SearchSources'

interface Props {
  conversation: Conversation | null
  onConversationTouched: () => void
  onCreateConversation: () => void
}

export default function ChatArea({ conversation, onConversationTouched, onCreateConversation }: Props) {
  const [messages, setMessages] = useState<Message[]>([])
  const [input, setInput] = useState('')
  const [streaming, setStreaming] = useState(false)
  const [reasoning, setReasoning] = useState<ReasoningLevel>('high')
  const [enableWebSearch, setEnableWebSearch] = useState(false)
  const [model, setModel] = useState<ModelId>('flash')
  const [error, setError] = useState('')
  const abortRef = useRef<AbortController | null>(null)
  const bottomRef = useRef<HTMLDivElement | null>(null)

  useEffect(() => {
    abortRef.current?.abort()
    setStreaming(false)
    setError('')
    if (!conversation) {
      setMessages([])
      return
    }
    let cancelled = false
    api.listMessages(conversation.id)
      .then((rows) => { if (!cancelled) setMessages(rows) })
      .catch((err) => { if (!cancelled) setError(err instanceof Error ? err.message : '加载消息失败') })
    return () => { cancelled = true }
  }, [conversation?.id])

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, streaming])

  async function send() {
    const content = input.trim()
    if (!conversation || !content || streaming) return
    setError('')
    const now = new Date().toISOString()
    const userMsg: Message = {
      id: -Date.now(), conversation_id: conversation.id, role: 'user',
      content, created_at: now,
    }
    const assistantMsg: Message = {
      id: -Date.now() - 1, conversation_id: conversation.id, role: 'assistant',
      content: '', created_at: now,
    }
    setMessages((prev) => [...prev, userMsg, assistantMsg])
    setInput('')
    setStreaming(true)
    const controller = new AbortController()
    abortRef.current = controller

    try {
      await streamChat(
        {
          conversation_id: conversation.id,
          content,
          model,
          enable_deep_think: reasoning !== 'low',
          reasoning_level: reasoning,
          enable_web_search: enableWebSearch,
        },
        {
          search: ({ sources, available }) => {
            setMessages((prev) =>
              prev.map((m) => m.id === assistantMsg.id
                ? { ...m, search_sources: sources, search_available: available } : m),
            )
          },
          reasoning: ({ delta }) => {
            setMessages((prev) =>
              prev.map((m) => m.id === assistantMsg.id
                ? { ...m, reasoning_content: (m.reasoning_content || '') + delta } : m),
            )
          },
          delta: ({ delta }) => {
            setMessages((prev) =>
              prev.map((m) => m.id === assistantMsg.id ? { ...m, content: m.content + delta } : m),
            )
          },
          error: ({ message }) => setError(message || '生成失败'),
        },
        controller.signal,
      )
    } catch (err) {
      if ((err as Error).name !== 'AbortError') {
        setError(err instanceof Error ? err.message : '网络异常')
      }
    } finally {
      setStreaming(false)
      abortRef.current = null
      onConversationTouched()
    }
  }

  const streamingId = assistantMsgId(messages)
  const chipClass = (active: boolean) =>
    `rounded-full border px-3 py-1 text-xs transition ${
      active
        ? 'border-[var(--sk-chip-active-border)] bg-[var(--sk-chip-active-bg)] font-medium text-[var(--sk-brand)]'
        : 'border-[var(--sk-border)] bg-[var(--sk-chip-bg)] text-[var(--sk-muted)] hover:border-[var(--sk-brand)]'
    }`

  return (
    <main className="flex h-full flex-1 flex-col bg-[var(--sk-page)]">
      <header className="flex h-12 shrink-0 items-center border-b border-[var(--sk-border-soft)] px-6">
        <h2 className="max-w-lg truncate text-sm font-medium text-[var(--sk-text)]">
          {conversation?.title ?? 'DeepSeek'}
        </h2>
      </header>

      <div className="flex-1 overflow-y-auto px-6 py-6">
        <div className="mx-auto max-w-3xl space-y-7">
          {messages.length === 0 && (
            <div className="pt-28 text-center">
              <div className="mx-auto mb-4 flex h-12 w-12 items-center justify-center rounded-2xl bg-brand text-xl font-semibold text-white">D</div>
              <h3 className="text-lg font-medium text-[var(--sk-text)]">有什么可以帮你？</h3>
              <p className="mt-1 text-xs text-[var(--sk-muted)]">支持 Markdown 流式输出、深度思考与联网搜索</p>
            </div>
          )}
          {messages.map((msg) => {
            const isStreamingThis = streaming && msg.id === streamingId
            return (
              <div key={msg.id} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
                {msg.role === 'user' ? (
                  <div className="max-w-[80%] whitespace-pre-wrap rounded-2xl rounded-br-sm bg-[var(--sk-user-bubble)] px-4 py-2.5 text-sm text-white">
                    {msg.content}
                  </div>
                ) : (
                  <div className="w-full text-sm text-[var(--sk-text)]">
                    <SearchSources sources={msg.search_sources} available={msg.search_available} />
                    <ReasoningPanel content={msg.reasoning_content || ''} streaming={isStreamingThis} />
                    <MarkdownView content={msg.content} streaming={isStreamingThis} />
                    {msg.model && <div className="mt-2 text-right text-[11px] text-[var(--sk-muted)]">模型：{msg.model}</div>}
                  </div>
                )}
              </div>
            )
          })}
          {error && <div className="rounded-lg bg-red-500/10 px-4 py-2 text-xs text-red-500">{error}</div>}
          <div ref={bottomRef} />
        </div>
      </div>

      <div className="shrink-0 px-6 pb-5 pt-2">
        <div className="glass mx-auto max-w-3xl rounded-[22px] border border-[var(--sk-border)] bg-[var(--sk-panel)] px-3.5 pb-3 pt-3 shadow-sm focus-within:border-[var(--sk-brand)]">
          <textarea
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); void send() }
            }}
            rows={2}
            placeholder={conversation ? '发消息给 DeepSeek，/ 调用指令，@ 文件或对话' : '请先新建或选择一个会话'}
            disabled={!conversation}
            className="w-full resize-none bg-transparent px-1 text-sm text-[var(--sk-text)] outline-none placeholder:text-[var(--sk-muted)] disabled:opacity-50"
          />
          <div className="flex items-center justify-between pt-1.5">
            <div className="flex items-center gap-2">
              <button type="button" onClick={onCreateConversation} title="新建会话"
                className="flex h-7 w-7 items-center justify-center rounded-full border border-[var(--sk-border)] bg-[var(--sk-chip-bg)] text-[var(--sk-muted)] transition hover:text-[var(--sk-text)]">
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round">
                  <path d="M12 5v14M5 12h14" />
                </svg>
              </button>
              <button type="button"
                onClick={() => setReasoning((r) => (r === 'low' ? 'high' : 'low'))}
                title={`推理等级：${reasoning}`}
                className={chipClass(reasoning !== 'low')}>
                深度思考{reasoning !== 'low' ? '（开）' : ''}
              </button>
              <button type="button" onClick={() => setEnableWebSearch((v) => !v)}
                className={chipClass(enableWebSearch)}>
                联网搜索{enableWebSearch ? '（开）' : ''}
              </button>
            </div>
            <div className="flex items-center gap-1.5">
              <ModelMenu
                model={model}
                onModelChange={setModel}
                reasoning={reasoning}
                onReasoningChange={setReasoning}
                webSearch={enableWebSearch}
                onWebSearchChange={setEnableWebSearch}
              />
              {streaming ? (
                <button type="button" onClick={() => abortRef.current?.abort()}
                  title="停止生成"
                  className="flex h-8 w-8 items-center justify-center rounded-full bg-[var(--sk-user-bubble)] text-white hover:opacity-90">
                  <span className="block h-2.5 w-2.5 rounded-sm bg-white" />
                </button>
              ) : (
                <button type="button" onClick={() => void send()} disabled={!conversation || !input.trim()}
                  title="发送"
                  className="flex h-8 w-8 items-center justify-center rounded-full bg-[var(--sk-user-bubble)] text-white hover:opacity-90 disabled:opacity-40">
                  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                    <path d="M12 19V5M5 12l7-7 7 7" />
                  </svg>
                </button>
              )}
            </div>
          </div>
        </div>
      </div>
    </main>
  )
}

function assistantMsgId(messages: Message[]): number {
  const last = messages[messages.length - 1]
  return last?.role === 'assistant' ? last.id : -1
}
