"""API Routes"""
from __future__ import annotations
import asyncio
import json
import os
from typing import Optional
from datetime import datetime

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, HTTPException, Request
from pydantic import BaseModel

from app.models.schemas import (
    TaskType, CollaborationMode, TeamConfig, AgentConfig,
    PersonalityConfig, TEAM_TEMPLATES, AgentRole, AgentStatus, TaskStatus,
    ConfigRequest
)
from app.core.orchestrator import orchestrator
from app.core.config import settings
from app.core.llm_gateway import llm_gateway


router = APIRouter()


class ModelTestRequest(BaseModel):
    api_key: str
    provider: str  # "openai", "anthropic", etc.


# ===== Request/Response Models =====

class CreateTaskRequest(BaseModel):
    title: str
    description: str
    task_type: TaskType = TaskType.CUSTOM
    team_id: Optional[str] = None
    collaboration_mode: CollaborationMode = CollaborationMode.HIERARCHICAL
    model: str = None


class CreateTeamRequest(BaseModel):
    name: str
    description: str = ""
    industry: str = "通用"
    agents: list[AgentConfig] = []
    collaboration_mode: CollaborationMode = CollaborationMode.HIERARCHICAL
    model: str = None


class CreateAgentRequest(BaseModel):
    name: str
    role: AgentRole
    avatar: str = "🤖"
    color: str = "#4a6aff"
    personality: PersonalityConfig = PersonalityConfig()
    model: str = None
    temperature: float = 0.7


# ===== Model Testing Endpoint =====

@router.post("/api/test-model")
async def test_model(req: ModelTestRequest):
    """Test if a model is accessible with the provided API key"""
    try:
        # Set temporary API key for testing
        original_key = None
        if req.provider == "openai":
            original_key = os.getenv("OPENAI_API_KEY")
            os.environ["OPENAI_API_KEY"] = req.api_key
        elif req.provider == "anthropic":
            original_key = os.getenv("ANTHROPIC_API_KEY")
            os.environ["ANTHROPIC_API_KEY"] = req.api_key
        
        # Test with a simple request
        result = await llm_gateway.chat(
            messages=[{"role": "user", "content": "Hello, please respond with just the word 'success'."}],
            model=settings.DEFAULT_MODEL if req.provider == "openai" else "claude-3-5-sonnet",  # Default models
            temperature=0.0,
            max_tokens=10
        )
        
        # Restore original key
        if req.provider == "openai" and original_key is not None:
            os.environ["OPENAI_API_KEY"] = original_key
        elif req.provider == "anthropic" and original_key is not None:
            os.environ["ANTHROPIC_API_KEY"] = original_key
        
        # Check if response contains success
        if "success" in result["content"].lower():
            return {"status": "success", "message": "Model is accessible"}
        else:
            return {"status": "error", "message": "Model responded but not as expected"}
            
    except Exception as e:
        # Restore original key in case of error
        if req.provider == "openai" and "original_key" in locals() and original_key is not None:
            os.environ["OPENAI_API_KEY"] = original_key
        elif req.provider == "anthropic" and "original_key" in locals() and original_key is not None:
            os.environ["ANTHROPIC_API_KEY"] = original_key
            
        return {"status": "error", "message": str(e)}


