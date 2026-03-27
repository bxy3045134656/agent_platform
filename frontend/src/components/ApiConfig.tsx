import React, { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { Settings, Save, Key, Server, Globe, Shield, AlertCircle, CheckCircle, Search, Loader2 } from 'lucide-react';

interface ApiConfigProps {
  isOpen: boolean;
  onClose: () => void;
}

interface ApiConfigForm {
  openaiApiKey: string;
  anthropicApiKey: string;
  defaultModel: string;
  databaseUrl: string;
  redisUrl: string;
  maxAgentsPerTeam: number;
  agentMaxTokens: number;
  agentTemperature: number;
  customOpenaiBaseUrl: string;
}

const MODEL_OPTIONS = [
  'gpt-4o',
  'gpt-4o-mini',
  'claude-3-5-sonnet',
  'claude-3-opus',
  'gemini-2.0-pro',
  'gemini-1.5-pro',
  'deepseek-chat',
  'qwen-max',
  'qwen-plus',
];

interface AvailableModel {
  name: string;
  provider: string;
  status: string;
}

export default function ApiConfig({ isOpen, onClose }: ApiConfigProps) {
  const [formData, setFormData] = useState<ApiConfigForm>({
    openaiApiKey: '',
    anthropicApiKey: '',
    defaultModel: 'gpt-4o',
    databaseUrl: 'sqlite+aiosqlite:///./agenthub.db',
    redisUrl: 'redis://localhost:6379/0',
    maxAgentsPerTeam: 8,
    agentMaxTokens: 4096,
    agentTemperature: 0.7,
    customOpenaiBaseUrl: '',
  });

  const [isSaving, setIsSaving] = useState(false);
  const [saveStatus, setSaveStatus] = useState<'idle' | 'success' | 'error'>('idle');
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [availableModels, setAvailableModels] = useState<AvailableModel[]>([]);
  const [isSearching, setIsSearching] = useState(false);
  const [searchStatus, setSearchStatus] = useState<string>('');

  // 搜索可用模型
  const searchAvailableModels = async () => {
    if (!formData.openaiApiKey && !formData.anthropicApiKey) {
      setSearchStatus('请先配置至少一个API密钥');
      return;
    }

    setIsSearching(true);
    setAvailableModels([]);
    setSearchStatus('正在搜索可用模型...');

    try {
      const response = await fetch('/api/list-models', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          openai_api_key: formData.openaiApiKey,
          anthropic_api_key: formData.anthropicApiKey,
          custom_openai_base_url: formData.customOpenaiBaseUrl,
        }),
      });

      if (response.ok) {
        const result = await response.json();
        setAvailableModels(result.models || []);
        setSearchStatus(`找到 ${result.models?.length || 0} 个可用模型`);
      } else {
        const errorResult = await response.json();
        setSearchStatus(`搜索失败: ${errorResult.message || '未知错误'}`);
      }
    } catch (error) {
      console.error('Error searching models:', error);
      setSearchStatus(`搜索失败: ${(error as Error).message}`);
    } finally {
      setIsSearching(false);
    }
  };

  // 选择模型
  const handleSelectAvailableModel = (model: AvailableModel) => {
    setFormData(prev => ({ ...prev, defaultModel: model.name }));
    setSearchStatus(`已选择模型: ${model.name} (${model.provider})`);
  };
  useEffect(() => {
    if (isOpen) {
      loadConfig();
    }
  }, [isOpen]);

  const loadConfig = async () => {
    try {
      const response = await fetch('/api/config');
      if (response.ok) {
        const config = await response.json();
        setFormData({
          openaiApiKey: config.openai_api_key || '',
          anthropicApiKey: config.anthropic_api_key || '',
          defaultModel: config.default_model || 'gpt-4o',
          databaseUrl: config.database_url || 'sqlite+aiosqlite:///./agenthub.db',
          redisUrl: config.redis_url || 'redis://localhost:6379/0',
          maxAgentsPerTeam: config.max_agents_per_team || 8,
          agentMaxTokens: config.agent_max_tokens || 4096,
          agentTemperature: config.agent_temperature || 0.7,
          customOpenaiBaseUrl: config.custom_openai_base_url || '',
        });
      }
    } catch (error) {
      console.error('Failed to load config:', error);
    }
  };

  const validateForm = () => {
    const newErrors: Record<string, string> = {};
    
    if (!formData.openaiApiKey && !formData.anthropicApiKey) {
      newErrors.apiKeys = '至少需要配置一个API密钥';
    }
    
    if (formData.maxAgentsPerTeam <= 0 || formData.maxAgentsPerTeam > 20) {
      newErrors.maxAgentsPerTeam = '团队最大Agent数量应在1-20之间';
    }
    
    if (formData.agentMaxTokens <= 0 || formData.agentMaxTokens > 100000) {
      newErrors.agentMaxTokens = '最大Token数应在1-100000之间';
    }
    
    if (formData.agentTemperature < 0 || formData.agentTemperature > 2) {
      newErrors.agentTemperature = '温度应在0-2之间';
    }

    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };

  const handleSave = async () => {
    if (!validateForm()) return;

    setIsSaving(true);
    setSaveStatus('idle');

    try {
      const response = await fetch('/api/config', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          openai_api_key: formData.openaiApiKey,
          anthropic_api_key: formData.anthropicApiKey,
          default_model: formData.defaultModel,
          database_url: formData.databaseUrl,
          redis_url: formData.redisUrl,
          max_agents_per_team: formData.maxAgentsPerTeam,
          agent_max_tokens: formData.agentMaxTokens,
          agent_temperature: formData.agentTemperature,
          custom_openai_base_url: formData.customOpenaiBaseUrl,
        }),
      });

      if (response.ok) {
        const result = await response.json();
        console.log('Config saved successfully:', result);
        setSaveStatus('success');
        setTimeout(() => {
          setSaveStatus('idle');
          onClose();
        }, 2000);
      } else {
        const errorResult = await response.json();
        console.error('Save failed:', errorResult);
        setSaveStatus('error');
        setTimeout(() => setSaveStatus('idle'), 3000);
      }
    } catch (error) {
      console.error('Save error:', error);
      setSaveStatus('error');
      setTimeout(() => setSaveStatus('idle'), 3000);
    } finally {
      setIsSaving(false);
    }
  };

  const handleSelectModel = (modelName: string) => {
    setFormData(prev => ({ ...prev, defaultModel: modelName }));
  };

  const handleChange = (field: keyof ApiConfigForm, value: any) => {
    setFormData(prev => ({ ...prev, [field]: value }));
    if (errors[field]) {
      setErrors(prev => {
        const newErrors = { ...prev };
        delete newErrors[field];
        return newErrors;
      });
    }
  };

  if (!isOpen) return null;

  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
      className="fixed inset-0 bg-black/60 backdrop-blur-sm z-[1000] flex items-center justify-center p-4"
      onClick={onClose}
    >
      <motion.div
        initial={{ opacity: 0, scale: 0.95 }}
        animate={{ opacity: 1, scale: 1 }}
        exit={{ opacity: 0, scale: 0.95 }}
        onClick={(e) => e.stopPropagation()}
        className="bg-bg-secondary border border-border rounded-2xl w-full max-w-2xl max-h-[90vh] overflow-y-auto shadow-2xl"
      >
        <div className="flex items-center justify-between px-6 py-5 border-b border-border">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-lg bg-accent-blue/10 flex items-center justify-center">
              <Settings size={20} className="text-accent-blue" />
            </div>
            <div>
              <h2 className="text-lg font-bold">⚙️ API 配置</h2>
              <p className="text-xs text-text-secondary">配置 Agent 平台的核心参数</p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="w-8 h-8 rounded-lg bg-bg-card border border-border text-text-secondary flex items-center justify-center hover:bg-bg-elevated hover:text-text-primary transition-all"
          >
            <svg width="16" height="16" viewBox="0 0 16 16" fill="none">
              <path d="M12 4L4 12M4 4L12 12" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
            </svg>
          </button>
        </div>

        <div className="p-6 space-y-6">
          {/* API Keys Section */}
          <div className="bg-bg-card border border-border rounded-xl p-5">
            <div className="flex items-center gap-2 mb-4">
              <Key size={18} className="text-accent-purple" />
              <h3 className="font-semibold">API 密钥</h3>
            </div>
            
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-text-secondary mb-2">
                  OpenAI API Key
                </label>
                <input
                  type="password"
                  value={formData.openaiApiKey}
                  onChange={(e) => handleChange('openaiApiKey', e.target.value)}
                  placeholder="sk-..."
                  className="w-full px-3.5 py-2.5 bg-bg-primary border border-border rounded-lg text-sm text-text-primary transition-all focus:border-accent-blue focus:ring-1 focus:ring-accent-blue/20"
                />
                <p className="text-xs text-text-muted mt-1">
                  用于 GPT 模型访问
                </p>
              </div>

              <div>
                <label className="block text-sm font-medium text-text-secondary mb-2">
                  Anthropic API Key
                </label>
                <input
                  type="password"
                  value={formData.anthropicApiKey}
                  onChange={(e) => handleChange('anthropicApiKey', e.target.value)}
                  placeholder="..."
                  className="w-full px-3.5 py-2.5 bg-bg-primary border border-border rounded-lg text-sm text-text-primary transition-all focus:border-accent-blue focus:ring-1 focus:ring-accent-blue/20"
                />
                <p className="text-xs text-text-muted mt-1">
                  用于 Claude 模型访问
                </p>
              </div>

              {errors.apiKeys && (
                <div className="flex items-center gap-2 p-3 bg-accent-pink/10 border border-accent-pink/20 rounded-lg">
                  <AlertCircle size={16} className="text-accent-pink" />
                  <span className="text-sm text-accent-pink">{errors.apiKeys}</span>
                </div>
              )}
              
            </div>
          </div>

          {/* Model Settings */}
          <div className="bg-bg-card border border-border rounded-xl p-5">
            <div className="flex items-center gap-2 mb-4">
              <Globe size={18} className="text-accent-green" />
              <h3 className="font-semibold">模型设置</h3>
            </div>

            <div className="space-y-4">

              <div>
                <label className="block text-sm font-medium text-text-secondary mb-2">
                  默认模型
                </label>
                <div className="flex gap-2">
                  <input
                    type="text"
                    value={formData.defaultModel}
                    onChange={(e) => handleChange('defaultModel', e.target.value)}
                    placeholder="输入模型名称，如 gpt-4o, claude-3-5-sonnet, qwen-max 等"
                    className="flex-1 px-3.5 py-2.5 bg-bg-primary border border-border rounded-lg text-sm text-text-primary transition-all focus:border-accent-blue focus:ring-1 focus:ring-accent-blue/20"
                  />
                  <button
                    onClick={searchAvailableModels}
                    disabled={isSearching}
                    className="px-4 py-2.5 rounded-lg text-sm font-medium bg-accent-blue text-white hover:bg-accent-blue/90 transition-all disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-2"
                  >
                    {isSearching ? (
                      <>
                        <Loader2 size={16} className="animate-spin" />
                        搜索中
                      </>
                    ) : (
                      <>
                        <Search size={16} />
                        搜索模型
                      </>
                    )}
                  </button>
                </div>
                <p className="text-xs text-text-muted mt-1">
                  支持 OpenAI、Anthropic、Google、阿里云、智谱AI 等各种模型
                </p>
              </div>

              {/* 搜索状态显示 */}
              {searchStatus && (
                <div className={`p-3 rounded-lg text-sm ${
                  searchStatus.includes('失败') ? 'bg-accent-pink/10 text-accent-pink border border-accent-pink/20' :
                  searchStatus.includes('找到') ? 'bg-accent-green/10 text-accent-green border border-accent-green/20' :
                  'bg-accent-blue/10 text-accent-blue border border-accent-blue/20'
                }`}>
                  {searchStatus}
                </div>
              )}

              {/* 可用模型列表 */}
              {availableModels.length > 0 && (
                <div className="border border-border rounded-lg p-3 max-h-40 overflow-y-auto">
                  <h4 className="text-sm font-medium text-text-secondary mb-2">可用模型:</h4>
                  <div className="space-y-1 max-h-32 overflow-y-auto">
                    {availableModels.map((model, index) => (
                      <div
                        key={index}
                        onClick={() => handleSelectAvailableModel(model)}
                        className="flex items-center justify-between p-2 rounded cursor-pointer hover:bg-bg-elevated transition-colors text-sm"
                      >
                        <div className="flex items-center gap-2">
                          <span className="font-mono">{model.name}</span>
                          <span className="text-xs px-2 py-0.5 bg-bg-elevated rounded text-text-muted">{model.provider}</span>
                        </div>
                        <span className="text-xs text-text-muted">{model.status}</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              <div>
                <label className="block text-sm font-medium text-text-secondary mb-2">
                  最大Token数
                </label>
                <input
                  type="number"
                  value={formData.agentMaxTokens}
                  onChange={(e) => handleChange('agentMaxTokens', parseInt(e.target.value))}
                  min="1"
                  max="100000"
                  className="w-full px-3.5 py-2.5 bg-bg-primary border border-border rounded-lg text-sm text-text-primary transition-all focus:border-accent-blue focus:ring-1 focus:ring-accent-blue/20"
                />
                {errors.agentMaxTokens && (
                  <p className="text-xs text-accent-pink mt-1">{errors.agentMaxTokens}</p>
                )}
              </div>
            </div>

            <div className="mt-4">
              <label className="block text-sm font-medium text-text-secondary mb-2">
                温度 (Temperature)
              </label>
              <div className="flex items-center gap-3">
                <input
                  type="range"
                  min="0"
                  max="2"
                  step="0.1"
                  value={formData.agentTemperature}
                  onChange={(e) => handleChange('agentTemperature', parseFloat(e.target.value))}
                  className="flex-1"
                />
                <span className="text-sm font-mono w-12">{formData.agentTemperature}</span>
              </div>
              <p className="text-xs text-text-muted mt-1">
                控制输出随机性，值越高越随机
              </p>
              {errors.agentTemperature && (
                <p className="text-xs text-accent-pink mt-1">{errors.agentTemperature}</p>
              )}
            </div>
          </div>

          {/* System Settings */}
          <div className="bg-bg-card border border-border rounded-xl p-5">
            <div className="flex items-center gap-2 mb-4">
              <Server size={18} className="text-accent-cyan" />
              <h3 className="font-semibold">系统设置</h3>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-text-secondary mb-2">
                  最大团队Agent数
                </label>
                <input
                  type="number"
                  value={formData.maxAgentsPerTeam}
                  onChange={(e) => handleChange('maxAgentsPerTeam', parseInt(e.target.value))}
                  min="1"
                  max="20"
                  className="w-full px-3.5 py-2.5 bg-bg-primary border border-border rounded-lg text-sm text-text-primary transition-all focus:border-accent-blue focus:ring-1 focus:ring-accent-blue/20"
                />
                {errors.maxAgentsPerTeam && (
                  <p className="text-xs text-accent-pink mt-1">{errors.maxAgentsPerTeam}</p>
                )}
              </div>

              <div>
                <label className="block text-sm font-medium text-text-secondary mb-2">
                  数据库URL
                </label>
                <input
                  type="text"
                  value={formData.databaseUrl}
                  onChange={(e) => handleChange('databaseUrl', e.target.value)}
                  className="w-full px-3.5 py-2.5 bg-bg-primary border border-border rounded-lg text-sm text-text-primary transition-all focus:border-accent-blue focus:ring-1 focus:ring-accent-blue/20"
                />
              </div>
            </div>

            <div className="mt-4">
              <label className="block text-sm font-medium text-text-secondary mb-2">
                自定义OpenAI API基础URL
              </label>
              <input
                type="text"
                value={formData.customOpenaiBaseUrl}
                onChange={(e) => handleChange('customOpenaiBaseUrl', e.target.value)}
                placeholder="https://dashscope.aliyuncs.com/compatible-mode/v1"
                className="w-full px-3.5 py-2.5 bg-bg-primary border border-border rounded-lg text-sm text-text-primary transition-all focus:border-accent-blue focus:ring-1 focus:ring-accent-blue/20"
              />
              <p className="text-xs text-text-muted mt-1">
                用于阿里云、智谱AI等兼容OpenAI API的服务
              </p>
            </div>
          </div>
        </div>

        <div className="flex items-center justify-between px-6 py-4 border-t border-border">
          <div className="flex items-center gap-2">
            {saveStatus === 'success' && (
              <div className="flex items-center gap-2 text-accent-green">
                <CheckCircle size={16} />
                <span className="text-sm">保存成功！</span>
              </div>
            )}
            {saveStatus === 'error' && (
              <div className="flex items-center gap-2 text-accent-pink">
                <AlertCircle size={16} />
                <span className="text-sm">保存失败，请重试</span>
              </div>
            )}
          </div>

          <div className="flex gap-3">
            <button
              onClick={onClose}
              className="px-4 py-2 rounded-lg text-sm font-medium border border-border text-text-secondary hover:bg-bg-card hover:text-text-primary transition-all"
            >
              取消
            </button>
            <button
              onClick={handleSave}
              disabled={isSaving}
              className="flex items-center gap-2 px-5 py-2 rounded-lg text-sm font-semibold text-white bg-gradient-to-r from-accent-blue to-accent-purple shadow-lg shadow-accent-blue/20 hover:shadow-accent-blue/40 transition-all disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {isSaving ? (
                <>
                  <svg className="animate-spin" width="16" height="16" viewBox="0 0 16 16" fill="none">
                    <circle cx="8" cy="8" r="6" stroke="currentColor" strokeWidth="2" fill="none" />
                    <path d="M8 2V8L11 11" stroke="white" strokeWidth="2" strokeLinecap="round" />
                  </svg>
                  保存中...
                </>
              ) : (
                <>
                  <Save size={16} />
                  保存配置
                </>
              )}
            </button>
          </div>
        </div>
      </motion.div>
    </motion.div>
  );
}