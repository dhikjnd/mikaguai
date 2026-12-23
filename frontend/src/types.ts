export type ModelId = 'flash' | 'v4 Pro'
export type ReasoningLevel = 'low' | 'high' | 'max'

export interface Conversation {
  id: number
  title: string
  model: ModelId
  created_at: string
  updated_at: string
}

export interface SearchSource {
  title: string
  url: string
  snippet: string
}

export interface Message {
  id: number
  conversation_id: number
  role: 'user' | 'assistant'
  content: string
  reasoning_content?: string | null
  search_sources?: SearchSource[] | null
  search_available?: boolean
  model?: string | null
  created_at: string
}

export interface ChatRequest {
  conversation_id: number
  content: string
  model: ModelId
  enable_deep_think: boolean
  reasoning_level?: ReasoningLevel
  enable_web_search: boolean
}

export type SSEHandler = (data: any) => void

export interface SSEHandlers {
  meta?: SSEHandler
  search?: SSEHandler
  reasoning?: SSEHandler
  delta?: SSEHandler
  done?: SSEHandler
  error?: SSEHandler
}