@router.post("/api/list-models")
async def list_models(req: ConfigRequest):
    """List available models based on the provided API keys"""
    available_models = []
    
    # Temporarily set the API keys and base URL for testing
    original_openai_key = os.getenv("OPENAI_API_KEY")
    original_anthropic_key = os.getenv("ANTHROPIC_API_KEY")
    original_openai_base_url = os.getenv("OPENAI_BASE_URL")
    
    try:
        if req.openai_api_key:
            os.environ["OPENAI_API_KEY"] = req.openai_api_key
        if req.anthropic_api_key:
            os.environ["ANTHROPIC_API_KEY"] = req.anthropic_api_key
        if req.custom_openai_base_url:
            os.environ["OPENAI_BASE_URL"] = req.custom_openai_base_url
        else:
            # Remove custom base URL if not provided
            if "OPENAI_BASE_URL" in os.environ:
                del os.environ["OPENAI_BASE_URL"]
        
        # Determine provider based on the input to select relevant models
        detected_provider = "unknown"
        if req.custom_openai_base_url:
            # Detect provider from custom base URL
            if "aliyuncs.com" in req.custom_openai_base_url or "dashscope" in req.custom_openai_base_url:
                detected_provider = "alibaba"
            elif "zhipuai" in req.custom_openai_base_url or "open.bigmodel.cn" in req.custom_openai_base_url:
                detected_provider = "zhipu"
            elif "deepseek.com" in req.custom_openai_base_url:
                detected_provider = "deepseek"
            elif "moonshot" in req.custom_openai_base_url:
                detected_provider = "moonshot"
            elif "baichuan" in req.custom_openai_base_url:
                detected_provider = "baichuan"
            elif "yiyan" in req.custom_openai_base_url:
                detected_provider = "baidu"
            elif "groq" in req.custom_openai_base_url:
                detected_provider = "groq"
            elif "anthropic" in req.custom_openai_base_url:
                detected_provider = "anthropic"
            else:
                detected_provider = "openai_compatible"  # Generic OpenAI-compatible provider
        
        # Select models based on detected provider
        if detected_provider == "alibaba":
            # Alibaba Cloud (Qwen) models
            models_to_test = [
                ("qwen-max", "Alibaba Cloud (Qwen)"),
                ("qwen-plus", "Alibaba Cloud (Qwen)"),
                ("qwen-turbo", "Alibaba Cloud (Qwen)"),
                ("qwen-72b-chat", "Alibaba Cloud (Qwen)"),
                ("qwen-14b-chat", "Alibaba Cloud (Qwen)"),
                ("qwen-7b-chat", "Alibaba Cloud (Qwen)"),
                ("qwen2.5", "Alibaba Cloud (Qwen)"),
                ("qwen2.5-72b", "Alibaba Cloud (Qwen)"),
                ("qwen2.5-32b", "Alibaba Cloud (Qwen)"),
                ("qwen2.5-14b", "Alibaba Cloud (Qwen)"),
                ("qwen2.5-7b", "Alibaba Cloud (Qwen)"),
            ]
        elif detected_provider == "zhipu":
            # Zhipu AI (ChatGLM) models
            models_to_test = [
                ("glm-4", "Zhipu AI (ChatGLM)"),
                ("glm-4-air", "Zhipu AI (ChatGLM)"),
                ("glm-4-airx", "Zhipu AI (ChatGLM)"),
                ("glm-4-flash", "Zhipu AI (ChatGLM)"),
                ("glm-4v", "Zhipu AI (ChatGLM)"),
                ("glm-3-turbo", "Zhipu AI (ChatGLM)"),
            ]
        elif detected_provider == "deepseek":
            # DeepSeek models
            models_to_test = [
                ("deepseek-chat", "DeepSeek"),
                ("deepseek-coder", "DeepSeek"),
                ("deepseek-coder-v2", "DeepSeek"),
                ("deepseek-r1", "DeepSeek"),
                ("deepseek-r1-turbo", "DeepSeek"),
            ]
        elif detected_provider == "moonshot":
            # Moonshot AI models
            models_to_test = [
                ("moonshot-v1-8k", "Moonshot AI"),
                ("moonshot-v1-32k", "Moonshot AI"),
                ("moonshot-v1-128k", "Moonshot AI"),
            ]
        elif detected_provider == "baidu":
            # Baidu ERNIE Bot models
            models_to_test = [
                ("ernie-bot-4.5", "Baidu (ERNIE Bot)"),
                ("ernie-bot-3.5", "Baidu (ERNIE Bot)"),
                ("ernie-bot-turbo", "Baidu (ERNIE Bot)"),
            ]
        elif detected_provider == "groq":
            # Groq models
            models_to_test = [
                ("llama-3.1-70b-versatile", "Groq (Llama)"),
                ("llama-3.1-8b-instant", "Groq (Llama)"),
                ("llama3-groq-70b-8192-tool-use-preview", "Groq (Llama)"),
                ("llama3-groq-8b-8192-tool-use-preview", "Groq (Llama)"),
                ("mixtral-8x7b-32768", "Groq (Mixtral)"),
                ("gemma-7b-it", "Groq (Gemma)"),
                ("gemma2-9b-it", "Groq (Gemma)"),
            ]
        elif req.anthropic_api_key and not req.openai_api_key and not req.custom_openai_base_url:
            # Anthropic models only if Anthropic key is provided specifically
            models_to_test = [
                ("claude-3-5-sonnet", "Anthropic"),
                ("claude-3-opus", "Anthropic"),
                ("claude-3-sonnet", "Anthropic"),
                ("claude-3-haiku", "Anthropic"),
                ("claude-2.1", "Anthropic"),
            ]
        elif req.openai_api_key and not req.anthropic_api_key and not req.custom_openai_base_url:
            # Standard OpenAI models
            models_to_test = [
                ("gpt-4o", "OpenAI"),
                ("gpt-4o-mini", "OpenAI"),
                ("gpt-4-turbo", "OpenAI"),
                ("gpt-4", "OpenAI"),
                ("gpt-3.5-turbo", "OpenAI"),
                ("o1-preview", "OpenAI"),
                ("o1-mini", "OpenAI"),
            ]
        elif detected_provider == "openai_compatible":
            # Generic OpenAI-compatible models
            models_to_test = [
                ("gpt-4o", "OpenAI Compatible"),
                ("gpt-4o-mini", "OpenAI Compatible"),
                ("gpt-4", "OpenAI Compatible"),
                ("gpt-3.5-turbo", "OpenAI Compatible"),
                ("llama-3.1-70b", "OpenAI Compatible"),
                ("llama3-70b", "OpenAI Compatible"),
                ("mixtral-8x7b", "OpenAI Compatible"),
                ("mistral-large", "OpenAI Compatible"),
                ("command-r-plus", "OpenAI Compatible"),
                ("command-r", "OpenAI Compatible"),
            ]
        else:
            # Default to common models if provider couldn't be determined
            # Check if we have specific keys to determine the provider
            if req.openai_api_key and not req.anthropic_api_key:
                # Likely OpenAI
                models_to_test = [
                    ("gpt-4o", "OpenAI"),
                    ("gpt-4o-mini", "OpenAI"),
                    ("gpt-4-turbo", "OpenAI"),
                    ("gpt-4", "OpenAI"),
                    ("gpt-3.5-turbo", "OpenAI"),
                    ("o1-preview", "OpenAI"),
                    ("o1-mini", "OpenAI"),
                ]
            elif req.anthropic_api_key and not req.openai_api_key:
                # Likely Anthropic
                models_to_test = [
                    ("claude-3-5-sonnet", "Anthropic"),
                    ("claude-3-opus", "Anthropic"),
                    ("claude-3-sonnet", "Anthropic"),
                    ("claude-3-haiku", "Anthropic"),
                ]
            elif req.custom_openai_base_url:
                # Custom endpoint - test generic models
                models_to_test = [
                    ("gpt-4o", "OpenAI Compatible"),
                    ("gpt-4o-mini", "OpenAI Compatible"),
                    ("llama-3.1-70b", "OpenAI Compatible"),
                    ("llama3-70b", "OpenAI Compatible"),
                    ("mixtral-8x7b", "OpenAI Compatible"),
                    ("mistral-large", "OpenAI Compatible"),
                    ("command-r-plus", "OpenAI Compatible"),
                    ("deepseek-coder", "OpenAI Compatible"),
                    ("qwen-max", "OpenAI Compatible"),
                    ("glm-4", "OpenAI Compatible"),
                ]
            else:
                # No specific keys - test a broad range but prioritize common ones
                models_to_test = [
                    ("gpt-4o", "OpenAI"),
                    ("gpt-4o-mini", "OpenAI"),
                    ("claude-3-5-sonnet", "Anthropic"),
                    ("gemini-1.5-pro", "Google"),
                    ("gemini-1.5-flash", "Google"),
                    ("deepseek-coder", "DeepSeek"),
                    ("deepseek-coder-v2", "DeepSeek"),
                    ("qwen-max", "Alibaba Cloud (Qwen)"),
                    ("glm-4", "Zhipu AI (ChatGLM)"),
                ]
        
        for model_name, provider in models_to_test:
            try:
                # Test if model is accessible
                result = await llm_gateway.chat(
                    messages=[{"role": "user", "content": "Hi"}],
                    model=model_name,
                    temperature=0.0,
                    max_tokens=5
                )
                
                # If we get a response, the model is available
                if result and result.get("content"):
                    # Use the determined provider based on endpoint
                    actual_provider = provider
                    if req.custom_openai_base_url and detected_provider != "unknown":
                        if detected_provider == "alibaba":
                            actual_provider = "Alibaba Cloud (Qwen)"
                        elif detected_provider == "zhipu":
                            actual_provider = "Zhipu AI (ChatGLM)"
                        elif detected_provider == "deepseek":
                            actual_provider = "DeepSeek"
                        elif detected_provider == "moonshot":
                            actual_provider = "Moonshot AI"
                        elif detected_provider == "baidu":
                            actual_provider = "Baidu (ERNIE Bot)"
                        elif detected_provider == "groq":
                            actual_provider = "Groq"
                        elif detected_provider == "openai_compatible":
                            actual_provider = "OpenAI Compatible"
                    
                    available_models.append({
                        "name": model_name,
                        "provider": actual_provider,
                        "status": "available"
                    })
            except Exception:
                # Model not available with current keys
                continue
                
    finally:
        # Always restore original keys and base URL
        if original_openai_key is not None:
            os.environ["OPENAI_API_KEY"] = original_openai_key
        else:
            os.environ.pop("OPENAI_API_KEY", None)
            
        if original_anthropic_key is not None:
            os.environ["ANTHROPIC_API_KEY"] = original_anthropic_key
        else:
            os.environ.pop("ANTHROPIC_API_KEY", None)
            
        if original_openai_base_url is not None:
            os.environ["OPENAI_BASE_URL"] = original_openai_base_url
        else:
            os.environ.pop("OPENAI_BASE_URL", None)
    
    return {"models": available_models}


