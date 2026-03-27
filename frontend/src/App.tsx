import { useState, useEffect } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import {
  Bot, LayoutDashboard, ListTodo, Users, BarChart3, Package, Palette,
  Settings, Plus, Zap, Send, Check, Clock, AlertCircle,
  MessageSquare, Building2, GitBranch, Eye, FileText, Code, Scale,
  BarChart, Sparkles, Gamepad2, RefreshCw, Download, X, Wifi, WifiOff,
  Play, Pause, Trash2, Edit2, Search, Filter
} from 'lucide-react'
import { useStore, Agent, AgentMessage, Task, SubTask } from './stores/appStore'
import { useWebSocket } from './hooks/useWebSocket'
import { apiClient } from './lib/api'
import TaskListView from './components/TaskListView'
import ApiConfig from './components/ApiConfig'
import TeamCard from './components/TeamCard'
import TeamCardFull from './components/TeamCardFull'
import ExportCenter from './components/ExportCenter'

// ===== TASK TEMPLATES =====
const TASK_TEMPLATES = [
  { key: 'report', icon: <FileText size={14} />, label: '写报告', desc: '帮我写一份关于 2024 年 AI 行业发展趋势的深度报告，包含市场规模分析、技术趋势、竞争格局和未来预测。需要图表和数据支撑。' },
  { key: 'contract', icon: <Scale size={14} />, label: '拟合同', desc: '帮我起草一份软件开发外包合同，甲方为 ABC 科技有限公司，乙方为 XYZ 工作室。项目内容为公司官网改版，工期 3 个月，总预算 50 万元。' },
  { key: 'software', icon: <Code size={14} />, label: '开发软件', desc: '帮我开发一个在线任务管理系统，功能包括：用户注册登录、任务 CRUD、团队协作、进度追踪、数据统计面板。前端用 React，后端用 Python。' },
  { key: 'analysis', icon: <BarChart size={14} />, label: '数据分析', desc: '帮我分析销售数据，识别销售趋势、季节性规律、TOP 产品和客户画像，给出 2025 年的销售策略建议。' },
  { key: 'game', icon: <Gamepad2 size={14} />, label: '做游戏', desc: '帮我做一个 2D 像素风的小游戏，玩家控制角色在迷宫中收集宝石，有计时器和排行榜。用 HTML5 Canvas 实现。' },
]

const STATUS_LABELS: Record<string, string> = {
  idle: '空闲',
  thinking: '思考中',
  working: '工作中',
  waiting: '等待中',
  done: '已完成',
  error: '异常',
  pending: '等待中',
  executing: '执行中',
  completed: '已完成',
  failed: '失败',
  reviewing: '审核中',
}

