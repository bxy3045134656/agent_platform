"""Data models and schemas"""
from __future__ import annotations
import uuid
import json
from datetime import datetime
from enum import Enum
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


# ===== Enums =====

class TaskStatus(str, Enum):
    PENDING = "pending"
    ANALYZING = "analyzing"
    DECOMPOSING = "decomposing"
    EXECUTING = "executing"
    REVIEWING = "reviewing"
    EXPORTING = "exporting"
    COMPLETED = "completed"
    FAILED = "failed"


class AgentStatus(str, Enum):
    IDLE = "idle"
    THINKING = "thinking"
    WORKING = "working"
    WAITING = "waiting"
    DONE = "done"
    ERROR = "error"


class AgentRole(str, Enum):
    LEADER = "leader"
    DEVELOPER = "developer"
    TESTER = "tester"
    WRITER = "writer"
    RESEARCHER = "researcher"
    DESIGNER = "designer"
    REVIEWER = "reviewer"
    ANALYST = "analyst"


class MessageType(str, Enum):
    TASK_ASSIGN = "task_assign"
    TASK_REPORT = "task_report"
    QUERY = "query"
    FEEDBACK = "feedback"
    BROADCAST = "broadcast"
    STATUS_UPDATE = "status_update"
    THINKING = "thinking"


class CollaborationMode(str, Enum):
    HIERARCHICAL = "hierarchical"
    PIPELINE = "pipeline"
    DEMOCRATIC = "democratic"
    COMPETITIVE = "competitive"


class TaskType(str, Enum):
    REPORT = "report"
    CONTRACT = "contract"
    SOFTWARE = "software"
    ANALYSIS = "analysis"
    CREATIVE = "creative"
    CUSTOM = "custom"


# ===== Personality =====

class PersonalityConfig(BaseModel):
    style: str = "严谨专业"
    traits: List[str] = Field(default_factory=lambda: ["注重细节", "逻辑清晰"])
    communication: str = "直接简洁"
    decision_style: str = "数据驱动"
    creativity: float = 0.5  # 0-1
    assertiveness: float = 0.5  # 0-1


# ===== Agent Definition =====

class AgentConfig(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4())[:8])
    name: str
    role: AgentRole
    avatar: str = "🤖"
    color: str = "#4a6aff"
    personality: PersonalityConfig = Field(default_factory=PersonalityConfig)
    system_prompt: str = ""
    model: Optional[str] = None
    temperature: float = 0.7
    max_tokens: int = 4096
    tools: List[str] = Field(default_factory=list)


class AgentInstance(BaseModel):
    config: AgentConfig
    status: AgentStatus = AgentStatus.IDLE
    current_task: Optional[str] = None
    metrics: AgentMetrics = None

    def __init__(self, **data):
        super().__init__(**data)
        if self.metrics is None:
            self.metrics = AgentMetrics(agent_id=self.config.id)


# ===== Metrics =====

class AgentMetrics(BaseModel):
    agent_id: str
    llm_requests: int = 0
    tokens_input: int = 0
    tokens_output: int = 0
    tokens_total: int = 0
    cost_usd: float = 0.0
    avg_latency_ms: float = 0.0
    messages_sent: int = 0
    messages_received: int = 0
    tasks_completed: int = 0
    error_count: int = 0
    start_time: Optional[datetime] = None

    def record_llm_call(self, tokens_in: int, tokens_out: int, cost: float, latency_ms: float):
        self.llm_requests += 1
        self.tokens_input += tokens_in
        self.tokens_output += tokens_out
        self.tokens_total += (tokens_in + tokens_out)
        self.cost_usd += cost
        # Running average
        if self.llm_requests == 1:
            self.avg_latency_ms = latency_ms
        else:
            self.avg_latency_ms = (self.avg_latency_ms * (self.llm_requests - 1) + latency_ms) / self.llm_requests


# ===== Messages =====

class AgentMessage(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4())[:12])
    task_id: str
    from_agent: str
    to_agent: str  # agent id or "all"
    type: MessageType
    content: str
    timestamp: datetime = Field(default_factory=datetime.now)
    metadata: Dict[str, Any] = Field(default_factory=dict)


# ===== Task =====

class SubTask(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4())[:8])
    title: str
    description: str
    assigned_to: Optional[str] = None  # agent id
    status: TaskStatus = TaskStatus.PENDING
    result: Optional[str] = None
    dependencies: List[str] = Field(default_factory=list)  # subtask ids
    order: int = 0