# ===== Task Endpoints =====

@router.post("/api/tasks")
async def create_task(req: CreateTaskRequest):
    """Create and deploy a new task"""
    try:
        task = await orchestrator.create_task(
            title=req.title,
            description=req.description,
            task_type=req.task_type,
            team_id=req.team_id,
            collaboration_mode=req.collaboration_mode,
            model=req.model,
        )

        # Auto-deploy
        await orchestrator.deploy_task(task.id)

        return {
            "task_id": task.id,
            "title": task.title,
            "status": task.status.value,
            "message": "任务已创建并部署，Agent团队开始协作！",
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"创建任务失败: {str(e)}")


@router.get("/api/tasks")
async def list_tasks():
    """List all tasks"""
    tasks = orchestrator.list_tasks()
    return {
        "tasks": [
            {
                "id": t.id,
                "title": t.title,
                "status": t.status.value,
                "type": t.task_type.value,
                "created_at": t.created_at.isoformat(),
                "updated_at": t.updated_at.isoformat() if t.updated_at else t.created_at.isoformat(),
                "completed_at": t.completed_at.isoformat() if t.completed_at else None,
                "subtasks_count": len(t.subtasks),
                "messages_count": len(t.messages),
            }
            for t in tasks
        ]
    }


@router.get("/api/tasks/{task_id}")
async def get_task(task_id: str):
    """Get task details"""
    try:
        task = orchestrator.get_task(task_id)
        if not task:
            raise HTTPException(404, f"Task with id {task_id} not found")

        return {
            "id": task.id,
            "title": task.title,
            "description": task.description,
            "status": task.status.value,
            "type": task.task_type.value,
            "subtasks": [s.model_dump(mode="json") for s in task.subtasks],
            "messages": [m.model_dump(mode="json") for m in task.messages[-50:]],
            "result": task.result,
            "metrics": task.metrics,
            "created_at": task.created_at.isoformat(),
            "updated_at": task.updated_at.isoformat() if task.updated_at else task.created_at.isoformat(),
            "completed_at": task.completed_at.isoformat() if task.completed_at else None,
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error retrieving task: {str(e)}")


# ===== Agent Endpoints =====

@router.get("/api/agents")
async def list_agents():
    """List all agents and their states"""
    return {"agents": orchestrator.get_agent_states()}


@router.post("/api/agents")
async def create_agent(req: CreateAgentRequest, team_id: Optional[str] = None):
    """Create a new agent"""
    config = AgentConfig(
        name=req.name,
        role=req.role,
        avatar=req.avatar,
        color=req.color,
        personality=req.personality,
        model=req.model,
        temperature=req.temperature,
    )
    agent = orchestrator.add_agent_to_team(team_id or "default", config)
    return {"agent": agent.to_dict(), "message": f"Agent {req.name} 已创建！"}


@router.delete("/api/agents/{agent_id}")
async def delete_agent(agent_id: str):
    """Delete an agent"""
    orchestrator.remove_agent(agent_id)
    return {"message": "Agent 已删除"}


# ===== Team Endpoints =====

@router.get("/api/teams/templates")
async def get_team_templates():
    """Get predefined team templates"""
    templates = {}
    for key, template in TEAM_TEMPLATES.items():
        templates[key] = {
            "name": template["name"],
            "description": template["description"],
            "industry": template["industry"],
            "agents_count": len(template["agents"]),
            "agents": [
                {"name": a.name, "role": a.role.value, "avatar": a.avatar}
                for a in template["agents"]
            ],
        }
    return {"templates": templates}


@router.post("/api/teams")
async def create_team(req: CreateTeamRequest):
    """Create a custom team"""
    config = TeamConfig(
        name=req.name,
        description=req.description,
        industry=req.industry,
        agents=req.agents,
        collaboration_mode=req.collaboration_mode,
        model=req.model,
    )
    team_id = orchestrator.create_team(config)

    # Add agents
    for agent_config in config.agents:
        orchestrator.add_agent_to_team(team_id, agent_config)

    return {"team_id": team_id, "message": f"团队 '{req.name}' 已创建！"}


# ===== WebSocket =====

class ConnectionManager:
    """WebSocket connection manager"""

    def __init__(self):
        self.active_connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)

    async def broadcast(self, event: str, data: dict):
        message = json.dumps({
            "event": event,
            "data": data,
            "timestamp": datetime.now().isoformat(),
        }, default=str, ensure_ascii=False)
        disconnected = []
        for connection in self.active_connections[:]:
            try:
                await connection.send_text(message)
            except Exception as e:
                print(f"WebSocket broadcast error: {e}")
                disconnected.append(connection)
        
        # Remove disconnected connections
        for connection in disconnected:
            if connection in self.active_connections:
                self.active_connections.remove(connection)