// ===== MAIN APP =====
export default function App() {
  useWebSocket()
  
  useEffect(() => {
    const handleStorageChange = () => {
      // 当localStorage中的导出数据发生变化时，可以触发一些UI更新
    }
    
    window.addEventListener('storage', handleStorageChange)
    return () => window.removeEventListener('storage', handleStorageChange)
  }, [])

  const {
    connected, agents, tasks, messages, toasts, activeView, activeNav, modalOpen,
    setActiveView, setActiveNav, setModalOpen, addToast, removeToast,
    setCurrentTask, setAgents, setMessages, setTasks,
  } = useStore()

  const [taskInput, setTaskInput] = useState('')
  const [taskType, setTaskType] = useState('report')
  const [deploying, setDeploying] = useState(false)
  const [currentTaskData, setCurrentTaskData] = useState<Task | null>(null)
  const [showApiConfig, setShowApiConfig] = useState(false)
  const [defaultModel, setDefaultModel] = useState('gpt-4o') // 默认值
  
  // 获取默认模型配置
  useEffect(() => {
    const fetchConfig = async () => {
      try {
        const config = await apiClient.getConfig()
        setDefaultModel(config.default_model || 'gpt-4o')
      } catch (error) {
        console.error('获取配置失败:', error)
      }
    }
    fetchConfig()
  }, [])

  // Poll for task updates
  useEffect(() => {
    if (currentTaskData?.id && !['completed', 'failed'].includes(currentTaskData.status)) {
      const interval = window.setInterval(async () => {
        try {
          const task = await apiClient.getTask(currentTaskData.id)
          setCurrentTaskData(task)
          if (task.messages) setMessages(task.messages)
          if (['completed', 'failed'].includes(task.status)) {
            clearInterval(interval)
            setDeploying(false)
          }
        } catch (e) { /* ignore */ }
      }, 2000)
      return () => clearInterval(interval)
    }
  }, [currentTaskData?.id, currentTaskData?.status])

  const handleDeploy = async () => {
    if (!taskInput.trim()) {
      addToast({ type: 'warning', message: '请先描述你的需求' })
      return
    }
    setDeploying(true)
    setMessages([])
    try {
      const res = await apiClient.createTask({
        title: taskInput.slice(0, 60),
        description: taskInput,
        task_type: taskType,
        collaboration_mode: 'hierarchical',
        model: defaultModel, // 使用从配置中获取的默认模型
      })
      addToast({ type: 'success', message: ' 任务已部署！Agent 团队开始协作' })

      // Start polling
      const fetchTask = async () => {
        try {
          const task = await apiClient.getTask(res.task_id)
          setCurrentTaskData(task)
          if (task.messages) setMessages(task.messages)
        } catch (e) { /* ignore */ }
      }
      setTimeout(fetchTask, 1000)
    } catch (e: any) {
      addToast({ type: 'error', message: `部署失败：${e.message}` })
      setDeploying(false)
    }
  }

  const fillTemplate = (key: string) => {
    const tpl = TASK_TEMPLATES.find(t => t.key === key)
    if (tpl) {
      setTaskInput(tpl.desc)
      setTaskType(key)
    }
  }

  // Stats calculation
  const totalTokens = agents.reduce((sum, a) => sum + (a.metrics?.tokens_total || 0), 0)
  const totalRequests = agents.reduce((sum, a) => sum + (a.metrics?.llm_requests || 0), 0)
  const totalCost = agents.reduce((sum, a) => sum + (a.metrics?.cost_usd || 0), 0)

  return (
    <div className="grid grid-cols-[220px_1fr_280px] grid-rows-[56px_1fr] h-screen relative z-10">
      {/* ===== TOP BAR ===== */}
      <header className="col-span-full flex items-center justify-between px-5 bg-bg-secondary/80 backdrop-blur-xl border-b border-border z-50">
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-accent-blue to-accent-purple flex items-center justify-center text-lg shadow-lg shadow-accent-blue/20">
            🤖
          </div>
          <span className="text-lg font-extrabold bg-gradient-to-r from-accent-blue to-accent-purple bg-clip-text text-transparent">
            AgentHub
          </span>
        </div>

        <div className="flex items-center gap-2 bg-bg-card border border-border rounded-full px-3.5 py-1.5">
          {connected ? (
            <Wifi size={13} className="text-accent-green" />
          ) : (
            <WifiOff size={13} className="text-accent-pink" />
          )}
          <span className="text-xs text-text-secondary">
            {connected ? `系统运行中 · ${agents.length} 个 Agent` : '连接中...'}
          </span>
        </div>

        <div className="flex items-center gap-2">
          <button onClick={() => setShowApiConfig(true)} className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-sm font-medium border border-border text-text-secondary hover:bg-bg-card hover:text-text-primary hover:border-accent-blue transition-all">
            <Settings size={13} /> 配置
          </button>
          <button onClick={() => setModalOpen(true)} className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-sm font-medium text-white bg-gradient-to-r from-accent-blue to-accent-purple shadow-lg shadow-accent-blue/20 hover:shadow-accent-blue/40 hover:-translate-y-0.5 transition-all">
            <Plus size={13} /> 新建团队
          </button>
        </div>
      </header>

      {/* ===== SIDEBAR ===== */}
      <aside className="bg-bg-secondary/60 backdrop-blur-xl border-r border-border p-3 overflow-y-auto flex flex-col gap-5 z-40 relative">
        <div>
          <h3 className="text-[10px] font-bold uppercase tracking-widest text-text-muted mb-2 px-2">导航</h3>
          {[
            { id: 'dashboard', icon: <LayoutDashboard size={15} />, label: '工作台' },
            { id: 'tasks', icon: <ListTodo size={15} />, label: '任务列表' },
            { id: 'agents', icon: <Users size={15} />, label: 'Agent 团队' },
            { id: 'monitor', icon: <BarChart3 size={15} />, label: '监控面板' },
            { id: 'export', icon: <Package size={15} />, label: '导出中心' },
            { id: 'customize', icon: <Palette size={15} />, label: '工位装扮' },
          ].map(item => (
            <button
              key={item.id}
              onClick={() => {
                setActiveNav(item.id);
                // 确保在导航切换时清除当前任务状态
                if (item.id !== 'dashboard') {
                  setCurrentTaskData(null);
                }
              }}
              className={`w-full flex items-center gap-2 px-2.5 py-2 rounded-lg cursor-pointer transition-all text-xs relative mb-1 text-left ${
                activeNav === item.id
                  ? 'bg-accent-blue/10 text-accent-blue'
                  : 'text-text-secondary hover:bg-bg-card hover:text-text-primary'
              }`}
            >
              {item.icon}
              {item.label}
            </button>
          ))}
        </div>

        <div>
          <h3 className="text-[10px] font-bold uppercase tracking-widest text-text-muted mb-2 px-2">我的团队</h3>
          <TeamCard icon="" name="报告撰写组" agents={3} gradient="from-accent-blue to-accent-purple" active />
          <TeamCard icon="💻" name="全栈开发组" agents={4} gradient="from-accent-green to-accent-cyan" />
          <TeamCard icon="⚖️" name="法务合同组" agents={2} gradient="from-accent-orange to-accent-yellow" />
        </div>

        <div>
          <h3 className="text-[10px] font-bold uppercase tracking-widest text-text-muted mb-2 px-2">快捷操作</h3>
          <div onClick={() => setModalOpen(true)} className="flex items-center gap-2 px-2.5 py-2 rounded-lg cursor-pointer text-xs text-text-secondary hover:bg-bg-card hover:text-text-primary transition-all">
            <Sparkles size={14} /> 一键搭建团队
          </div>
        </div>
      </aside>

      {/* ===== MAIN CONTENT ===== */}
      <main className="p-5 overflow-y-auto flex flex-col gap-4">
        <AnimatePresence mode="wait">
          {/* ===== DASHBOARD - 简洁工作台 ===== */}
          {activeNav === 'dashboard' && (
            <motion.div
              key="dashboard"
              initial={{ opacity: 0, x: -20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: 20 }}
              transition={{ duration: 0.2 }}
              className="flex flex-col gap-4"
            >
              {/* Page Header */}
              <div className="flex items-center justify-between">
                <div>
                  <h1 className="text-xl font-extrabold tracking-tight">工作台</h1>
                  <p className="text-xs text-text-secondary mt-0.5">输入需求，Agent 团队帮你完成</p>
                </div>
              </div>

              {/* Task Input - 简洁会话框 */}
              <div className="bg-bg-card border border-border rounded-2xl p-5 relative overflow-hidden">
                <div className="absolute top-0 left-0 right-0 h-[2px] bg-gradient-to-r from-accent-blue to-accent-purple" />

                <div className="flex items-center justify-between mb-3">
                  <h3 className="text-sm font-bold flex items-center gap-2"><Zap size={15} className="text-accent-yellow" /> 提交新任务</h3>
                  <div className="flex gap-1.5">
                    {TASK_TEMPLATES.map(tpl => (
                      <button
                        key={tpl.key}
                        onClick={() => fillTemplate(tpl.key)}
                        className={`px-2.5 py-1 rounded-full text-xs font-medium border transition-all ${
                          taskType === tpl.key
                            ? 'border-accent-blue text-accent-blue bg-accent-blue/10'
                            : 'border-border text-text-secondary bg-bg-elevated hover:border-accent-blue hover:text-accent-blue'
                        }`}
                      >
                        {tpl.label}
                      </button>
                    ))}
                  </div>
                </div>

                <textarea
                  value={taskInput}
                  onChange={e => setTaskInput(e.target.value)}
                  placeholder="描述你的需求... 例如：&#10;&#10;帮我写一份关于 2024 年 AI 行业发展趋势的深度报告"
                  className="w-full min-h-[120px] bg-bg-primary border border-border rounded-xl p-3.5 text-sm leading-relaxed text-text-primary placeholder:text-text-muted resize-y transition-all focus:border-accent-blue"
                />

                <div className="flex items-center justify-between mt-3">
                  <div className="flex gap-3">
                    <label className="flex items-center gap-1.5 text-xs text-text-secondary cursor-pointer">
                      <input type="checkbox" defaultChecked className="accent-accent-blue" /> 自动分配
                    </label>
                    <label className="flex items-center gap-1.5 text-xs text-text-secondary cursor-pointer">
                      <input type="checkbox" defaultChecked className="accent-accent-blue" /> 实时可视化
                    </label>
                  </div>
                  <button
                    onClick={handleDeploy}
                    disabled={deploying}
                    className="flex items-center gap-2 px-5 py-2 rounded-xl text-sm font-semibold text-white bg-gradient-to-r from-accent-blue to-accent-purple shadow-lg shadow-accent-blue/20 hover:shadow-accent-blue/40 hover:-translate-y-0.5 transition-all disabled:opacity-50 disabled:cursor-not-allowed"
                  >
                    {deploying ? (
                      <><RefreshCw size={14} className="animate-spin" /> 执行中...</>
                    ) : (
                      <><Zap size={14} /> 一键部署</>
                    )}
                  </button>
                </div>
              </div>

              {/* Current Task Status */}
              {currentTaskData && (
                <motion.div
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  className="bg-bg-card border border-border rounded-xl p-4"
                >
                  <div className="flex items-center justify-between mb-3">
                    <div className="flex items-center gap-2">
                      <div className={`w-2 h-2 rounded-full ${
                        currentTaskData.status === 'completed' ? 'bg-accent-green' :
                        currentTaskData.status === 'failed' ? 'bg-accent-pink' :
                        'bg-accent-blue animate-pulse'
                      }`} />
                      <span className="text-sm font-semibold">{currentTaskData.title}</span>
                    </div>
                    <span className={`text-xs px-2 py-0.5 rounded-full ${
                      currentTaskData.status === 'completed' ? 'bg-accent-green/15 text-accent-green' :
                      currentTaskData.status === 'failed' ? 'bg-accent-pink/15 text-accent-pink' :
                      'bg-accent-blue/15 text-accent-blue'
                    }`}>
                      {STATUS_LABELS[currentTaskData.status] || currentTaskData.status}
                    </span>
                  </div>
                  
                  {currentTaskData.subtasks && currentTaskData.subtasks.length > 0 && (
                    <div className="space-y-2">
                      {currentTaskData.subtasks.slice(0, 3).map((st, i) => (
                        <div key={i} className="flex items-center gap-2 text-xs">
                          <div className={`w-1.5 h-1.5 rounded-full ${
                            st.status === 'completed' ? 'bg-accent-green' :
                            st.status === 'executing' ? 'bg-accent-blue animate-pulse' :
                            'bg-text-muted'
                          }`} />
                          <span className={st.status === 'completed' ? 'text-text-secondary' : 'text-text-primary'}>
                            {st.title}
                          </span>
                        </div>
                      ))}
                    </div>
                  )}
                </motion.div>
              )}
            </motion.div>
          )}

          {/* ===== TASKS ===== */}
          {activeNav === 'tasks' && (
            <motion.div
              key="tasks"
              initial={{ opacity: 0, x: -20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: 20 }}
              transition={{ duration: 0.2 }}
            >
              <TaskListView />
            </motion.div>
          )}

          {/* ===== AGENTS ===== */}
          {activeNav === 'agents' && (
            <motion.div
              key="agents"
              initial={{ opacity: 0, x: -20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: 20 }}
              transition={{ duration: 0.2 }}
              className="flex flex-col gap-4"
            >
              <div className="flex items-center justify-between">
                <div>
                  <h1 className="text-xl font-extrabold">🤖 Agent 团队</h1>
                  <p className="text-sm text-text-secondary mt-0.5">管理你的智能 Agent 团队</p>
                </div>
                <button 
                  onClick={() => setModalOpen(true)}
                  className="flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium text-white bg-gradient-to-r from-accent-blue to-accent-purple shadow-lg shadow-accent-blue/20 hover:shadow-accent-blue/40 transition-all"
                >
                  <Plus size={14} /> 新建团队
                </button>
              </div>
              
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                <TeamCardFull icon="📑" name="报告撰写组" agents={3} gradient="from-accent-blue to-accent-purple" active />
                <TeamCardFull icon="💻" name="全栈开发组" agents={4} gradient="from-accent-green to-accent-cyan" />
                <TeamCardFull icon="⚖️" name="法务合同组" agents={2} gradient="from-accent-orange to-accent-yellow" />
                <TeamCardFull icon="📊" name="数据分析组" agents={3} gradient="from-accent-purple to-accent-pink" />
                <TeamCardFull icon="🎨" name="创意设计组" agents={2} gradient="from-accent-cyan to-accent-blue" />
                <TeamCardFull icon="📈" name="金融分析组" agents={4} gradient="from-accent-yellow to-accent-orange" />
              </div>
            </motion.div>
          )}

          {/* ===== MONITOR ===== */}
          {activeNav === 'monitor' && (
            <motion.div
              key="monitor"
              initial={{ opacity: 0, x: -20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: 20 }}
              transition={{ duration: 0.2 }}
              className="flex flex-col gap-4"
            >
              <div className="flex items-center justify-between">
                <div>
                  <h1 className="text-xl font-extrabold">📊 监控面板</h1>
                  <p className="text-sm text-text-secondary mt-0.5">实时监控 Agent 团队性能指标</p>
                </div>
                <div className="flex gap-2">
                  <button className="px-3 py-1.5 rounded-lg text-xs border border-border text-text-secondary hover:bg-bg-card transition-all">
                    今天
                  </button>
                  <button className="px-3 py-1.5 rounded-lg text-xs border border-border text-text-secondary hover:bg-bg-card transition-all">
                    本周
                  </button>
                  <button className="px-3 py-1.5 rounded-lg text-xs border border-border text-text-secondary hover:bg-bg-card transition-all">
                    本月
                  </button>
                </div>
              </div>
              
              <div className="grid grid-cols-1 lg:grid-cols-2 xl:grid-cols-4 gap-4">
                <StatCard label="总 Agent 数" value={agents.length || 12} color="text-accent-blue" change="↑ 2 个新增" up />
                <StatCard label="总 Token 消耗" value={totalTokens ? `${(totalTokens / 1000).toFixed(1)}K` : '0'} color="text-accent-purple" change={totalCost > 0 ? `$${totalCost.toFixed(4)}` : '暂无消耗'} />
                <StatCard label="总任务数" value={tasks.length || 24} color="text-accent-green" change="↑ 5 个新增" up />
                <StatCard label="总请求次数" value={totalRequests || 156} color="text-accent-orange" change="↑ 12 次新增" up />
              </div>
              
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                <div className="bg-bg-card border border-border rounded-xl p-4">
                  <h3 className="text-sm font-bold mb-3">Token 消耗趋势</h3>
                  <div className="h-48 flex items-center justify-center text-text-muted text-sm">
                    📈 图表占位符 - 显示 Token 消耗趋势
                  </div>
                </div>
                <div className="bg-bg-card border border-border rounded-xl p-4">
                  <h3 className="text-sm font-bold mb-3">Agent 性能排名</h3>
                  <div className="h-48 flex items-center justify-center text-text-muted text-sm">
                    🏆 图表占位符 - 显示 Agent 性能排名
                  </div>
                </div>
              </div>
            </motion.div>
          )}

          {/* ===== EXPORT ===== */}
          {activeNav === 'export' && (
            <motion.div
              key="export"
              initial={{ opacity: 0, x: -20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: 20 }}
              transition={{ duration: 0.2 }}
              className="flex flex-col gap-4"
            >
              <ExportCenter isVisible={true} />
            </motion.div>
          )}

          {/* ===== CUSTOMIZE ===== */}
          {activeNav === 'customize' && (
            <motion.div
              key="customize"
              initial={{ opacity: 0, x: -20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: 20 }}
              transition={{ duration: 0.2 }}
              className="flex flex-col gap-4"
            >
              <div className="flex items-center justify-between">
                <div>
                  <h1 className="text-xl font-extrabold">🎨 工位装扮</h1>
                  <p className="text-sm text-text-secondary mt-0.5">个性化你的 Agent 工作环境</p>
                </div>
                <button className="px-3 py-1.5 rounded-lg text-xs font-medium border border-border text-text-secondary hover:bg-bg-card hover:text-text-primary transition-all">
                  重置为默认
                </button>
              </div>
              
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                <div className="bg-bg-card border border-border rounded-xl p-4">
                  <h3 className="text-sm font-bold mb-3">主题颜色</h3>
                  <div className="grid grid-cols-3 gap-2">
                    {[
                      { name: '蓝色科技', colors: ['#4a6aff', '#8a4aff'], bg: 'bg-gradient-to-br from-blue-500 to-purple-600' },
                      { name: '绿色清新', colors: ['#4aff8a', '#4af0ff'], bg: 'bg-gradient-to-br from-green-500 to-cyan-500' },
                      { name: '橙色活力', colors: ['#ff8a4a', '#ff4a8a'], bg: 'bg-gradient-to-br from-orange-500 to-pink-500' },
                      { name: '紫色优雅', colors: ['#8a4aff', '#4a6aff'], bg: 'bg-gradient-to-br from-purple-500 to-blue-500' },
                      { name: '青色海洋', colors: ['#4af0ff', '#4a6aff'], bg: 'bg-gradient-to-br from-cyan-500 to-blue-500' },
                      { name: '黄色温暖', colors: ['#ffd74a', '#ff8a4a'], bg: 'bg-gradient-to-br from-yellow-500 to-orange-500' },
                    ].map((theme, i) => (
                      <div 
                        key={i}
                        className="p-2.5 rounded-lg border border-border cursor-pointer hover:border-accent-blue transition-all"
                      >
                        <div className={`w-full h-7 rounded ${theme.bg} mb-2`}></div>
                        <div className="text-xs text-center">{theme.name}</div>
                      </div>
                    ))}
                  </div>
                </div>
                
                <div className="bg-bg-card border border-border rounded-xl p-4">
                  <h3 className="text-sm font-bold mb-3">背景样式</h3>
                  <div className="space-y-2">
                    {[
                      { name: '纯色背景', preview: 'bg-bg-primary' },
                      { name: '渐变背景', preview: 'bg-gradient-to-br from-bg-primary to-bg-secondary' },
                      { name: '网格背景', preview: 'bg-grid-pattern' },
                      { name: '波浪背景', preview: 'bg-wave-pattern' },
                    ].map((style, i) => (
                      <div 
                        key={i}
                        className="flex items-center gap-2.5 p-2.5 rounded-lg border border-border cursor-pointer hover:border-accent-blue transition-all"
                      >
                        <div className={`w-10 h-7 rounded ${style.preview} border border-border`}></div>
                        <span className="text-sm">{style.name}</span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            </motion.div>
          )}
        </AnimatePresence>
      </main>

      {/* ===== RIGHT PANEL ===== */}
      <aside className="bg-bg-secondary/60 backdrop-blur-xl border-l border-border p-3 overflow-y-auto flex flex-col gap-4">
        <ProgressPanel task={currentTaskData} />
        <TokenPanel agents={agents} />
        <CommFlowPanel messages={messages} agents={agents} />
        <ExportPanel task={currentTaskData} />
      </aside>

      {/* ===== MODALS ===== */}
      <AgentModal open={modalOpen} onClose={() => setModalOpen(false)} />
      <ApiConfig isOpen={showApiConfig} onClose={() => setShowApiConfig(false)} />

      {/* ===== TOASTS ===== */}
      <div className="fixed bottom-4 right-4 z-[2000] flex flex-col gap-2">
        <AnimatePresence>
          {toasts.map(toast => (
            <motion.div
              key={toast.id}
              initial={{ opacity: 0, x: 100 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: 100 }}
              className={`bg-bg-elevated border border-border rounded-xl px-4 py-2.5 text-xs flex items-center gap-2.5 shadow-2xl min-w-[260px] ${
                toast.type === 'success' ? 'border-l-[3px] border-l-accent-green' :
                toast.type === 'error' ? 'border-l-[3px] border-l-accent-pink' :
                toast.type === 'warning' ? 'border-l-[3px] border-l-accent-orange' :
                'border-l-[3px] border-l-accent-blue'
              }`}
              onClick={() => removeToast(toast.id)}
            >
              <span>{toast.type === 'success' ? '✅' : toast.type === 'error' ? '❌' : toast.type === 'warning' ? '⚠️' : 'ℹ️'}</span>
              <span>{toast.message}</span>
            </motion.div>
          ))}
        </AnimatePresence>
      </div>
    </div>
  )
}

// ===== COMPONENTS =====

function StatCard({ label, value, color, change, up }: { label: string; value: any; color: string; change: string; up?: boolean }) {
  return (
    <div className="bg-bg-card border border-border rounded-xl p-3.5 hover:border-accent-blue hover:-translate-y-0.5 hover:shadow-lg hover:shadow-accent-blue/10 transition-all">
      <div className="text-[10px] font-semibold uppercase tracking-wider text-text-muted mb-1.5">{label}</div>
      <div className={`text-2xl font-extrabold tracking-tight ${color}`}>{value}</div>
      <div className={`text-[10px] mt-1 flex items-center gap-0.5 ${up ? 'text-accent-green' : 'text-text-muted'}`}>
        {change}
      </div>
    </div>
  )
}


function ProgressPanel({ task }: { task: Task | null }) {
  const steps = task?.subtasks?.length ? [
    { label: '需求分析', status: 'done' },
    { label: '任务拆解', status: task.subtasks.length > 0 ? 'done' : 'active' },
    ...task.subtasks.map(st => ({
      label: st.title,
      status: st.status === 'completed' ? 'done' : st.status === 'executing' ? 'active' : 'pending',
    })),
    { label: '审核整合', status: task.status === 'reviewing' ? 'active' : task.status === 'completed' ? 'done' : 'pending' },
    { label: '导出交付', status: task.status === 'completed' ? 'done' : 'pending' },
  ] : [
    { label: '需求分析', status: 'pending' },
    { label: '任务拆解', status: 'pending' },
    { label: '执行协作', status: 'pending' },
    { label: '审核整合', status: 'pending' },
    { label: '导出交付', status: 'pending' },
  ]

  return (
    <div className="bg-bg-card border border-border rounded-xl overflow-hidden">
      <div className="flex items-center justify-between px-3 py-2.5 border-b border-border">
        <h3 className="text-xs font-bold">📊 任务进度</h3>
        <span className="text-[9px] px-1.5 py-0.5 rounded-full bg-accent-blue/15 text-accent-blue font-semibold">
          {task ? STATUS_LABELS[task.status] || task.status : '待开始'}
        </span>
      </div>
      <div className="p-3">
        {steps.map((step, i) => (
          <div key={i} className="flex items-center gap-2 py-1">
            <div className={`w-2 h-2 rounded-full flex-shrink-0 ${
              step.status === 'done' ? 'bg-accent-green' :
              step.status === 'active' ? 'bg-accent-blue animate-pulse' :
              'bg-text-muted'
            }`} />
            <span className={`text-xs ${
              step.status === 'done' ? 'text-text-secondary' :
              step.status === 'active' ? 'text-text-primary font-semibold' :
              'text-text-muted'
            }`}>
              {step.label}
            </span>
          </div>
        ))}
      </div>
    </div>
  )
}

function TokenPanel({ agents }: { agents: Agent[] }) {
  const displayAgents = agents.length > 0 ? agents : [
    { id: '1', name: 'Leader Alpha', avatar: '👨‍💼', metrics: { tokens_total: 18400, llm_requests: 23 } } as Agent,
    { id: '2', name: 'Writer Beta', avatar: '✍️', metrics: { tokens_total: 42100, llm_requests: 45 } } as Agent,
    { id: '3', name: 'Researcher Gamma', avatar: '🔍', metrics: { tokens_total: 28700, llm_requests: 31 } } as Agent,
  ]

  const maxTokens = Math.max(...displayAgents.map(a => a.metrics?.tokens_total || 0), 1)

  return (
    <div className="bg-bg-card border border-border rounded-xl overflow-hidden">
      <div className="flex items-center justify-between px-3 py-2.5 border-b border-border">
        <h3 className="text-xs font-bold">⚡ Token 消耗</h3>
        <span className="text-[9px] px-1.5 py-0.5 rounded-full bg-accent-purple/15 text-accent-purple font-semibold">本任务</span>
      </div>
      <div className="p-3">
        {displayAgents.map(agent => {
          const tokens = agent.metrics?.tokens_total || 0
          const pct = (tokens / maxTokens) * 100
          return (
            <div key={agent.id} className="mb-2 last:mb-0">
              <div className="flex justify-between text-[10px] mb-0.5">
                <span className="text-text-secondary">{agent.avatar} {agent.name}</span>
                <span className="font-mono font-semibold">{tokens.toLocaleString()}</span>
              </div>
              <div className="h-1 bg-bg-primary rounded-full overflow-hidden">
                <motion.div
                  initial={{ width: 0 }}
                  animate={{ width: `${pct}%` }}
                  transition={{ duration: 0.5 }}
                  className="h-full rounded-full bg-gradient-to-r from-accent-blue to-accent-purple"
                />
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}

function CommFlowPanel({ messages, agents }: { messages: AgentMessage[]; agents: Agent[] }) {
  const flows: Record<string, number> = {}
  messages.forEach(m => {
    const key = `${m.from_agent}→${m.to_agent}`
    flows[key] = (flows[key] || 0) + 1
  })

  const agentMap = Object.fromEntries(agents.map(a => [a.id, a]))

  const displayFlows: [string, number][] = Object.keys(flows).length > 0
    ? Object.entries(flows).slice(0, 6) as [string, number][]
    : [['1→2', 5], ['1→3', 3], ['3→2', 3], ['2→1', 1]]

  return (
    <div className="bg-bg-card border border-border rounded-xl overflow-hidden">
      <div className="flex items-center justify-between px-3 py-2.5 border-b border-border">
        <h3 className="text-xs font-bold">🔗 通讯流量</h3>
        <span className="text-[9px] px-1.5 py-0.5 rounded-full bg-accent-cyan/15 text-accent-cyan font-semibold">
          {messages.length || 12} 条
        </span>
      </div>
      <div className="p-3">
        {displayFlows.map(([rawKey, count]) => {
          const key = String(rawKey)
          const [fromId, toId] = key.split('→')
          const from = agentMap[fromId] || { name: fromId, color: '#4a6aff' }
          const to = agentMap[toId] || { name: toId === 'all' ? '全体' : toId, color: '#4af0ff' }
          return (
            <div key={key} className="flex items-center gap-1.5 py-1.5 text-xs border-b border-border/30 last:border-0">
              <span className="font-semibold truncate" style={{ color: from.color }}>{from.name}</span>
              <span className="text-accent-cyan font-bold shrink-0">→</span>
              <span className="font-semibold truncate" style={{ color: to.color }}>{to.name}</span>
              <span className="ml-auto font-mono text-text-muted shrink-0">×{count}</span>
            </div>
          )
        })}
      </div>
    </div>
  )
}

function ExportPanel({ task }: { task: Task | null }) {
  return (
    <div className="bg-bg-card border border-border rounded-xl overflow-hidden">
      <div className="flex items-center justify-between px-3 py-2.5 border-b border-border">
        <h3 className="text-xs font-bold">📦 导出预览</h3>
      </div>
      <div className="p-3">
        <div className="bg-bg-primary rounded-lg p-2.5 border border-border">
          <div className="flex items-center gap-2 mb-2">
            <span className="text-lg">📄</span>
            <div className="min-w-0">
              <div className="text-xs font-semibold truncate">{task?.title || '等待任务开始'}</div>
              <div className="text-[10px] text-text-muted">
                {task?.result ? `${task.result.length} 字` : '任务完成后可导出'}
              </div>
            </div>
          </div>
          <div className="flex gap-1.5 mt-2">
            <button className="flex-1 px-2 py-1 rounded text-[10px] font-medium border border-border text-text-secondary hover:bg-bg-card hover:text-text-primary transition-all">
              Word
            </button>
            <button className="flex-1 px-2 py-1 rounded text-[10px] font-medium border border-border text-text-secondary hover:bg-bg-card hover:text-text-primary transition-all">
              PDF
            </button>
            <button className="flex-1 px-2 py-1 rounded text-[10px] font-medium border border-border text-text-secondary hover:bg-bg-card hover:text-text-primary transition-all">
              HTML
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}

function ExportItem({ title, date, size, format, status }: { title: string; date: string; size: string; format: string; status: string }) {
  return (
    <div className="bg-bg-card border border-border rounded-xl p-3.5 hover:border-accent-blue hover:shadow-lg hover:shadow-accent-blue/10 transition-all">
      <div className="flex items-start justify-between mb-2.5">
        <div className="flex items-start gap-2.5">
          <div className="w-8 h-8 rounded-lg bg-accent-blue/10 flex items-center justify-center text-accent-blue shrink-0">
            📄
          </div>
          <div className="min-w-0">
            <h4 className="font-semibold text-xs mb-0.5 line-clamp-2">{title}</h4>
            <div className="text-[10px] text-text-secondary">{size} · {format}</div>
          </div>
        </div>
        <div className={`px-1.5 py-0.5 rounded-full text-[9px] font-medium shrink-0 ${
          status === 'completed' 
            ? 'bg-accent-green/15 text-accent-green' 
            : 'bg-accent-orange/15 text-accent-orange'
        }`}>
          {status === 'completed' ? '已完成' : '处理中'}
        </div>
      </div>
      <div className="flex items-center justify-between">
        <div className="text-[10px] text-text-muted">{date}</div>
        <div className="flex gap-1.5">
          <button className="w-7 h-7 rounded-lg border border-border flex items-center justify-center hover:bg-bg-card hover:border-accent-blue transition-all">
            <Download size={11} />
          </button>
          <button className="w-7 h-7 rounded-lg border border-border flex items-center justify-center hover:bg-bg-card hover:border-accent-blue transition-all">
            <Send size={11} />
          </button>
        </div>
      </div>
    </div>
  )
}

function AgentModal({ open, onClose }: { open: boolean; onClose: () => void }) {
  const [selectedPersonality, setSelectedPersonality] = useState<string[]>(['严谨专业'])

  const personalities = ['🎯 严谨专业', ' 创意发散', '🤝 协作友好', '⚡ 高效直接', ' 深度分析', '🎨 灵活变通']

  if (!open) return null

  return (
    <div className="fixed inset-0 bg-black/60 backdrop-blur-sm z-[1000] flex items-center justify-center" onClick={onClose}>
      <motion.div
        initial={{ opacity: 0, scale: 0.95 }}
        animate={{ opacity: 1, scale: 1 }}
        onClick={e => e.stopPropagation()}
        className="bg-bg-secondary border border-border rounded-2xl w-[520px] max-h-[80vh] overflow-y-auto shadow-2xl"
      >
        <div className="flex items-center justify-between px-5 py-4 border-b border-border">
          <h2 className="text-base font-bold">⚙️ 配置 Agent 团队</h2>
          <button onClick={onClose} className="w-7 h-7 rounded-lg bg-bg-card border border-border text-text-secondary flex items-center justify-center hover:bg-bg-elevated hover:text-text-primary transition-all">
            <X size={14} />
          </button>
        </div>

        <div className="p-5 space-y-4">
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-text-secondary mb-1.5">团队名称</label>
            <input type="text" defaultValue="报告撰写组" className="w-full px-3 py-2 bg-bg-primary border border-border rounded-lg text-sm text-text-primary transition-all focus:border-accent-blue" />
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-text-secondary mb-1.5">行业场景</label>
            <select className="w-full px-3 py-2 bg-bg-primary border border-border rounded-lg text-sm text-text-primary appearance-none">
              <option>📑 通用报告</option>
              <option>💻 软件开发</option>
              <option>⚖️ 法务合同</option>
              <option>📊 数据分析</option>
              <option>🎨 创意设计</option>
              <option>📈 金融分析</option>
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-text-secondary mb-1.5">团队规模</label>
            <select className="w-full px-3 py-2 bg-bg-primary border border-border rounded-lg text-sm text-text-primary appearance-none">
              <option>3 agents（精简版：领导 + 执行 + 审核）</option>
              <option>4 agents（标准版：领导 + 2 执行 + 审核）</option>
              <option>5 agents（增强版：领导 + 3 执行 + 审核）</option>
              <option>自定义...</option>
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-text-secondary mb-1.5">Agent 性格预设</label>
            <div className="grid grid-cols-2 gap-1.5">
              {personalities.map(p => (
                <button
                  key={p}
                  onClick={() => setSelectedPersonality(prev => prev.includes(p) ? prev.filter(x => x !== p) : [...prev, p])}
                  className={`px-2.5 py-1.5 rounded-lg text-xs border transition-all text-center ${
                    selectedPersonality.includes(p)
                      ? 'border-accent-purple bg-accent-purple/10 text-accent-purple'
                      : 'border-border bg-bg-primary text-text-secondary hover:border-accent-purple'
                  }`}
                >
                  {p}
                </button>
              ))}
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-text-secondary mb-1.5">底层模型</label>
            <select className="w-full px-3 py-2 bg-bg-primary border border-border rounded-lg text-sm text-text-primary appearance-none">
              <option>GPT-4o（推荐，能力均衡）</option>
              <option>Claude 3.5 Sonnet（长文本优秀）</option>
              <option>Gemini 2.0 Pro（多模态强）</option>
              <option>DeepSeek V3（高性价比）</option>
              <option>Qwen 2.5 Max（中文优秀）</option>
              <option>自定义模型 API</option>
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-text-secondary mb-1.5">协作模式</label>
            <select className="w-full px-3 py-2 bg-bg-primary border border-border rounded-lg text-sm text-text-primary appearance-none">
              <option>层级式（Leader 分配任务）</option>
              <option>民主式（Agent 投票决策）</option>
              <option>流水线式（顺序执行）</option>
              <option>竞争式（多方案择优）</option>
            </select>
          </div>
        </div>

        <div className="flex justify-end gap-2 px-5 py-3 border-t border-border">
          <button onClick={onClose} className="px-3.5 py-1.5 rounded-lg text-sm font-medium border border-border text-text-secondary hover:bg-bg-card hover:text-text-primary transition-all">
            取消
          </button>
          <button onClick={onClose} className="px-4 py-1.5 rounded-lg text-sm font-semibold text-white bg-gradient-to-r from-accent-blue to-accent-purple shadow-lg shadow-accent-blue/20 hover:shadow-accent-blue/40 transition-all">
            ✨ 保存配置
          </button>
        </div>
      </motion.div>
    </div>
  )
}