class Task(BaseModel):
    id: str = Field(default_factory=lambda: f"task_{uuid.uuid4().hex[:8]}")
    title: str
    description: str
    status: TaskStatus = TaskStatus.PENDING
    task_type: TaskType = TaskType.CUSTOM
    collaboration_mode: CollaborationMode = CollaborationMode.HIERARCHICAL
    team_id: Optional[str] = None
    model: str = None  # 添加模型字段
    subtasks: List[SubTask] = []
    messages: List[AgentMessage] = []
    result: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None
    metrics: Dict[str, Any] = Field(default_factory=dict)


# ===== Team =====

class TeamConfig(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4())[:8])
    name: str
    description: str = ""
    industry: str = "通用"
    agents: List[AgentConfig] = Field(default_factory=list)
    collaboration_mode: CollaborationMode = CollaborationMode.HIERARCHICAL
    model: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.now)


# ===== WebSocket Events =====

class WSEvent(BaseModel):
    event: str
    data: Dict[str, Any] = Field(default_factory=dict)
    timestamp: datetime = Field(default_factory=datetime.now)


# ===== Team Templates =====


# ===== Configuration Request =====

class ConfigRequest(BaseModel):
    openai_api_key: Optional[str] = None
    anthropic_api_key: Optional[str] = None
    default_model: Optional[str] = None
    database_url: Optional[str] = None
    redis_url: Optional[str] = None
    max_agents_per_team: Optional[int] = None
    agent_max_tokens: Optional[int] = None
    agent_temperature: Optional[float] = None
    custom_openai_base_url: Optional[str] = None


TEAM_TEMPLATES = {
    "report": {
        "name": "报告撰写组",
        "description": "专业报告撰写团队",
        "industry": "通用报告",
        "agents": [
            AgentConfig(name="Leader Alpha", role=AgentRole.LEADER, avatar="👨‍💼", color="#4a6aff",
                       personality=PersonalityConfig(style="严谨专业", traits=["全局把控", "善于协调", "决策果断"])),
            AgentConfig(name="Writer Beta", role=AgentRole.WRITER, avatar="✍️", color="#8a4aff",
                       personality=PersonalityConfig(style="创意灵活", traits=["文笔优美", "善于表达", "逻辑清晰"])),
            AgentConfig(name="Researcher Gamma", role=AgentRole.RESEARCHER, avatar="🔍", color="#4af0ff",
                       personality=PersonalityConfig(style="深度分析", traits=["信息敏锐", "数据驱动", "细致入微"])),
        ]
    },
    "software": {
        "name": "全栈开发组",
        "description": "全栈软件开发团队",
        "industry": "软件开发",
        "agents": [
            AgentConfig(name="PM Alpha", role=AgentRole.LEADER, avatar="👨‍💼", color="#4a6aff",
                       personality=PersonalityConfig(style="高效直接", traits=["需求分析", "进度把控", "资源协调"])),
            AgentConfig(name="Frontend Delta", role=AgentRole.DEVELOPER, avatar="⚛️", color="#4aff8a",
                       personality=PersonalityConfig(style="创意灵活", traits=["UI敏感", "交互设计", "性能优化"])),
            AgentConfig(name="Backend Epsilon", role=AgentRole.DEVELOPER, avatar="🔧", color="#ff8a4a",
                       personality=PersonalityConfig(style="严谨专业", traits=["架构设计", "安全意识", "高可用"])),
            AgentConfig(name="Tester Zeta", role=AgentRole.TESTER, avatar="🧪", color="#ff4a8a",
                       personality=PersonalityConfig(style="严谨专业", traits=["边界测试", "自动化", "Bug嗅觉"])),
        ]
    },
    "contract": {
        "name": "法务合同组",
        "description": "专业合同撰写团队",
        "industry": "法务",
        "agents": [
            AgentConfig(name="Counsel Alpha", role=AgentRole.LEADER, avatar="👨‍⚖️", color="#ff8a4a",
                       personality=PersonalityConfig(style="严谨专业", traits=["法律思维", "风险意识", "条款审查"])),
            AgentConfig(name="Draft Beta", role=AgentRole.WRITER, avatar="📝", color="#ffdd4a",
                       personality=PersonalityConfig(style="严谨专业", traits=["条款精确", "格式规范", "用词严谨"])),
        ]
    },
}