ws_manager = ConnectionManager()


# Wire up orchestrator events to WebSocket broadcast
async def on_orchestrator_event(event: str, data: dict):
    await ws_manager.broadcast(event, data)


orchestrator.on_event(on_orchestrator_event)


@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await ws_manager.connect(websocket)
    try:
        # Send initial state
        await websocket.send_text(json.dumps({
            "event": "connected",
            "data": {
                "agents": orchestrator.get_agent_states(),
                "tasks": [
                    {"id": t.id, "title": t.title, "status": t.status.value}
                    for t in orchestrator.list_tasks()
                ],
            },
            "timestamp": datetime.now().isoformat(),
        }, default=str, ensure_ascii=False))

        # Keep connection alive
        while True:
            data = await websocket.receive_text()
            # Handle client messages if needed
            msg = json.loads(data)
            if msg.get("type") == "ping":
                await websocket.send_text(json.dumps({"event": "pong"}))

    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)


# ===== Export Endpoints =====

@router.get("/api/export-center")
async def get_export_center():
    """Get all exported tasks from the export center"""
    # Access the export center from orchestrator
    if hasattr(orchestrator, '_export_center'):
        exports = list(orchestrator._export_center.values())
        # Sort by date descending (most recent first)
        # Convert date strings to datetime objects for proper sorting
        from datetime import datetime
        def parse_date(date_str):
            try:
                return datetime.strptime(date_str, "%Y-%m-%d %H:%M:%S")
            except ValueError:
                # If parsing fails, return a very old date
                return datetime.min
        
        exports.sort(key=lambda x: parse_date(x['date']), reverse=True)
        return {"exports": exports}
    else:
        return {"exports": []}


