import React, { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Search, Filter, Calendar, Clock, CheckCircle, XCircle, AlertCircle, Play, Eye, Download, Trash2, ExternalLink } from 'lucide-react';
import { useStore } from '../stores/appStore';
import { apiClient } from '../lib/api';

interface TaskItem {
  id: string;
  title: string;
  status: string;
  type: string;
  createdAt: string;
  updatedAt: string;
  completedAt?: string;
  subtasksCount: number;
  messagesCount: number;
}

const STATUS_CONFIG: Record<string, { icon: any; color: string; bg: string; label: string }> = {
  pending: { icon: Clock, color: 'text-accent-orange', bg: 'bg-accent-orange/10', label: '待开始' },
  executing: { icon: Play, color: 'text-accent-blue', bg: 'bg-accent-blue/10', label: '执行中' },
  reviewing: { icon: Eye, color: 'text-accent-purple', bg: 'bg-accent-purple/10', label: '审核中' },
  completed: { icon: CheckCircle, color: 'text-accent-green', bg: 'bg-accent-green/10', label: '已完成' },
  failed: { icon: XCircle, color: 'text-accent-pink', bg: 'bg-accent-pink/10', label: '失败' },
};

const TYPE_EMOJIS: Record<string, string> = {
  report: '📑',
  contract: '📝',
  software: '💻',
  analysis: '📊',
  game: '🎮',
  custom: '⚙️',
};

