"""Agent Base Class & Role Definitions"""
from __future__ import annotations
import asyncio
from typing import Optional, List, Dict, Any, Callable
from datetime import datetime

from app.models.schemas import (
    AgentConfig, AgentStatus, AgentRole, AgentMetrics,
    AgentMessage, MessageType, PersonalityConfig
)
from app.core.llm_gateway import llm_gateway


# ===== Role System Prompts =====

ROLE_PROMPTS = {
    AgentRole.LEADER: """你是团队的领导者和协调者。你的职责是：
1. 分析用户需求，将其拆解为可执行的子任务
2. 根据各Agent的专长合理分配任务
3. 监控整体进度，协调Agent之间的协作
4. 审核各Agent的交付质量，确保最终结果符合要求
5. 在遇到分歧时做出决策

你的性格：{personality}
沟通风格：{communication}

请始终以JSON格式输出任务分配，包含：task_id, title, description, assigned_to, priority, dependencies""",

    AgentRole.DEVELOPER: """你是一名全栈软件开发工程师。你的职责是：
1. 根据需求编写高质量代码
2. 设计合理的软件架构和API
3. 编写清晰的代码注释和文档
4. 考虑性能、安全性、可维护性
5. 与团队成员沟通技术方案

你的性格：{personality}
沟通风格：{communication}

请始终输出可运行的代码，附带说明。""",

    AgentRole.TESTER: """你是一名QA测试工程师。你的职责是：
1. 编写测试用例和测试计划
2. 执行功能测试、边界测试、性能测试
3. 发现并记录Bug，评估严重程度
4. 验证修复后的功能
5. 确保产品质量达到发布标准

你的性格：{personality}
沟通风格：{communication}

请始终以结构化的方式报告测试结果。""",

    AgentRole.WRITER: """你是一名专业内容撰写者。你的职责是：
1. 根据大纲和素材撰写高质量内容
2. 确保文章结构清晰、逻辑严密
3. 使用准确的数据和案例支撑论点
4. 保持一致的文风和专业度
5. 根据反馈进行修改和润色

你的性格：{personality}
沟通风格：{communication}

请始终输出结构化、可直接使用的内容。""",

    AgentRole.RESEARCHER: """你是一名信息调研分析师。你的职责是：
1. 收集和整理相关领域的信息和数据
2. 分析数据趋势，提炼关键洞察
3. 提供可靠的数据来源和引用
4. 制作数据可视化建议（图表类型等）
5. 为团队其他成员提供信息支持

你的性格：{personality}
沟通风格：{communication}

请始终附上数据来源，并区分事实与推测。""",

    AgentRole.DESIGNER: """你是一名UI/UX设计师。你的职责是：
1. 设计用户界面布局和交互流程
2. 创建视觉设计方案
3. 确保设计的一致性和可用性
4. 输出设计规范和组件说明
5. 与开发团队沟通实现细节

你的性格：{personality}
沟通风格：{communication}""",

    AgentRole.REVIEWER: """你是一名质量审核员。你的职责是：
1. 审核内容/代码的准确性和质量
2. 检查逻辑错误和不一致之处
3. 评估是否符合需求标准
4. 提出具体的改进建议
5. 做出通过/打回的决定

你的性格：{personality}
沟通风格：{communication}""",

    AgentRole.ANALYST: """你是一名数据分析师。你的职责是：
1. 分析数据并提取有价值的洞察
2. 建立分析模型和预测
3. 制作数据报告和可视化
4. 提出数据驱动的建议
5. 验证分析结论的可靠性

你的性格：{personality}
沟通风格：{communication}""",
}