@router.delete("/api/export-center/{export_id}")
async def delete_export(export_id: str):
    """Delete an exported task from the export center"""
    if hasattr(orchestrator, '_export_center') and export_id in orchestrator._export_center:
        del orchestrator._export_center[export_id]
        return {"message": "Export deleted successfully"}
    else:
        raise HTTPException(status_code=404, detail="Export not found")


from fastapi.responses import PlainTextResponse, JSONResponse, Response

@router.get("/api/tasks/{task_id}/export")
async def export_task(task_id: str, format: str = "txt"):
    """Export task result as final product"""
    task = orchestrator.get_task(task_id)
    if not task:
        raise HTTPException(404, "Task not found")
    if not task.result:
        raise HTTPException(400, "Task has no result yet")

    # 根据任务类型调整文件名
    if task.task_type == TaskType.CONTRACT:
        # 合同类型 - 生成合同文件
        filename = f"{task.title.replace('/', '-').replace(':', '-')}_contract.{format}"
    elif task.task_type == TaskType.GAME_DEVELOPMENT:
        # 游戏开发 - 生成游戏相关文件
        filename = f"{task.title.replace('/', '-').replace(':', '-')}_game.{format}"
    elif task.task_type == TaskType.SOFTWARE_DEVELOPMENT:
        # 软件开发 - 生成软件相关文件
        filename = f"{task.title.replace('/', '-').replace(':', '-')}_software.{format}"
    elif task.task_type == TaskType.REPORT:
        # 报告类型 - 生成报告文件
        filename = f"{task.title.replace('/', '-').replace(':', '-')}_report.{format}"
    elif task.task_type == TaskType.ANALYSIS:
        # 分析类型 - 生成分析文件
        filename = f"{task.title.replace('/', '-').replace(':', '-')}_analysis.{format}"
    elif task.task_type == TaskType.CREATIVE:
        # 创意类型 - 生成创意文件
        filename = f"{task.title.replace('/', '-').replace(':', '-')}_creative.{format}"
    else:
        # 其他类型 - 使用默认命名
        filename = f"{task.title.replace('/', '-').replace(':', '-')}.{format}"
    
    if format == "txt":
        content = task.result
        return PlainTextResponse(
            content=content,
            headers={
                "Content-Disposition": f"attachment; filename*=UTF-8''{filename}",
                "Access-Control-Expose-Headers": "Content-Disposition"
            }
        )
    elif format == "json":
        # Include complete task information in JSON export
        content = {
            "title": task.title,
            "description": task.description,
            "status": task.status.value,
            "result": task.result,  # 这是最终的成品内容
            "subtasks": [s.model_dump(mode="json") for s in task.subtasks],
            "metrics": task.metrics,
            "created_at": task.created_at.isoformat(),
            "updated_at": task.updated_at.isoformat() if task.updated_at else task.created_at.isoformat(),
            "completed_at": task.completed_at.isoformat() if task.completed_at else None,
            "task_type": task.task_type.value,
            "collaboration_mode": task.collaboration_mode.value,
            "team_id": task.team_id,
            "messages_count": len(task.messages),
        }
        return JSONResponse(
            content=content,
            headers={
                "Content-Disposition": f"attachment; filename*=UTF-8''{filename}",
                "Access-Control-Expose-Headers": "Content-Disposition"
            }
        )
    elif format == "md":
        # Format the result as markdown with additional context
        content = f"# {task.title}\n\n"
        content += f"**描述**: {task.description}\n\n"
        content += f"**状态**: {task.status.value}\n\n"
        content += f"**任务类型**: {task.task_type.value}\n\n"
        content += f"**协作模式**: {task.collaboration_mode.value}\n\n"
        if task.created_at:
            content += f"**创建时间**: {task.created_at.strftime('%Y-%m-%d %H:%M:%S')}\n\n"
        if task.completed_at:
            content += f"**完成时间**: {task.completed_at.strftime('%Y-%m-%d %H:%M:%S')}\n\n"
        
        content += f"## 最终成品\n\n{task.result}\n\n"  # 强调这是最终成品
        
        if task.subtasks:
            content += "## 制作过程概览\n\n"  # 改名为制作过程概览，强调这是过程而非最终产品
            for i, subtask in enumerate(task.subtasks, 1):
                content += f"### {i}. {subtask.title}\n"
                content += f"**状态**: {subtask.status.value}\n"
                content += f"**负责人**: {subtask.assigned_to or '未分配'}\n"
                content += f"**描述**: {subtask.description}\n"
                if subtask.result:
                    content += f"**结果**: {subtask.result}\n"
                content += "\n"
        
        return Response(
            content=content,
            media_type="text/markdown",
            headers={
                "Content-Disposition": f"attachment; filename*=UTF-8''{filename}",
                "Access-Control-Expose-Headers": "Content-Disposition"
            }
        )
    else:
        # Default to txt format
        content = task.result
        return PlainTextResponse(
            content=content,
            headers={
                "Content-Disposition": f"attachment; filename*=UTF-8''{filename}",
                "Access-Control-Expose-Headers": "Content-Disposition"
            }
        )