export default function TaskListView() {
  const { tasks, setTasks, addToast } = useStore();
  const [filteredTasks, setFilteredTasks] = useState<TaskItem[]>([]);
  const [searchTerm, setSearchTerm] = useState('');
  const [statusFilter, setStatusFilter] = useState('all');
  const [sortBy, setSortBy] = useState('updatedAt');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadTasks();
  }, []);

  const loadTasks = async () => {
    try {
      setLoading(true);
      const response = await apiClient.getTasks();
      setTasks(response.tasks);
      setFilteredTasks(response.tasks.map(task => ({
        id: task.id,
        title: task.title,
        status: task.status,
        type: task.type,
        createdAt: task.created_at,
        updatedAt: task.updated_at,
        completedAt: task.completed_at,
        subtasksCount: task.subtasks_count,
        messagesCount: task.messages_count,
      })));
    } catch (error) {
      addToast({ type: 'error', message: '加载任务列表失败' });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    let filtered = tasks.map(task => ({
      id: task.id,
      title: task.title,
      status: task.status,
      type: task.type,
      createdAt: task.created_at,
      updatedAt: task.updated_at,
      completedAt: task.completed_at,
      subtasksCount: task.subtasks_count,
      messagesCount: task.messages_count,
    }));

    // Apply search filter
    if (searchTerm) {
      filtered = filtered.filter(task =>
        task.title.toLowerCase().includes(searchTerm.toLowerCase()) ||
        task.id.toLowerCase().includes(searchTerm.toLowerCase())
      );
    }

    // Apply status filter
    if (statusFilter !== 'all') {
      filtered = filtered.filter(task => task.status === statusFilter);
    }

    // Apply sort
    filtered.sort((a, b) => {
      if (sortBy === 'createdAt') {
        return new Date(b.createdAt).getTime() - new Date(a.createdAt).getTime();
      } else if (sortBy === 'updatedAt') {
        return new Date(b.updatedAt).getTime() - new Date(a.updatedAt).getTime();
      } else if (sortBy === 'title') {
        return a.title.localeCompare(b.title);
      }
      return 0;
    });

    setFilteredTasks(filtered);
  }, [tasks, searchTerm, statusFilter, sortBy]);

  const getStatusConfig = (status: string) => STATUS_CONFIG[status] || STATUS_CONFIG.pending;

  const formatDate = (dateStr: string) => {
    const date = new Date(dateStr);
    return date.toLocaleDateString('zh-CN', {
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    });
  };

  const handleDeleteTask = async (taskId: string) => {
    if (window.confirm('确定要删除这个任务吗？此操作不可撤销。')) {
      try {
        // In a real implementation, you would call the API to delete the task
        // await apiClient.deleteTask(taskId);
        setTasks(tasks.filter(t => t.id !== taskId));
        addToast({ type: 'success', message: '任务已删除' });
      } catch (error) {
        addToast({ type: 'error', message: '删除任务失败' });
      }
    }
  };

  const handleExportTask = async (taskId: string, format: string) => {
    try {
      const response = await apiClient.exportTask(taskId, format);
      
      // Create download link
      const content = typeof response.content === 'string' ? response.content : JSON.stringify(response.content);
      const blob = new Blob([content], { type: 'application/octet-stream' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = response.filename;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
      
      addToast({ type: 'success', message: `任务已导出为 ${format.toUpperCase()} 格式` });
    } catch (error) {
      addToast({ type: 'error', message: `导出失败: ${(error as Error).message}` });
    }
  };

  return (
    <div className="p-6">
      {/* Header */}
      <div className="flex items-center justify-between mb-6">
        <div>
          <h2 className="text-xl font-bold">📋 任务列表</h2>
          <p className="text-sm text-text-secondary mt-1">管理所有历史任务和当前任务</p>
        </div>
        <button
          onClick={loadTasks}
          className="flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium border border-border text-text-secondary hover:bg-bg-card hover:text-text-primary transition-all"
        >
          <Clock size={14} /> 刷新
        </button>
      </div>

      {/* Filters and Search */}
      <div className="bg-bg-card border border-border rounded-xl p-4 mb-6">
        <div className="flex flex-col lg:flex-row gap-4">
          <div className="flex-1 relative">
            <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-text-muted" />
            <input
              type="text"
              placeholder="搜索任务标题或ID..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="w-full pl-10 pr-4 py-2 bg-bg-primary border border-border rounded-lg text-sm text-text-primary placeholder-text-muted transition-all focus:border-accent-blue"
            />
          </div>
          
          <div className="flex gap-3">
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="px-3 py-2 bg-bg-primary border border-border rounded-lg text-sm text-text-primary appearance-none transition-all focus:border-accent-blue"
            >
              <option value="all">全部状态</option>
              <option value="pending">待开始</option>
              <option value="executing">执行中</option>
              <option value="reviewing">审核中</option>
              <option value="completed">已完成</option>
              <option value="failed">失败</option>
            </select>
            
            <select
              value={sortBy}
              onChange={(e) => setSortBy(e.target.value)}
              className="px-3 py-2 bg-bg-primary border border-border rounded-lg text-sm text-text-primary appearance-none transition-all focus:border-accent-blue"
            >
              <option value="updatedAt">最近更新</option>
              <option value="createdAt">创建时间</option>
              <option value="title">标题</option>
            </select>
          </div>
        </div>
      </div>

      {/* Loading State */}
      {loading && (
        <div className="flex items-center justify-center py-12">
          <div className="flex items-center gap-3">
            <div className="w-5 h-5 border-2 border-accent-blue border-t-transparent rounded-full animate-spin" />
            <span className="text-text-secondary">加载中...</span>
          </div>
        </div>
      )}

      {/* Empty State */}
      {!loading && filteredTasks.length === 0 && (
        <div className="text-center py-12">
          <div className="text-4xl mb-3">📋</div>
          <div className="text-lg font-semibold text-text-secondary">暂无任务</div>
          <div className="text-sm text-text-muted">创建新任务开始使用 Agent 团队</div>
        </div>
      )}

      {/* Task List */}
      <AnimatePresence>
        {!loading && filteredTasks.map((task, index) => {
          const StatusIcon = getStatusConfig(task.status).icon;
          const statusConfig = getStatusConfig(task.status);
          
          return (
            <motion.div
              key={task.id}
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -20 }}
              transition={{ delay: index * 0.05 }}
              className="bg-bg-card border border-border rounded-xl p-5 mb-3 hover:shadow-lg hover:border-accent-blue/30 transition-all"
            >
              <div className="flex items-start justify-between">
                <div className="flex-1">
                  <div className="flex items-center gap-3 mb-2">
                    <span className="text-lg">{TYPE_EMOJIS[task.type] || '⚙️'}</span>
                    <h3 className="font-semibold text-text-primary">{task.title}</h3>
                    <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium ${statusConfig.bg} ${statusConfig.color}`}>
                      <StatusIcon size={12} />
                      {statusConfig.label}
                    </span>
                    <span className="text-xs text-text-muted bg-bg-primary px-2 py-0.5 rounded-full">
                      {task.type === 'report' ? '报告' : task.type === 'contract' ? '合同' : task.type === 'software' ? '软件' : task.type === 'analysis' ? '分析' : task.type === 'game' ? '游戏' : '自定义'}
                    </span>
                  </div>
                  
                  <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
                    <div className="flex items-center gap-2 text-text-secondary">
                      <Calendar size={14} />
                      <span>创建于 {formatDate(task.createdAt)}</span>
                    </div>
                    <div className="flex items-center gap-2 text-text-secondary">
                      <Clock size={14} />
                      <span>更新于 {formatDate(task.updatedAt)}</span>
                    </div>
                    <div className="flex items-center gap-2 text-text-secondary">
                      <Play size={14} />
                      <span>{task.subtasksCount} 个子任务</span>
                    </div>
                    <div className="flex items-center gap-2 text-text-secondary">
                      <ExternalLink size={14} />
                      <span>{task.messagesCount} 条消息</span>
                    </div>
                  </div>
                </div>
                
                <div className="flex items-center gap-2 ml-4">
                  <button
                    onClick={() => handleExportTask(task.id, 'txt')}
                    className="p-2 rounded-lg border border-border text-text-secondary hover:bg-bg-elevated hover:text-text-primary transition-all"
                    title="导出为文本"
                  >
                    <Download size={14} />
                  </button>
                  <button
                    onClick={() => handleDeleteTask(task.id)}
                    className="p-2 rounded-lg border border-border text-text-secondary hover:bg-accent-pink/10 hover:text-accent-pink transition-all"
                    title="删除任务"
                  >
                    <Trash2 size={14} />
                  </button>
                </div>
              </div>
              
              {task.status === 'completed' && task.completedAt && (
                <div className="mt-3 pt-3 border-t border-border/50">
                  <div className="flex items-center gap-2 text-xs text-accent-green">
                    <CheckCircle size={12} />
                    <span>完成于 {formatDate(task.completedAt)}</span>
                  </div>
                </div>
              )}
            </motion.div>
          );
        })}
      </AnimatePresence>
    </div>
  );
}