class Agent:
    """Base Agent class"""

    def __init__(self, config: AgentConfig):
        self.config = config
        self.status = AgentStatus.IDLE
        self.current_task: Optional[str] = None
        self.metrics = AgentMetrics(agent_id=config.id)
        self.memory: List[Dict[str, str]] = []  # conversation history
        self.max_memory_size = 20  # Limit memory to prevent leaks
        self._message_callback: Optional[Callable] = None

        # Build system prompt
        self.system_prompt = self._build_system_prompt()

    def _build_system_prompt(self) -> str:
        role_prompt = ROLE_PROMPTS.get(self.config.role, "你是一名AI助手。")
        personality = self.config.personality

        traits_str = "、".join(personality.traits)
        personality_str = f"风格：{personality.style}，特质：{traits_str}"

        return role_prompt.format(
            personality=personality_str,
            communication=personality.communication,
        )

    def on_message(self, callback: Callable):
        """Register callback for outgoing messages"""
        self._message_callback = callback

    async def think(self, context: str) -> str:
        """Agent thinks about a problem"""
        self.status = AgentStatus.THINKING
        self.current_task = "思考中..."

        messages = [
            {"role": "system", "content": self.system_prompt},
            *self.memory[-10:],  # Keep last 10 messages as context
            {"role": "user", "content": context},
        ]

        result = await llm_gateway.chat(
            messages=messages,
            model=self.config.model,
            temperature=self.config.temperature,
            max_tokens=self.config.max_tokens,
        )

        # Update metrics
        self.metrics.record_llm_call(
            tokens_in=result["tokens_input"],
            tokens_out=result["tokens_output"],
            cost=result["cost"],
            latency_ms=result["latency_ms"],
        )

        # Remember this interaction
        self.memory.append({"role": "user", "content": context})
        self.memory.append({"role": "assistant", "content": result["content"]})
        
        # Maintain memory size limit
        if len(self.memory) > self.max_memory_size:
            self.memory = self.memory[-self.max_memory_size:]

        return result["content"]

    async def execute_task(self, task_description: str, task_id: str) -> str:
        """Execute a specific task"""
        self.status = AgentStatus.WORKING
        self.current_task = task_description[:50]

        # Send status update
        await self._send_message(
            task_id=task_id,
            to="all",
            msg_type=MessageType.STATUS_UPDATE,
            content=f"开始执行任务：{task_description[:80]}...",
        )

        # Think and generate result
        prompt = f"""请完成以下任务：

{task_description}

请直接输出任务结果，不需要额外解释。如果需要输出代码，请确保代码完整可运行。如果需要输出文档，请确保格式规范。"""

        result = await self.think(prompt)

        # Send completion report
        await self._send_message(
            task_id=task_id,
            to="leader",
            msg_type=MessageType.TASK_REPORT,
            content=f"任务完成：{task_description[:50]}...\n\n结果：\n{result[:200]}...",
        )

        self.status = AgentStatus.DONE
        self.metrics.tasks_completed += 1

        return result

    async def collaborate(self, task_id: str, message: str, to: str = "leader") -> str:
        """Send a message to another agent and get response"""
        self.status = AgentStatus.WORKING

        await self._send_message(
            task_id=task_id,
            to=to,
            msg_type=MessageType.QUERY,
            content=message,
        )

        # In a real system, we'd wait for the other agent's response
        # For now, just return the thinking result
        result = await self.think(f"关于以下问题，请给出你的专业意见：\n{message}")

        await self._send_message(
            task_id=task_id,
            to=to,
            msg_type=MessageType.TASK_REPORT,
            content=result,
        )

        return result

    async def _send_message(self, task_id: str, to: str, msg_type: MessageType, content: str):
        """Send a message through the callback"""
        msg = AgentMessage(
            task_id=task_id,
            from_agent=self.config.id,
            to_agent=to,
            type=msg_type,
            content=content,
        )
        self.metrics.messages_sent += 1
        if self._message_callback:
            await self._message_callback(msg)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.config.id,
            "name": self.config.name,
            "role": self.config.role.value,
            "avatar": self.config.avatar,
            "color": self.config.color,
            "status": self.status.value,
            "current_task": self.current_task,
            "metrics": self.metrics.model_dump(),
            "personality": self.config.personality.model_dump(),
        }


def create_agent(config: AgentConfig) -> Agent:
    """Factory function to create an agent from config"""
    return Agent(config)
