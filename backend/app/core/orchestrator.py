"""Task Orchestrator — the brain that coordinates multi-agent collaboration"""
from __future__ import annotations
import asyncio
import json
from typing import Optional, List, Dict, Any, Callable
from datetime import datetime

from app.models.schemas import (
    Task, TaskStatus, TaskType, SubTask, AgentMessage,
    MessageType, CollaborationMode, AgentConfig, AgentRole, AgentStatus,
    TeamConfig, TEAM_TEMPLATES, PersonalityConfig
)
from app.agents.base import Agent, create_agent
from app.core.llm_gateway import llm_gateway


class Orchestrator:
    """Main orchestration engine — manages tasks, agents, and collaboration"""

    def __init__(self):
        self.tasks: Dict[str, Task] = {}
        self.agents: Dict[str, Agent] = {}
        self.teams: Dict[str, TeamConfig] = {}
        self._event_callbacks: List[Callable] = []
        self._active_loops: Dict[str, asyncio.Task] = {}
        self._export_center: Dict[str, Dict] = {}  # Initialize export center

    def on_event(self, callback: Callable):
        """Register callback for orchestration events"""
        self._event_callbacks.append(callback)

    async def _emit(self, event: str, data: Dict[str, Any]):
        """Emit event to all callbacks"""
        for cb in self._event_callbacks:
            try:
                await cb(event, data)
            except Exception as e:
                print(f"Event callback error: {e}")

    async def _emit_agent_update(self, agent: Agent, extra: Dict[str, Any] = None):
        """Emit current agent state to frontend"""
        data = {"agent": agent.to_dict()}
        if extra:
            data.update(extra)
        await self._emit("agent_update", data)

    async def _emit_all_agents(self):
        """Emit all agent states"""
        await self._emit("agents_update", {
            "agents": [a.to_dict() for a in self.agents.values()]
        })

    # ===== Task Management =====

    async def create_task(
        self,
        title: str,
        description: str,
        task_type: TaskType = TaskType.CUSTOM,
        team_id: Optional[str] = None,
        collaboration_mode: CollaborationMode = CollaborationMode.HIERARCHICAL,
        model: str = None,
    ) -> Task:
        """Create a new task"""
        task = Task(
            title=title,
            description=description,
            task_type=task_type,
            collaboration_mode=collaboration_mode,
            team_id=team_id,
            model=model,
        )
        self.tasks[task.id] = task

        await self._emit("task_created", {
            "task_id": task.id,
            "title": title,
            "type": task_type.value,
        })

        return task

    async def deploy_task(self, task_id: str) -> Task:
        """Deploy a task — this kicks off the entire agent collaboration"""
        task = self.tasks.get(task_id)
        if not task:
            raise ValueError(f"Task {task_id} not found")

        # Ensure we have agents
        if not self.agents:
            await self._auto_setup_team(task)

        # Start orchestration loop
        loop = asyncio.create_task(self._orchestrate(task))
        self._active_loops[task_id] = loop

        return task

    async def _auto_setup_team(self, task: Task):
        """Auto-setup a team based on task type"""
        template_key = task.task_type.value if task.task_type.value in TEAM_TEMPLATES else "report"
        template = TEAM_TEMPLATES[template_key]

        for agent_config in template["agents"]:
            # 创建一个新的agent配置副本，以避免修改原始模板
            config_copy = AgentConfig(
                id=agent_config.id,
                name=agent_config.name,
                role=agent_config.role,
                avatar=agent_config.avatar,
                color=agent_config.color,
                personality=agent_config.personality,
                system_prompt=agent_config.system_prompt,
                model=agent_config.model,  # 先复制原模型
                temperature=agent_config.temperature,
                max_tokens=agent_config.max_tokens,
                tools=agent_config.tools.copy() if agent_config.tools else [],
            )
            
            # 如果agent配置中没有指定模型，则使用任务的模型
            if config_copy.model is None or config_copy.model == "":
                config_copy.model = task.model or "gpt-4o"  # 使用默认模型作为最后的备选
                
            agent = create_agent(config_copy)
            agent.on_message(lambda msg, tid=task.id: self._handle_agent_message(msg))
            self.agents[config_copy.id] = agent

        await self._emit("team_created", {
            "task_id": task.id,
            "team_name": template["name"],
            "agents": [a.to_dict() for a in self.agents.values()],
        })

    async def _handle_agent_message(self, msg: AgentMessage):
        """Handle inter-agent messages"""
        task = self.tasks.get(msg.task_id)
        if task:
            task.messages.append(msg)
            # Update task timestamp
            task.updated_at = datetime.now()

        # Record metrics for receiving agent
        if msg.to_agent in self.agents:
            self.agents[msg.to_agent].metrics.messages_received += 1

        await self._emit("agent_message", {
            "task_id": msg.task_id,
            "message": msg.model_dump(mode="json"),
        })

    # ===== Orchestration Loop =====

    async def _orchestrate(self, task: Task):
        """Main orchestration loop — coordinates all agents"""
        try:
            # Phase 1: Analyze & Decompose
            task.status = TaskStatus.ANALYZING
            task.updated_at = datetime.now()
            await self._emit("task_status", {
                "task_id": task.id,
                "status": "analyzing",
                "message": "🔍 正在分析任务需求...",
            })

            await asyncio.sleep(1)  # Brief pause for visualization

            # Get the leader agent
            leader = self._get_leader()
            if not leader:
                leader = list(self.agents.values())[0]

            # Leader analyzes and decomposes the task
            task.status = TaskStatus.DECOMPOSING
            task.updated_at = datetime.now()
            await self._emit("task_status", {
                "task_id": task.id,
                "status": "decomposing",
                "message": "✂️ 正在拆解任务...",
            })

            decomposition_prompt = f"""请分析以下任务需求，并拆解为子任务：

**任务标题：** {task.title}
**任务描述：** {task.description}

团队成员：
{self._describe_team()}

请输出子任务列表，每个子任务包含：title, description, assigned_to (使用agent name)"""

            decomposition = await leader.think(decomposition_prompt)

            # Parse subtasks from the leader's response
            subtasks = self._parse_subtasks(decomposition, task)
            task.subtasks = subtasks

            await self._emit("task_decomposed", {
                "task_id": task.id,
                "subtasks": [s.model_dump(mode="json") for s in subtasks],
                "leader_message": decomposition,
            })

            # Phase 2: Execute subtasks
            task.status = TaskStatus.EXECUTING
            task.updated_at = datetime.now()
            await self._emit("task_status", {
                "task_id": task.id,
                "status": "executing",
                "message": "⚡ Agent 团队开始协作执行...",
            })

            # Execute based on collaboration mode
            if task.collaboration_mode == CollaborationMode.HIERARCHICAL:
                await self._execute_hierarchical(task, leader)
            elif task.collaboration_mode == CollaborationMode.PIPELINE:
                await self._execute_pipeline(task)
            else:
                await self._execute_hierarchical(task, leader)

            # Phase 3: Review
            task.status = TaskStatus.REVIEWING
            task.updated_at = datetime.now()
            await self._emit("task_status", {
                "task_id": task.id,
                "status": "reviewing",
                "message": "🔍 正在审核结果...",
            })

            review_prompt = f"""请审核以下任务的完成情况：

**任务：** {task.title}
**完成的子任务：**
{self._summarize_subtasks(task)}

请评估：1) 完成度 2) 质量 3) 是否需要修改"""

            review = await leader.think(review_prompt)

            await self._emit("task_reviewed", {
                "task_id": task.id,
                "review": review,
            })

            # Phase 4: Aggregate final result
            task.status = TaskStatus.EXPORTING
            task.updated_at = datetime.now()
            await self._emit("task_status", {
                "task_id": task.id,
                "status": "exporting",
                "message": "📦 正在整合最终结果...",
            })

            final_result = await self._aggregate_results(task, leader)
            task.result = final_result

            # Auto-export task to export center when completed
            await self._auto_export_task(task)
            
            # Done!
            task.status = TaskStatus.COMPLETED
            task.completed_at = datetime.now()
            task.updated_at = datetime.now()

            # Collect all metrics
            task.metrics = self._collect_metrics(task.id)

            await self._emit("task_completed", {
                "task_id": task.id,
                "result": final_result,
                "metrics": task.metrics,
                "message": "✅ 任务完成！",
            })

        except Exception as e:
            task.status = TaskStatus.FAILED
            task.updated_at = datetime.now()
            task.metrics["error"] = str(e)
            await self._emit("task_failed", {
                "task_id": task.id,
                "error": str(e),
                "message": f"❌ 任务失败：{str(e)}",
            })
            raise

        finally:
            self._active_loops.pop(task.id, None)

    async def _execute_hierarchical(self, task: Task, leader: Agent):
        """Execute in hierarchical mode — leader assigns, agents execute"""
        # Leader starts thinking
        leader.status = AgentStatus.THINKING
        leader.current_task = "分析任务，分配子任务..."
        await self._emit_agent_update(leader)
        await self._emit_all_agents()

        for subtask in task.subtasks:
            # Find the assigned agent
            agent = self._find_agent_by_name(subtask.assigned_to) if subtask.assigned_to else None
            if not agent:
                agent = self._find_agent_for_subtask(subtask)
            if not agent:
                agent = list(self.agents.values())[0]

            subtask.assigned_to = agent.config.name
            subtask.status = TaskStatus.EXECUTING
            task.updated_at = datetime.now()

            await self._emit("subtask_started", {
                "task_id": task.id,
                "subtask": subtask.model_dump(mode="json"),
                "agent": agent.to_dict(),
            })

            # Leader assigns the subtask
            leader.status = AgentStatus.WORKING
            leader.current_task = f"分配任务给 {agent.config.name}..."
            await self._emit_agent_update(leader)

            await leader._send_message(
                task_id=task.id,
                to=agent.config.id,
                msg_type=MessageType.TASK_ASSIGN,
                content=f"分配任务：{subtask.title}\n{subtask.description}",
            )

            # Update agent status to working
            agent.status = AgentStatus.WORKING
            agent.current_task = subtask.title
            await self._emit_agent_update(agent)
            await self._emit_all_agents()

            # Agent executes
            result = await agent.execute_task(
                f"{subtask.title}\n{subtask.description}\n\n任务背景：{task.description}",
                task.id,
            )

            subtask.result = result
            subtask.status = TaskStatus.COMPLETED
            task.updated_at = datetime.now()

            # Update agent status to done
            agent.status = AgentStatus.DONE
            agent.current_task = None
            await self._emit_agent_update(agent)

            await self._emit("subtask_completed", {
                "task_id": task.id,
                "subtask": subtask.model_dump(mode="json"),
                "result_preview": result[:200],
            })
            await self._emit_all_agents()

            await asyncio.sleep(0.5)  # Brief pause between subtasks

        # Leader finishes
        leader.status = AgentStatus.DONE
        leader.current_task = None
        await self._emit_agent_update(leader)

    async def _execute_pipeline(self, task: Task):
        """Execute in pipeline mode — sequential execution"""
        previous_result = ""
        for subtask in sorted(task.subtasks, key=lambda s: s.order):
            agent = self._find_agent_by_name(subtask.assigned_to) if subtask.assigned_to else None
            if not agent:
                agent = list(self.agents.values())[subtask.order % len(self.agents)]

            subtask.assigned_to = agent.config.name
            subtask.status = TaskStatus.EXECUTING

            context = f"前一步结果：{previous_result}\n\n当前任务：{subtask.description}" if previous_result else subtask.description
            result = await agent.execute_task(context, task.id)

            subtask.result = result
            subtask.status = TaskStatus.COMPLETED
            task.updated_at = datetime.now()
            previous_result = result

            await self._emit("subtask_completed", {
                "task_id": task.id,
                "subtask": subtask.model_dump(mode="json"),
                "result_preview": result[:200],
            })

    async def _aggregate_results(self, task: Task, leader: Agent) -> str:
        """Aggregate all subtask results into a final deliverable - the actual product/output"""
        results_summary = "\n\n".join([
            f"### {st.title}\n{st.result or '(未完成)'}"
            for st in task.subtasks
        ])

        # 根据任务类型生成不同类型的最终产品
        if task.task_type == TaskType.CONTRACT:
            # 合同类型任务 - 生成正式合同文档
            aggregate_prompt = f"""请根据以下工作成果，生成一份完整的正式合同文档：

**合同名称：** {task.title}
**合同要求：** {task.description}

**各环节工作成果：**
{results_summary}

请输出一份格式规范、条款完整的正式合同文档，包含：合同双方、标的、权利义务、违约责任、争议解决等必要条款。"""
        elif task.task_type == TaskType.GAME_DEVELOPMENT:
            # 游戏开发任务 - 生成游戏说明或设计文档
            aggregate_prompt = f"""请根据以下开发成果，生成一份完整的游戏产品文档：

**游戏名称：** {task.title}
**游戏要求：** {task.description}

**各环节开发成果：**
{results_summary}

请输出一份完整的游戏产品说明文档，包含：游戏玩法、规则、特色、操作指南等。如果涉及实际游戏文件，应明确指出需要打包的资源和文件结构。"""
        elif task.task_type == TaskType.SOFTWARE_DEVELOPMENT:
            # 软件开发任务 - 生成软件产品或技术文档
            aggregate_prompt = f"""请根据以下开发成果，生成最终的软件产品说明：

**软件名称：** {task.title}
**软件要求：** {task.description}

**各环节开发成果：**
{results_summary}

请输出完整的软件产品说明，包含：功能特性、使用方法、部署指南、技术规格等。"""
        elif task.task_type == TaskType.CONTENT_CREATION:
            # 内容创作任务 - 生成最终内容产品
            aggregate_prompt = f"""请根据以下创作成果，生成最终的内容产品：

**内容标题：** {task.title}
**内容要求：** {task.description}

**各环节创作成果：**
{results_summary}

请输出最终的成品内容，确保格式完整、内容连贯、可直接使用。"""
        else:
            # 默认处理 - 生成通用交付物
            aggregate_prompt = f"""请将以下各子任务的结果整合为一份完整的最终产品：

**任务标题：** {task.title}
**任务描述：** {task.description}

**各子任务结果：**
{results_summary}

请输出完整的、可直接交付给用户的最终产品。注意格式规范、内容连贯，确保这是一个可用的成品而不是中间过程。"""

        result = await leader.think(aggregate_prompt)
        return result

    # ===== Helper Methods =====

    def _get_leader(self) -> Optional[Agent]:
        for agent in self.agents.values():
            if agent.config.role == AgentRole.LEADER:
                return agent
        return None

    def _find_agent_by_name(self, name: str) -> Optional[Agent]:
        for agent in self.agents.values():
            if agent.config.name == name:
                return agent
        return None

    def _find_agent_for_subtask(self, subtask: SubTask) -> Optional[Agent]:
        # Simple heuristic: find agent whose role matches keywords in the subtask
        keywords = {
            AgentRole.WRITER: ["写", "撰", "内容", "文章", "报告"],
            AgentRole.DEVELOPER: ["代码", "开发", "程序", "API", "功能"],
            AgentRole.TESTER: ["测试", "验证", "检查", "Bug"],
            AgentRole.RESEARCHER: ["调研", "数据", "分析", "收集", "信息"],
            AgentRole.DESIGNER: ["设计", "UI", "界面", "视觉"],
        }

        for agent in self.agents.values():
            role_keywords = keywords.get(agent.config.role, [])
            if any(kw in subtask.title + subtask.description for kw in role_keywords):
                return agent

        return None

    def _describe_team(self) -> str:
        lines = []
        for agent in self.agents.values():
            lines.append(f"- {agent.config.name} ({agent.config.role.value}, {agent.config.avatar})")
        return "\n".join(lines)

    def _parse_subtasks(self, decomposition: str, task: Task) -> List[SubTask]:
        """Parse subtasks from leader's decomposition response"""
        # Try to extract structured subtasks, fall back to simple parsing
        subtasks = []

        lines = decomposition.split("\n")
        current_subtask = None

        for line in lines:
            line = line.strip()
            if not line:
                continue

            # Look for numbered items or bullet points
            if any(line.startswith(p) for p in ["1.", "2.", "3.", "4.", "5.", "6.", "7.", "8.", "9.",
                                                  "1️⃣", "2️⃣", "3️⃣", "4️⃣", "5️⃣",
                                                  "- ", "• ", "**"]):
                if current_subtask:
                    subtasks.append(current_subtask)

                # Clean up the title
                title = line.lstrip("0123456789.- •🔹⭐✅⏳○▪️➡️ ")
                title = title.replace("**", "").replace("：", ":").split(":")[0].strip()

                if not title or len(title) < 2:
                    title = f"子任务 {len(subtasks) + 1}"

                current_subtask = SubTask(
                    title=title,
                    description=line,
                    order=len(subtasks),
                )
            elif current_subtask:
                current_subtask.description += "\n" + line

        if current_subtask:
            subtasks.append(current_subtask)

        # If no subtasks parsed, create default ones
        if not subtasks:
            subtasks = [
                SubTask(title="需求分析与调研", description="深入分析任务需求，收集相关信息", order=0),
                SubTask(title="核心内容创作", description="根据调研结果创作核心内容", order=1),
                SubTask(title="审核与优化", description="检查质量并进行优化", order=2),
                SubTask(title="格式整理与导出", description="整理格式，准备最终交付", order=3),
            ]

        # Auto-assign agents
        agents_list = list(self.agents.values())
        non_leaders = [a for a in agents_list if a.config.role != AgentRole.LEADER]

        for i, st in enumerate(subtasks):
            if not st.assigned_to and non_leaders:
                st.assigned_to = non_leaders[i % len(non_leaders)].config.name

        return subtasks

    def _summarize_subtasks(self, task: Task) -> str:
        lines = []
        for st in task.subtasks:
            status_icon = "✅" if st.status == TaskStatus.COMPLETED else "⏳"
            lines.append(f"{status_icon} {st.title} (负责人: {st.assigned_to or '未分配'})")
        return "\n".join(lines)

    def _collect_metrics(self, task_id: str) -> Dict[str, Any]:
        total = {
            "total_llm_requests": 0,
            "total_tokens_input": 0,
            "total_tokens_output": 0,
            "total_tokens": 0,
            "total_cost_usd": 0,
            "agents": {},
        }

        for agent in self.agents.values():
            m = agent.metrics
            total["total_llm_requests"] += m.llm_requests
            total["total_tokens_input"] += m.tokens_input
            total["total_tokens_output"] += m.tokens_output
            total["total_tokens"] += m.tokens_total
            total["total_cost_usd"] += m.cost_usd
            total["agents"][agent.config.name] = {
                "requests": m.llm_requests,
                "tokens": m.tokens_total,
                "cost": m.cost_usd,
                "tasks_completed": m.tasks_completed,
                "messages_sent": m.messages_sent,
                "messages_received": m.messages_received,
            }

        return total

    # ===== Team Management =====

    def create_team(self, config: TeamConfig) -> str:
        """Create a custom team"""
        self.teams[config.id] = config
        return config.id

    def add_agent_to_team(self, team_id: str, agent_config: AgentConfig) -> Agent:
        """Add an agent to a team"""
        agent = create_agent(agent_config)
        agent.on_message(lambda msg: self._handle_agent_message(msg))
        self.agents[agent_config.id] = agent
        return agent

    def remove_agent(self, agent_id: str):
        """Remove an agent"""
        self.agents.pop(agent_id, None)

    def get_agent_states(self) -> List[Dict[str, Any]]:
        """Get current state of all agents"""
        return [a.to_dict() for a in self.agents.values()]

    def get_task(self, task_id: str) -> Optional[Task]:
        return self.tasks.get(task_id)

    def list_tasks(self) -> List[Task]:
        return list(self.tasks.values())

    async def _auto_export_task(self, task: Task):
        """Auto-export completed task to export center"""
        try:
            # Calculate actual file sizes for different formats
            result_content = task.result or ""
            txt_size = len(result_content.encode('utf-8'))
            json_size = len(json.dumps({
                "title": task.title,
                "description": task.description,
                "status": task.status.value,
                "result": result_content,
                "subtasks": [s.model_dump(mode="json") for s in task.subtasks],
                "metrics": task.metrics,
            }, ensure_ascii=False).encode('utf-8'))
            
            # Format sizes in human-readable format
            def format_size(size_bytes):
                if size_bytes < 1024:
                    return f"{size_bytes} B"
                elif size_bytes < 1024 * 1024:
                    return f"{size_bytes / 1024:.1f} KB"
                else:
                    return f"{size_bytes / (1024 * 1024):.1f} MB"
            
            # Create export record for the completed task
            export_record = {
                "id": f"export_{task.id}_{int(datetime.now().timestamp())}",
                "task_id": task.id,
                "title": task.title,
                "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),  # 更精确的时间格式
                "size": format_size(txt_size),  # 使用格式化后的大小
                "format": "txt, json, md",
                "status": "completed",
                "download_url": f"/api/tasks/{task.id}/export",
                "result_preview": result_content[:500] if result_content else "",  # First 500 chars as preview
                "team_info": {  # 添加团队信息
                    "team_id": task.team_id,
                    "collaboration_mode": task.collaboration_mode.value,
                    "agent_count": len(self.agents)  # 使用实际的agent数量
                }
            }
            
            # Store in memory for now (in a real app, this would be stored in DB)
            self._export_center[export_record["id"]] = export_record
            
            # Notify via WebSocket that task has been exported
            await self._emit("task_exported", {
                "export_id": export_record["id"],
                "task_id": task.id,
                "title": task.title
            })
            
            print(f"Task {task.id} auto-exported to export center as {export_record['id']}")
        except Exception as e:
            print(f"Failed to auto-export task {task.id}: {e}")


# Singleton instance
orchestrator = Orchestrator()
