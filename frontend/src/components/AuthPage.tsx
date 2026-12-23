import { useState } from 'react'
import { api } from '../api'

export default function AuthPage({ onSuccess }: { onSuccess: (token: string) => void }) {
  const [mode, setMode] = useState<'login' | 'register'>('login')
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function submit(e: React.FormEvent) {
    e.preventDefault()
    setError('')
    setBusy(true)
    try {
      const res = mode === 'login'
        ? await api.login(username, password)
        : await api.register(username, password)
      onSuccess(res.access_token)
    } catch (err) {
      setError(err instanceof Error ? err.message : '操作失败')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center p-4">
      <div className="glass w-full max-w-sm rounded-2xl border border-[var(--sk-border)] bg-[var(--sk-panel)] p-8 shadow-xl">
        <div className="mb-6 text-center">
          <div className="mx-auto mb-3 flex h-11 w-11 items-center justify-center rounded-xl bg-[var(--sk-user-bubble)] text-lg font-semibold text-white">D</div>
          <h1 className="text-xl font-semibold text-[var(--sk-text)]">DeepSeek 聊天页面</h1>
          <p className="mt-1 text-xs text-[var(--sk-muted)]">流式对话 · 深度思考 · 联网搜索</p>
        </div>
        <div className="mb-5 flex rounded-lg bg-[var(--sk-chip-bg)] p-1 text-sm">
          {(['login', 'register'] as const).map((m) => (
            <button key={m} type="button" onClick={() => { setMode(m); setError('') }}
              className={`flex-1 rounded-md py-1.5 transition ${
                mode === m
                  ? 'bg-[var(--sk-panel)] font-medium text-[var(--sk-text)] shadow-sm'
                  : 'text-[var(--sk-muted)]'
              }`}>
              {m === 'login' ? '登录' : '注册'}
            </button>
          ))}
        </div>
        <form onSubmit={submit} className="space-y-4">
          <div>
            <label className="mb-1 block text-xs font-medium text-[var(--sk-text-soft)]">用户名</label>
            <input value={username} onChange={(e) => setUsername(e.target.value)}
              required minLength={3} maxLength={32} placeholder="3–32 个字符"
              className="w-full rounded-lg border border-[var(--sk-border)] bg-transparent px-3 py-2 text-sm text-[var(--sk-text)] outline-none placeholder:text-[var(--sk-muted)] focus:border-[var(--sk-brand)]" />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-[var(--sk-text-soft)]">密码</label>
            <input type="password" value={password} onChange={(e) => setPassword(e.target.value)}
              required minLength={6} placeholder="至少 6 位"
              className="w-full rounded-lg border border-[var(--sk-border)] bg-transparent px-3 py-2 text-sm text-[var(--sk-text)] outline-none placeholder:text-[var(--sk-muted)] focus:border-[var(--sk-brand)]" />
          </div>
          {error && <p className="rounded-lg bg-red-500/10 px-3 py-2 text-xs text-red-500">{error}</p>}
          <button type="submit" disabled={busy}
            className="w-full rounded-lg bg-[var(--sk-user-bubble)] py-2.5 text-sm font-medium text-white hover:opacity-95 disabled:opacity-50">
            {busy ? '处理中…' : mode === 'login' ? '登录' : '注册并登录'}
          </button>
        </form>
      </div>
    </div>
  )
}
