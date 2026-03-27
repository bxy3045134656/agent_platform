import { create } from 'zustand'

// Types
export interface Agent {
  id: string
  name: string
  role: string
  avatar: string
  color: string
  status: 'idle' | 'thinking' | 'working' | 'waiting' | 'done' | 'error'
  current_task: string | null
  metrics: {
    llm_requests: number
    tokens_input: number
    tokens_output: number
    tokens_total: number
    cost_usd: number
    avg_latency_ms: number
    messages_sent: number
    messages_received: number
    tasks_completed: number
    error_count: number
  }
  personality?: {
    style: string
    traits: string[]
    communication: string
  }
}

export interface AgentMessage {
  id: string
  task_id: string
  from_agent: string
  to_agent: string
  type: string
  content: string
  timestamp: string
}

export interface SubTask {
  id: string
  title: string
  description: string
  assigned_to: string | null
  status: string
  result: string | null
  order: number
}

export interface Task {
  id: string
  title: string
  description: string
  status: string
  type: string
  subtasks: SubTask[]
  messages: AgentMessage[]
  result: string | null
  metrics: Record<string, any>
  created_at: string
  updated_at: string
  completed_at: string | null
}

export interface Toast {
  id: string
  type: 'success' | 'info' | 'warning' | 'error'
  message: string
}

interface AppState {
  // Connection
  ws: WebSocket | null
  connected: boolean

  // Data
  agents: Agent[]
  tasks: Task[]
  currentTask: Task | null
  messages: AgentMessage[]
  toasts: Toast[]

  // UI
  activeView: 'office' | 'flow' | 'comm'
  activeNav: string
  modalOpen: boolean

  // Actions
  setWs: (ws: WebSocket | null) => void
  setConnected: (v: boolean) => void
  setAgents: (agents: Agent[]) => void
  updateAgent: (id: string, updates: Partial<Agent>) => void
  setTasks: (tasks: Task[]) => void
  setCurrentTask: (task: Task | null) => void
  addMessage: (msg: AgentMessage) => void
  setMessages: (msgs: AgentMessage[]) => void
  addToast: (toast: Omit<Toast, 'id'>) => void
  removeToast: (id: string) => void
  setActiveView: (v: 'office' | 'flow' | 'comm') => void
  setActiveNav: (v: string) => void
  setModalOpen: (v: boolean) => void
}

export const useStore = create<AppState>((set) => ({
  ws: null,
  connected: false,
  agents: [],
  tasks: [],
  currentTask: null,
  messages: [],
  toasts: [],
  activeView: 'office',
  activeNav: 'dashboard',
  modalOpen: false,

  setWs: (ws) => set({ ws }),
  setConnected: (connected) => set({ connected }),
  setAgents: (agents) => set({ agents }),
  updateAgent: (id, updates) => set((s) => ({
    agents: s.agents.map((a) => (a.id === id ? { ...a, ...updates } : a)),
  })),
  setTasks: (tasks) => set({ tasks }),
  setCurrentTask: (currentTask) => set({ currentTask }),
  addMessage: (msg) => set((s) => ({ messages: [...s.messages, msg] })),
  setMessages: (messages) => set({ messages }),
  addToast: (toast) => {
    const id = Date.now().toString()
    set((s) => ({ toasts: [...s.toasts, { ...toast, id }] }))
    setTimeout(() => {
      set((s) => ({ toasts: s.toasts.filter((t) => t.id !== id) }))
    }, 4000)
  },
  removeToast: (id) => set((s) => ({ toasts: s.toasts.filter((t) => t.id !== id) })),
  setActiveView: (activeView) => set({ activeView }),
  setActiveNav: (activeNav) => set({ activeNav }),
  setModalOpen: (modalOpen) => set({ modalOpen }),
}))
