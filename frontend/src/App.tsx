import { useCallback, useEffect, useState } from 'react'
import { api, clearToken, getToken, setToken } from './api'
import AuthPage from './components/AuthPage'
import BootScreen from './components/BootScreen'
import ChatArea from './components/ChatArea'
import Sidebar from './components/Sidebar'
import SkinBackground from './components/SkinBackground'
import type { Conversation } from './types'

const SKIN_KEY = 'ds_whale_skin'
const BOOT_KEY = 'ds_boot_played'

export default function App() {
  const [token, setAuthToken] = useState<string | null>(getToken())
  const [username, setUsername] = useState('')
  const [conversations, setConversations] = useState<Conversation[]>([])
  const [activeId, setActiveId] = useState<number | null>(null)
  const [error, setError] = useState('')
  const [skin, setSkin] = useState<boolean>(() => localStorage.getItem(SKIN_KEY) !== 'off')
  const [booting, setBooting] = useState<boolean>(() => !sessionStorage.getItem(BOOT_KEY))

  useEffect(() => {
    document.body.dataset.skin = skin ? 'whale' : ''
    localStorage.setItem(SKIN_KEY, skin ? 'on' : 'off')
  }, [skin])

  const refreshConversations = useCallback(async () => {
    try {
      setConversations(await api.listConversations())
    } catch (err) {
      setError(err instanceof Error ? err.message : '加载会话列表失败')
    }
  }, [])

  useEffect(() => {
    if (!token) return
    api.me()
      .then((user) => setUsername(user.username))
      .catch(() => { clearToken(); setAuthToken(null) })
    void refreshConversations()
  }, [token, refreshConversations])

  function handleLogin(newToken: string) {
    setToken(newToken)
    setAuthToken(newToken)
  }

  function handleLogout() {
    clearToken()
    setAuthToken(null)
    setConversations([])
    setActiveId(null)
  }

  async function handleCreate() {
    try {
      const conv = await api.createConversation()
      setConversations((prev) => [conv, ...prev])
      setActiveId(conv.id)
    } catch (err) {
      setError(err instanceof Error ? err.message : '新建会话失败')
    }
  }

  async function handleRename(id: number, title: string) {
    try {
      const updated = await api.renameConversation(id, title)
      setConversations((prev) => prev.map((c) => c.id === id ? updated : c))
    } catch (err) {
      setError(err instanceof Error ? err.message : '重命名失败')
    }
  }

  async function handleDelete(id: number) {
    try {
      await api.deleteConversation(id)
      setConversations((prev) => {
        const rest = prev.filter((c) => c.id !== id)
        if (activeId === id) setActiveId(rest[0]?.id ?? null)
        return rest
      })
    } catch (err) {
      setError(err instanceof Error ? err.message : '删除失败')
    }
  }

  function finishBoot() {
    sessionStorage.setItem(BOOT_KEY, '1')
    setBooting(false)
  }

  const boot = booting ? <BootScreen onFinish={finishBoot} /> : null
  const bg = skin ? <SkinBackground /> : null

  if (!token) {
    return (
      <>
        {bg}
        <AuthPage onSuccess={handleLogin} />
        {boot}
      </>
    )
  }

  const active = conversations.find((c) => c.id === activeId) ?? null
  return (
    <>
      {bg}
      <div className="flex h-screen w-screen overflow-hidden">
        <Sidebar
          conversations={conversations}
          activeId={activeId}
          username={username}
          skin={skin}
          onToggleSkin={() => setSkin((v) => !v)}
          onSelect={setActiveId}
          onCreate={() => void handleCreate()}
          onRename={(id, title) => void handleRename(id, title)}
          onDelete={(id) => void handleDelete(id)}
          onLogout={handleLogout}
        />
        <ChatArea
          conversation={active}
          onConversationTouched={() => void refreshConversations()}
          onCreateConversation={() => void handleCreate()}
        />
        {error && (
          <div className="fixed bottom-4 right-4 rounded-lg bg-red-600 px-4 py-2 text-xs text-white shadow">
            {error}
            <button className="ml-3 underline" onClick={() => setError('')}>关闭</button>
          </div>
        )}
      </div>
      {boot}
    </>
  )
}
