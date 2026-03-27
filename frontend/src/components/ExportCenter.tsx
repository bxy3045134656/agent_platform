import React, { useState, useEffect } from 'react';
import { apiClient } from '../lib/api';
import { useStore } from '../stores/appStore';

interface ExportItem {
  id: string;
  task_id: string;
  title: string;
  date: string;
  size: string;
  format: string;
  status: string;
  download_url: string;
  result_preview: string;
  team_info?: {
    team_id?: string;
    collaboration_mode?: string;
    agent_count?: number;
  };
}

const ExportCenter: React.FC<{ isVisible: boolean }> = ({ isVisible }) => {
  const [exports, setExports] = useState<ExportItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  
  // 使用全局状态中的WebSocket连接
  const { ws } = useStore();

  useEffect(() => {
    if (isVisible) {
      fetchExports();
    }
  }, [isVisible]);

  // 监听WebSocket事件，当有新导出时刷新列表
  useEffect(() => {
    if (!ws || !isVisible) return;

    const handleWebSocketEvent = (event: MessageEvent) => {
      try {
        const data = JSON.parse(event.data);
        if (data.event === 'task_exported' && isVisible) {
          // 有新任务导出时，刷新导出列表
          fetchExports();
        }
      } catch (e) {
        console.error('Error parsing WebSocket event:', e);
      }
    };

    ws.addEventListener('message', handleWebSocketEvent);

    return () => {
      ws.removeEventListener('message', handleWebSocketEvent);
    };
  }, [ws, isVisible]);

  const fetchExports = async () => {
    try {
      setLoading(true);
      const response = await fetch('/api/export-center');
      const data = await response.json();
      
      if (response.ok) {
        setExports(data.exports || []);
      } else {
        setError(data.message || '获取导出记录失败');
      }
    } catch (err) {
      setError('网络错误，无法获取导出记录');
      console.error('Error fetching exports:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleDelete = async (exportId: string) => {
    if (!window.confirm('确定要删除这个导出记录吗？')) {
      return;
    }

    try {
      const response = await fetch(`/api/export-center/${exportId}`, {
        method: 'DELETE',
      });

      if (response.ok) {
        // 从本地状态中移除该导出项
        setExports(prev => prev.filter(item => item.id !== exportId));
      } else {
        alert('删除失败');
      }
    } catch (err) {
      console.error('Error deleting export:', err);
      alert('删除失败');
    }
  };

  const handleDownload = async (exportId: string, title: string, format: string) => {
    try {
      // 获取任务ID从导出项中
      const exportItem = exports.find(item => item.id === exportId);
      if (!exportItem) return;

      // 使用apiClient下载文件
      const blob = await apiClient.exportTask(exportItem.task_id, format);
      
      // 创建下载链接
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = `${title.replace('/', '-').replace(':', '-')}.${format}`;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      window.URL.revokeObjectURL(url);
    } catch (err) {
      console.error('Error downloading export:', err);
      alert('下载失败');
    }
  };

  if (!isVisible) {
    return null;
  }

  if (loading) {
    return (
      <div className="p-6 bg-white rounded-lg shadow-md min-h-[400px] flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-500 mx-auto mb-4"></div>
          <p className="text-gray-600">加载导出记录...</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="p-6 bg-white rounded-lg shadow-md min-h-[400px]">
        <h2 className="text-xl font-bold mb-4 text-red-600">错误</h2>
        <p className="text-gray-600">{error}</p>
        <button 
          onClick={fetchExports}
          className="mt-4 px-4 py-2 bg-blue-500 text-white rounded hover:bg-blue-600 transition-colors"
        >
          重试
        </button>
      </div>
    );
  }

  return (
    <div className="p-6 bg-white rounded-lg shadow-md">
      <div className="flex justify-between items-center mb-6">
        <h2 className="text-xl font-bold text-gray-800">导出中心</h2>
        <span className="bg-blue-100 text-blue-800 text-sm font-medium px-3 py-1 rounded-full">
          {exports.length} 个导出项
        </span>
      </div>

      {exports.length === 0 ? (
        <div className="text-center py-12">
          <div className="text-gray-400 mb-4">📁</div>
          <p className="text-gray-500">暂无导出记录</p>
          <p className="text-sm text-gray-400 mt-2">任务完成后会自动出现在这里</p>
        </div>
      ) : (
        <div className="space-y-4">
          {exports.map((item) => (
            <div 
              key={item.id} 
              className="border border-gray-200 rounded-lg p-4 hover:shadow-md transition-shadow"
            >
              <div className="flex justify-between items-start">
                <div className="flex-1 min-w-0">
                  <h3 className="font-semibold text-gray-800 truncate">{item.title}</h3>
                  <div className="flex items-center gap-4 mt-2 text-sm text-gray-500">
                    <span className="flex items-center">
                      <svg className="w-4 h-4 mr-1" fill="none" stroke="currentColor" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z"></path>
                      </svg>
                      {item.date}
                    </span>
                    <span className="flex items-center">
                      <svg className="w-4 h-4 mr-1" fill="none" stroke="currentColor" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-8l-4-4m0 0L8 8m4-4v12"></path>
                      </svg>
                      {item.size}
                    </span>
                    <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-green-100 text-green-800 capitalize">
                      {item.format}
                    </span>
                  </div>
                  {item.result_preview && (
                    <div className="mt-2 text-sm text-gray-600 line-clamp-2">
                      {item.result_preview}
                    </div>
                  )}
                  {item.team_info && (
                    <div className="mt-2 flex flex-wrap gap-2 text-xs text-gray-500">
                      {item.team_info.collaboration_mode && (
                        <span className="inline-flex items-center px-2 py-0.5 rounded-full bg-blue-100 text-blue-800">
                          {item.team_info.collaboration_mode}
                        </span>
                      )}
                      {item.team_info.agent_count !== undefined && (
                        <span className="inline-flex items-center px-2 py-0.5 rounded-full bg-purple-100 text-purple-800">
                          {item.team_info.agent_count} 个Agent
                        </span>
                      )}
                    </div>
                  )}
                </div>
                <div className="flex items-center gap-2 ml-4">
                  <select 
                    onChange={(e) => handleDownload(item.id, item.title, e.target.value)}
                    className="text-sm border border-gray-300 rounded px-2 py-1 focus:outline-none focus:ring-2 focus:ring-blue-500"
                    defaultValue={item.format}
                  >
                    <option value="txt">TXT</option>
                    <option value="json">JSON</option>
                    <option value="md">Markdown</option>
                  </select>
                  <button
                    onClick={() => handleDelete(item.id)}
                    className="text-red-500 hover:text-red-700 transition-colors p-1"
                    title="删除"
                  >
                    <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"></path>
                    </svg>
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

export default ExportCenter;