"""LLM Gateway — unified interface for all LLM providers"""
import asyncio
import time
import json
import os
from typing import AsyncGenerator, Optional, Dict, Any, List
from datetime import datetime

# Try litellm first, fall back to direct OpenAI, then demo mode
try:
    import litellm
    LITELLM_AVAILABLE = True
except ImportError:
    LITELLM_AVAILABLE = False

try:
    import openai
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False

from app.core.config import settings


class LLMGateway:
    """Unified LLM interface with fallback to demo mode"""

    def __init__(self):
        self.demo_mode = False
        if not LITELLM_AVAILABLE and not OPENAI_AVAILABLE:
            print("⚠️  No LLM library found. Running in DEMO MODE.")
            self.demo_mode = True
        elif LITELLM_AVAILABLE:
            litellm.set_verbose = False

    async def chat(
        self,
        messages: List[Dict[str, str]],
        model: str = "gpt-4o",
        temperature: float = 0.7,
        max_tokens: int = 4096,
        stream: bool = False,
    ) -> Dict[str, Any]:
        """Send chat completion request"""
        # Use configured default model if none provided
        if model is None:
            model = settings.DEFAULT_MODEL or "gpt-4o"
            
        if self.demo_mode:
            return await self._demo_response(messages, model)

        start = time.time()

        try:
            if LITELLM_AVAILABLE:
                # Use custom base URL if provided in environment
                custom_base_url = os.getenv("OPENAI_BASE_URL")
                litellm_args = {
                    "model": model,
                    "messages": messages,
                    "temperature": temperature,
                    "max_tokens": max_tokens,
                    "stream": False,
                    "timeout": 60.0,  # 60秒超时
                }
                
                # Add custom base URL if available
                if custom_base_url:
                    litellm_args["base_url"] = custom_base_url
                    
                # 设置API密钥
                if settings.OPENAI_API_KEY:
                    os.environ["OPENAI_API_KEY"] = settings.OPENAI_API_KEY
                if settings.ANTHROPIC_API_KEY:
                    os.environ["ANTHROPIC_API_KEY"] = settings.ANTHROPIC_API_KEY
                # 设置自定义API基础URL
                if settings.CUSTOM_OPENAI_BASE_URL:
                    os.environ["OPENAI_BASE_URL"] = settings.CUSTOM_OPENAI_BASE_URL
                
                response = await litellm.acompletion(**litellm_args)
                latency_ms = (time.time() - start) * 1000
                return {
                    "content": response.choices[0].message.content,
                    "model": response.model,
                    "tokens_input": response.usage.prompt_tokens,
                    "tokens_output": response.usage.completion_tokens,
                    "tokens_total": response.usage.total_tokens,
                    "cost": getattr(response, "_hidden_params", {}).get("response_cost", 0) or 0,
                    "latency_ms": latency_ms,
                }
            elif OPENAI_AVAILABLE:
                # Use custom base URL if provided in environment
                custom_base_url = os.getenv("OPENAI_BASE_URL")
                client_kwargs = {}
                if custom_base_url:
                    client_kwargs["base_url"] = custom_base_url
                
                # 确保API密钥被设置
                if settings.OPENAI_API_KEY:
                    client_kwargs["api_key"] = settings.OPENAI_API_KEY
                
                client = openai.AsyncOpenAI(**client_kwargs)
                response = await client.chat.completions.create(
                    model=model,
                    messages=messages,
                    temperature=temperature,
                    max_tokens=max_tokens,
                )
                latency_ms = (time.time() - start) * 1000
                usage = response.usage
                return {
                    "content": response.choices[0].message.content,
                    "model": response.model,
                    "tokens_input": usage.prompt_tokens if usage else 0,
                    "tokens_output": usage.completion_tokens if usage else 0,
                    "tokens_total": usage.total_tokens if usage else 0,
                    "cost": 0,
                    "latency_ms": latency_ms,
                }
        except Exception as e:
            print(f"LLM call failed: {e}. Falling back to demo mode.")
            return await self._demo_response(messages, model)

    async def chat_stream(
        self,
        messages: List[Dict[str, str]],
        model: str = "gpt-4o",
        temperature: float = 0.7,
        max_tokens: int = 4096,
    ) -> AsyncGenerator[str, None]:
        """Stream chat completion"""
        # Use configured default model if none provided
        if model is None:
            model = settings.DEFAULT_MODEL
            
        if self.demo_mode:
            async for chunk in self._demo_stream(messages):
                yield chunk
            return

        try:
            if LITELLM_AVAILABLE:
                response = await litellm.acompletion(
                    model=model,
                    messages=messages,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    stream=True,
                )
                async for chunk in response:
                    delta = chunk.choices[0].delta
                    if delta and delta.content:
                        yield delta.content
            elif OPENAI_AVAILABLE:
                client = openai.AsyncOpenAI()
                response = await client.chat.completions.create(
                    model=model,
                    messages=messages,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    stream=True,
                )
                async for chunk in response:
                    delta = chunk.choices[0].delta
                    if delta and delta.content:
                        yield delta.content
        except Exception as e:
            print(f"LLM stream failed: {e}")
            async for chunk in self._demo_stream(messages):
                yield chunk

    async def _demo_response(self, messages: List[Dict[str, str]], model: str) -> Dict[str, Any]:
        """Generate demo responses when no LLM is available"""
        await asyncio.sleep(0.5 + len(str(messages)) * 0.0001)  # Simulate latency

        last_msg = messages[-1]["content"] if messages else ""
        system = messages[0]["content"] if messages and messages[0]["role"] == "system" else ""

        # Generate contextual demo response based on system prompt
        if "leader" in system.lower() or "负责人" in system or "协调" in system:
            content = self._demo_leader_response(last_msg)
        elif "writer" in system.lower() or "撰写" in system or "写作" in system:
            content = self._demo_writer_response(last_msg)
        elif "researcher" in system.lower() or "调研" in system or "分析" in system:
            content = self._demo_researcher_response(last_msg)
        elif "developer" in system.lower() or "开发" in system or "编程" in system:
            content = self._demo_developer_response(last_msg)
        elif "tester" in system.lower() or "测试" in system:
            content = self._demo_tester_response(last_msg)
        else:
            content = f"收到任务：{last_msg[:100]}... 正在分析处理中。"

        tokens_in = len(last_msg) // 4
        tokens_out = len(content) // 4

        return {
            "content": content,
            "model": f"{model} (demo)",
            "tokens_input": tokens_in,
            "tokens_output": tokens_out,
            "tokens_total": tokens_in + tokens_out,
            "cost": 0,
            "latency_ms": 500,
        }

    async def _demo_stream(self, messages: List[Dict[str, str]]) -> AsyncGenerator[str, None]:
        """Demo streaming"""
        resp = await self._demo_response(messages, "demo")
        words = resp["content"].split()
        for word in words:
            yield word + " "
            await asyncio.sleep(0.03)

    def _demo_leader_response(self, msg: str) -> str:
        return f"""任务分析完成。根据需求描述，我将任务拆解如下：

**任务拆解方案：**
1. **需求分析** — 深入理解任务目标和交付要求
2. **信息收集** — 收集相关资料、数据和参考案例
3. **内容创作** — 基于收集的信息进行核心内容创作
4. **质量审核** — 检查内容质量、逻辑一致性和完整性
5. **格式优化** — 统一格式、排版、图表优化
6. **导出交付** — 生成最终交付物

各Agent请按分配开始执行。Writer负责内容创作，Researcher负责信息收集。完成后向我汇报。"""

    def _demo_writer_response(self, msg: str) -> str:
        return f"""收到任务指令，开始内容创作。

**当前进度：**
- ✅ 大纲结构已确认
- ✅ 第一章「背景与概述」已完成（约800字）
- ⏳ 第二章「核心分析」撰写中
- ○ 第三章「结论与建议」待开始

**内容预览：**
> 随着技术的快速发展，该领域正经历前所未有的变革。
> 根据最新行业数据，市场规模在过去三年保持了年均25%以上的增长率，
> 预计到2026年将达到新的高度...

继续撰写中，请稍候。"""

    def _demo_researcher_response(self, msg: str) -> str:
        return f"""数据收集完毕！以下是关键发现：

**📊 核心数据汇总：**
- 全球市场规模：2024年达到 $5,200亿（同比增长32%）
- 年复合增长率（CAGR）：28.5%（2020-2024）
- Top 5 企业市场份额：占比约 45%
- 投融资情况：2024年Q1-Q3融资总额 $480亿

**📈 趋势洞察：**
1. 技术成熟度持续提升，落地场景加速扩展
2. 企业级应用成为主要增长驱动力
3. 监管框架逐步完善，合规成为竞争壁垒
4. 人才缺口仍然显著，约为需求的40%

所有数据已附带来源标注，可直接引用。"""

    def _demo_developer_response(self, msg: str) -> str:
        return f"""代码开发进度汇报：

**✅ 已完成功能模块：**
- 用户认证系统（注册/登录/JWT）
- 数据库模型设计与迁移
- RESTful API 路由框架
- 前端基础组件库搭建

**⏳ 开发中：**
- 核心业务逻辑实现
- 前端页面与API对接

**代码片段预览：**
```python
@app.post("/api/v1/items")
async def create_item(item: ItemCreate, db: Session = Depends(get_db)):
    db_item = Item(**item.dict())
    db.add(db_item)
    await db.commit()
    return {"status": "success", "data": db_item}
```

继续编码中..."""

    def _demo_tester_response(self, msg: str) -> str:
        return f"""测试报告：

**🧪 测试覆盖情况：**
- 单元测试：通过 42/45（93.3%）
- 集成测试：通过 18/20（90.0%）
- E2E测试：通过 8/10（80.0%）

**🐛 发现的问题：**
1. ⚠️ 高优先级：用户并发登录时Token可能冲突
2. 🔵 中优先级：分页查询在边界条件下返回空数组
3. ⚪ 低优先级：日期格式在Safari浏览器下显示异常

**建议：** 问题1需要立即修复，其余可在迭代中处理。"""


# Singleton
llm_gateway = LLMGateway()
