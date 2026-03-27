import { useEffect, useRef, useCallback } from 'react'
import { useStore } from '../stores/appStore'

export function useWebSocket() {
  const wsRef = useRef<WebSocket | null>(null)
  const reconnectRef = useRef<number>(0)

  const { setWs, setConnected, setAgents, updateAgent, addMessage, setCurrentTask, addToast, setTasks } = useStore()

  const connect = useCallback(() => {
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
    const wsUrl = `${protocol}//${window.location.host}/ws`

    const ws = new WebSocket(wsUrl)

    ws.onopen = () => {
      console.log('🔌 WebSocket connected')
      setConnected(true)
      setWs(ws)
      reconnectRef.current = 0
    }

    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data)
        handleEvent(data)
      } catch (e) {
        console.error('WS parse error:', e)
      }
    }

    ws.onclose = () => {
      console.log('🔌 WebSocket disconnected')
      setConnected(false)
      setWs(null)

      // Reconnect with backoff
      const delay = Math.min(1000 * Math.pow(2, reconnectRef.current), 10000)
      reconnectRef.current++
      setTimeout(connect, delay)
    }

    ws.onerror = (err) => {
      console.error('WebSocket error:', err)
    }

    wsRef.current = ws
  }, [])

  const handleEvent = useCallback((payload: { event: string; data: any }) => {
    const { event, data } = payload

    switch (event) {
      case 'connected':
        if (data.agents) setAgents(data.agents)
        if (data.tasks) setTasks(data.tasks)
        break

      case 'team_created':
        if (data.agents) setAgents(data.agents)
        addToast({ type: 'success', message: `团队 "${data.team_name}" 已组建！` })
        break

      case 'agent_message':
        if (data.message) addMessage(data.message)
        break

      case 'agent_update':
        if (data.agent) updateAgent(data.agent.id, data.agent)
        break

      case 'agents_update':
        if (data.agents) setAgents(data.agents)
        break

      case 'task_status':
        addToast({ type: 'info', message: data.message })
        break

      case 'task_decomposed':
        addToast({ type: 'success', message: '✂️ 任务拆解完成，开始执行！' })
        break

      case 'subtask_started':
        // Update agent status
        break

      case 'subtask_completed':
        addToast({ type: 'success', message: `✅ 子任务完成: ${data.subtask?.title}` })
        break

      case 'task_completed':
        addToast({ type: 'success', message: '🎉 全部任务完成！' })
        // Fetch full task
        if (data.task_id) {
          fetch(`/api/tasks/${data.task_id}`)
            .then(r => r.json())
            .then(task => setCurrentTask(task))
            .catch(console.error)
        }
        break

      case 'task_failed':
        addToast({ type: 'error', message: data.message || '任务执行失败' })
        break

      case 'task_reviewed':
        addToast({ type: 'info', message: '🔍 Leader 已完成审核' })
        break

      case 'task_exported':
        addToast({ type: 'success', message: '📦 任务已导出到导出中心！' })
        break

      case 'export_center_updated':
        // 当导出中心有更新时，可以触发刷新
        break

      default:
        console.log('Unknown event:', event, data)
    }
  }, [])

  useEffect(() => {
    connect()

    // Heartbeat
    const interval = setInterval(() => {
      if (wsRef.current?.readyState === WebSocket.OPEN) {
        wsRef.current.send(JSON.stringify({ type: 'ping' }))
      }
    }, 30000)

    return () => {
      clearInterval(interval)
      wsRef.current?.close()
    }
  }, [connect])
}
