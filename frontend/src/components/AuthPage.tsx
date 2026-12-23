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
    <div className="flex min-h-screen items-center justify-center bg-[#f7f8fa] p-4">
      <div className="w-full max-w-sm rounded-2xl bg-white p-8 shadow-sm border border-gray-100">
        <div className="mb-6 text-center">
          <div className="mx-auto mb-3 flex h-11 w-11 items-center justify-center rounded-xl bg-brand text-lg font-semibold text-white">D</div>
          <h1 className="text-xl font-semibold text-gray-900">DeepSeek 聊天页面</h1>
          <p className="mt-1 text-xs text-gray-500">流式对话 · 深度思考 · 联网搜索</p>
        </div>
        <div className="mb-5 flex rounded-lg bg-gray-100 p-1 text-sm">
          {(['login', 'register'] as const).map((m) => (
            <button key={m} type="button" onClick={() => { setMode(m); setError('') }}
              className={`flex-1 rounded-md py-1.5 transition ${mode === m ? 'bg-white font-medium text-gray-900 shadow-sm' : 'text-gray-500'}`}>
              {m === 'login' ? '登录' : '注册'}
            </button>
          ))}
        </div>
        <form onSubmit={submit} className="space-y-4">
          <div>
            <label className="mb-1 block text-xs font-medium text-gray-600">用户名</label>
            <input value={username} onChange={(e) => setUsername(e.target.value)}
              required minLength={3} maxLength={32} placeholder="3–32 个字符"
              className="w-full rounded-lg border border-gray-200 px-3 py-2 text-sm outline-none focus:border-brand" />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-gray-600">密码</label>
            <input type="password" value={password} onChange={(e) => setPassword(e.target.value)}
              required minLength={6} placeholder="至少 6 位"
              className="w-full rounded-lg border border-gray-200 px-3 py-2 text-sm outline-none focus:border-brand" />
          </div>
          {error && <p className="rounded-lg bg-red-50 px-3 py-2 text-xs text-red-600">{error}</p>}
          <button type="submit" disabled={busy}
            className="w-full rounded-lg bg-brand py-2.5 text-sm font-medium text-white hover:opacity-95 disabled:opacity-50">
            {busy ? '处理中…' : mode === 'login' ? '登录' : '注册并登录'}
          </button>
        </form>
      </div>
    </div>
  )
}
