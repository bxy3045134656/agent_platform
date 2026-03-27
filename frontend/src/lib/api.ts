const API_BASE = ''

export async function api(path: string, options?: RequestInit) {
  try {
    const res = await fetch(`${API_BASE}${path}`, {
      headers: { 'Content-Type': 'application/json' },
      ...options,
    })
    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: res.statusText }))
      throw new Error(err.detail || `API Error: ${res.status}`)
    }
    return res.json()
  } catch (error) {
    console.error(`API call failed: ${path}`, error)
    throw error
  }
}

export const apiClient = {
  async createTask(data: any) {
    const response = await fetch('/api/tasks', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    })
    
    if (!response.ok) {
      const errorData = await response.json().catch(() => ({ detail: response.statusText }))
      throw new Error(errorData.detail || `HTTP error! status: ${response.status}`)
    }
    
    return response.json()
  },

  async getTasks() {
    const response = await fetch('/api/tasks')
    
    if (!response.ok) {
      const errorData = await response.json().catch(() => ({ detail: response.statusText }))
      throw new Error(errorData.detail || `HTTP error! status: ${response.status}`)
    }
    
    return response.json()
  },

  async getTask(id: string) {
    if (!id || id === 'undefined') {
      throw new Error('Invalid task ID: ' + id)
    }
    
    const response = await fetch(`/api/tasks/${id}`)
    
    if (!response.ok) {
      const errorData = await response.json().catch(() => ({ detail: response.statusText }))
      throw new Error(errorData.detail || `HTTP error! status: ${response.status}`)
    }
    
    return response.json()
  },

  async createTeam(data: any) {
    const response = await fetch('/api/teams', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    })
    
    if (!response.ok) {
      const errorData = await response.json().catch(() => ({ detail: response.statusText }))
      throw new Error(errorData.detail || `HTTP error! status: ${response.status}`)
    }
    
    return response.json()
  },

  async exportTask(taskId: string, format: string) {
    // 返回blob对象用于下载
    const response = await fetch(`/api/tasks/${taskId}/export?format=${format}`)
    
    if (!response.ok) {
      const errorData = await response.json().catch(() => ({ detail: response.statusText }))
      throw new Error(errorData.detail || `HTTP error! status: ${response.status}`)
    }
    
    return response.blob()
  },

  async getConfig() {
    const response = await fetch('/api/config')
    
    if (!response.ok) {
      const errorData = await response.json().catch(() => ({ detail: response.statusText }))
      throw new Error(errorData.detail || `HTTP error! status: ${response.status}`)
    }
    
    return response.json()
  },

  async updateConfig(data: any) {
    const response = await fetch('/api/config', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    })
    
    if (!response.ok) {
      const errorData = await response.json().catch(() => ({ detail: response.statusText }))
      throw new Error(errorData.detail || `HTTP error! status: ${response.status}`)
    }
    
    return response.json()
  },
}