# ===== Health & Stats =====

@router.get("/api/health")
async def health():
    """Health check"""
    return {
        "status": "ok",
        "agents": len(orchestrator.agents),
        "tasks": len(orchestrator.tasks),
        "active_loops": len(orchestrator._active_loops),
    }


@router.get("/api/stats")
async def stats():
    """Dashboard statistics"""
    agents = list(orchestrator.agents.values())
    tasks = orchestrator.list_tasks()
    return {
        "agents_total": len(agents),
        "agents_active": sum(1 for a in agents if a.status not in (AgentStatus.IDLE, AgentStatus.DONE)),
        "tasks_total": len(tasks),
        "tasks_completed": sum(1 for t in tasks if t.status == TaskStatus.COMPLETED),
        "tasks_executing": sum(1 for t in tasks if t.status == TaskStatus.EXECUTING),
        "total_llm_requests": sum(a.metrics.llm_requests for a in agents),
        "total_tokens": sum(a.metrics.tokens_total for a in agents),
        "total_cost_usd": sum(a.metrics.cost_usd for a in agents),
    }


# ===== Config Management =====

@router.get("/api/config")
async def get_config():
    """Get current configuration"""
    return {
        "openai_api_key": settings.OPENAI_API_KEY if settings.OPENAI_API_KEY else "",
        "anthropic_api_key": settings.ANTHROPIC_API_KEY if settings.ANTHROPIC_API_KEY else "",
        "default_model": settings.DEFAULT_MODEL,
        "database_url": settings.DATABASE_URL,
        "redis_url": settings.REDIS_URL,
        "max_agents_per_team": settings.MAX_AGENTS_PER_TEAM,
        "agent_max_tokens": settings.AGENT_MAX_TOKENS,
        "agent_temperature": settings.AGENT_TEMPERATURE,
        "custom_openai_base_url": settings.OPENAI_BASE_URL if hasattr(settings, 'OPENAI_BASE_URL') else "",
    }


@router.post("/api/config")
async def update_config(req: ConfigRequest):
    """Update configuration"""
    try:
        # Update settings object
        if req.openai_api_key is not None:
            settings.OPENAI_API_KEY = req.openai_api_key
            os.environ["OPENAI_API_KEY"] = req.openai_api_key
        
        if req.anthropic_api_key is not None:
            settings.ANTHROPIC_API_KEY = req.anthropic_api_key
            os.environ["ANTHROPIC_API_KEY"] = req.anthropic_api_key
        
        if req.default_model is not None:
            settings.DEFAULT_MODEL = req.default_model
        
        if req.database_url is not None:
            settings.DATABASE_URL = req.database_url
        
        if req.redis_url is not None:
            settings.REDIS_URL = req.redis_url
        
        if req.max_agents_per_team is not None:
            settings.MAX_AGENTS_PER_TEAM = req.max_agents_per_team
        
        if req.agent_max_tokens is not None:
            settings.AGENT_MAX_TOKENS = req.agent_max_tokens
        
        if req.agent_temperature is not None:
            settings.AGENT_TEMPERATURE = req.agent_temperature

        if req.custom_openai_base_url is not None:
            settings.OPENAI_BASE_URL = req.custom_openai_base_url
            os.environ["OPENAI_BASE_URL"] = req.custom_openai_base_url

        # Write to .env file
        env_vars = {
            "OPENAI_API_KEY": settings.OPENAI_API_KEY or "",
            "ANTHROPIC_API_KEY": settings.ANTHROPIC_API_KEY or "",
            "DEFAULT_MODEL": settings.DEFAULT_MODEL,
            "DATABASE_URL": settings.DATABASE_URL,
            "REDIS_URL": settings.REDIS_URL,
            "MAX_AGENTS_PER_TEAM": str(settings.MAX_AGENTS_PER_TEAM),
            "AGENT_MAX_TOKENS": str(settings.AGENT_MAX_TOKENS),
            "AGENT_TEMPERATURE": str(settings.AGENT_TEMPERATURE),
            "OPENAI_BASE_URL": settings.OPENAI_BASE_URL if hasattr(settings, 'OPENAI_BASE_URL') else "",
        }
        
        # Read existing .env file
        env_path = ".env"
        if os.path.exists(env_path):
            with open(env_path, "r", encoding="utf-8") as f:
                lines = f.readlines()
        else:
            lines = []
        
        # Update or add variables
        updated_lines = []
        existing_keys = set()
        
        for line in lines:
            if "=" in line and not line.strip().startswith("#"):
                key = line.split("=")[0].strip()
                if key in env_vars:
                    updated_lines.append(f"{key}={env_vars[key]}\n")
                    existing_keys.add(key)
                else:
                    updated_lines.append(line)
            else:
                updated_lines.append(line)
        
        # Add new variables that weren't in the file
        for key, value in env_vars.items():
            if key not in existing_keys:
                updated_lines.append(f"{key}={value}\n")
        
        # Write back to .env
        with open(env_path, "w", encoding="utf-8") as f:
            f.writelines(updated_lines)

        return {"message": "Configuration updated successfully"}
    except Exception as e:
        print(f"Error updating config: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to update configuration: {str(e)}")
