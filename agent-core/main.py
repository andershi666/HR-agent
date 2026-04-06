# -*- coding: utf-8 -*-
"""
HR 智能平台 - Agent Core 入口

基于 CrewAI 的多智能体核心，负责：
1. 智能体工厂（动态创建）
2. 工具注册
3. Crew 编排
4. 与 Gateway 的集成接口
"""

import os
import logging
from pathlib import Path
from typing import Dict, List, Optional, Any
from datetime import datetime

import yaml
from pydantic import BaseModel, Field

# CrewAI 核心
from crewai import Agent, Task, Crew, Process
from crewai.tools import BaseTool

# LangChain 相关
from langchain_openai import ChatOpenAI
from langchain_community.chat_models import ChatZhipuAI

# 本地模块
from memory import MemoryManager
from safety.middleware import AgentSafetyMiddleware
from workflow.engine import WorkflowEngine
from capabilities.discoverer import CapabilityDiscoverer
from visualization.event_bus import ToolExecutionEventBus

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class AgentConfig(BaseModel):
    """智能体配置模型"""
    name: str
    role: str
    goal: str
    backstory: str = ""
    tools: List[str] = Field(default_factory=list)
    verbose: bool = True
    max_iterations: int = 5
    allow_delegation: bool = False
    llm_model: str = "kimi"
    temperature: float = 0.7
    enabled: bool = True
    required_roles: List[str] = Field(default_factory=list)
    audit_level: str = "basic"


class HRAgentCore:
    """
    HR 智能平台核心引擎

    提供：
    - 智能体工厂（从 YAML 配置动态创建）
    - Crew 编排（多智能体协作）
    - 工具管理（注册、查找、执行）
    - 工作流执行
    - 记忆管理
    - 安全中间件集成
    """

    def __init__(self, config_path: Optional[str] = None):
        """
        初始化 Agent Core

        Args:
            config_path: 配置文件目录，默认使用项目根目录
        """
        self.config_path = Path(config_path) if config_path else Path(__file__).parent

        # 加载配置
        self._agents_config: Dict[str, AgentConfig] = {}
        self._tools_config: Dict[str, Any] = {}
        self._roles_config: Dict[str, Any] = {}
        self._workflows_config: Dict[str, Any] = {}

        # 运行时组件
        self._llm: Any = None
        self._tools: Dict[str, BaseTool] = {}
        self._agents: Dict[str, Agent] = {}
        self._crews: Dict[str, Crew] = {}

        # 服务组件
        self.memory_manager = MemoryManager()
        self.safety_middleware = AgentSafetyMiddleware()
        self.workflow_engine = WorkflowEngine()
        self.capability_discoverer = CapabilityDiscoverer()
        self.event_bus = ToolExecutionEventBus()

        # 初始化
        self._load_configurations()
        self._initialize_llm()
        self._register_tools()
        self._create_agents()

        logger.info("HR Agent Core 初始化完成")

    # ==================== 配置加载 ====================

    def _load_configurations(self) -> None:
        """加载所有配置文件"""
        config_dir = self.config_path / "config"

        # 加载 agents.yaml
        agents_file = config_dir / "agents.yaml"
        if agents_file.exists():
            with open(agents_file, "r", encoding="utf-8") as f:
                agents_data = yaml.safe_load(f)
                for agent_id, config in agents_data.get("agents", {}).items():
                    if config.get("enabled", True):
                        self._agents_config[agent_id] = AgentConfig(
                            name=config.get("name", agent_id),
                            role=config.get("role", ""),
                            goal=config.get("goal", ""),
                            backstory=config.get("backstory", ""),
                            tools=config.get("tools", []),
                            verbose=config.get("verbose", True),
                            max_iterations=config.get("max_iterations", 5),
                            allow_delegation=config.get("allow_delegation", False),
                            llm_model=config.get("llm_model", "kimi"),
                            temperature=config.get("temperature", 0.7),
                            enabled=config.get("enabled", True),
                            required_roles=config.get("required_roles", []),
                            audit_level=config.get("audit_level", "basic"),
                        )

        # 加载 tools.yaml
        tools_file = config_dir / "tools.yaml"
        if tools_file.exists():
            with open(tools_file, "r", encoding="utf-8") as f:
                self._tools_config = yaml.safe_load(f) or {}

        # 加载 roles.yaml
        roles_file = config_dir / "roles.yaml"
        if roles_file.exists():
            with open(roles_file, "r", encoding="utf-8") as f:
                self._roles_config = yaml.safe_load(f) or {}

        # 加载 workflows.yaml
        workflows_file = config_dir / "workflows.yaml"
        if workflows_file.exists():
            with open(workflows_file, "r", encoding="utf-8") as f:
                self._workflows_config = yaml.safe_load(f) or {}

        logger.info(f"加载配置: {len(self._agents_config)} 个智能体, {len(self._tools_config)} 个工具")

    def _initialize_llm(self) -> None:
        """初始化 LLM"""
        llm_provider = os.getenv("LLM_PROVIDER", "kimi")
        api_base = os.getenv("KIMI_API_BASE", "https://api.moonshot.cn/v1")
        api_key = os.getenv("KIMI_API_KEY", "")

        if llm_provider == "kimi":
            self._llm = ChatOpenAI(
                model=os.getenv("KIMI_MODEL", "moonshot-v1-8k"),
                api_key=api_key,
                base_url=api_base,
                temperature=0.7,
                max_tokens=2000,
            )
        elif llm_provider == "local":
            # 内网模型
            self._llm = ChatZhipuAI(
                model=os.getenv("LOCAL_MODEL", "glm-4"),
                api_key=os.getenv("LOCAL_API_KEY", "dummy"),
                base_url=os.getenv("LOCAL_API_BASE", "http://localhost:8000/v1"),
            )
        else:
            raise ValueError(f"不支持的 LLM Provider: {llm_provider}")

        logger.info(f"LLM 初始化完成: {llm_provider}")

    # ==================== 工具管理 ====================

    def _register_tools(self) -> None:
        """注册所有工具"""
        tools_registry = self._tools_config.get("tools", [])

        for tool_config in tools_registry:
            tool_name = tool_config.get("name")
            tool_class = tool_config.get("class")

            try:
                # 动态导入工具类
                if tool_class:
                    import importlib
                    module_path, class_name = tool_class.rsplit(".", 1)
                    module = importlib.import_module(module_path)
                    tool_instance = getattr(module, class_name)()
                    self._tools[tool_name] = tool_instance
                    logger.info(f"工具注册成功: {tool_name}")
            except Exception as e:
                logger.warning(f"工具注册失败 {tool_name}: {e}")

        logger.info(f"工具注册完成: {len(self._tools)} 个工具可用")

    def get_tool(self, name: str) -> Optional[BaseTool]:
        """获取指定工具"""
        return self._tools.get(name)

    def list_tools(self) -> List[str]:
        """列出所有可用工具"""
        return list(self._tools.keys())

    # ==================== 智能体工厂 ====================

    def _create_agents(self) -> None:
        """创建所有启用的智能体"""
        for agent_id, config in self._agents_config.items():
            if not config.enabled:
                continue

            # 获取智能体需要的工具
            agent_tools = []
            for tool_name in config.tools:
                tool = self.get_tool(tool_name)
                if tool:
                    agent_tools.append(tool)

            # 创建 CrewAI Agent
            agent = Agent(
                role=config.role,
                goal=config.goal,
                backstory=config.backstory or f"你是 {config.name}，专注于 {config.goal}",
                verbose=config.verbose,
                max_iterations=config.max_iterations,
                allow_delegation=config.allow_delegation,
                llm=self._llm,
                tools=agent_tools,
            )

            self._agents[agent_id] = agent
            logger.info(f"智能体创建成功: {agent_id} ({config.name})")

        logger.info(f"智能体创建完成: {len(self._agents)} 个智能体")

    def get_agent(self, agent_id: str) -> Optional[Agent]:
        """获取指定智能体"""
        return self._agents.get(agent_id)

    def list_agents(self) -> List[Dict[str, Any]]:
        """列出所有智能体"""
        return [
            {
                "id": agent_id,
                "name": config.name,
                "role": config.role,
                "tools": config.tools,
                "enabled": config.enabled,
            }
            for agent_id, config in self._agents_config.items()
        ]

    def create_agent(self, config: AgentConfig) -> Agent:
        """
        动态创建新智能体

        Args:
            config: 智能体配置

        Returns:
            创建的 Agent 实例
        """
        # 生成唯一 ID
        agent_id = config.name.lower().replace(" ", "_")

        # 获取工具
        agent_tools = []
        for tool_name in config.tools:
            tool = self.get_tool(tool_name)
            if tool:
                agent_tools.append(tool)

        # 创建 Agent
        agent = Agent(
            role=config.role,
            goal=config.goal,
            backstory=config.backstory,
            verbose=config.verbose,
            max_iterations=config.max_iterations,
            allow_delegation=config.allow_delegation,
            llm=self._llm,
            tools=agent_tools,
        )

        self._agents[agent_id] = agent
        self._agents_config[agent_id] = config

        logger.info(f"动态创建智能体: {agent_id}")
        return agent

    # ==================== Crew 编排 ====================

    def create_crew(
        self,
        crew_id: str,
        agents: List[Agent],
        tasks: List[Task],
        process: Process = Process.hierarchical,
        verbose: bool = True,
    ) -> Crew:
        """
        创建 Crew（多智能体协作）

        Args:
            crew_id: Crew 唯一标识
            agents: 参与协作的智能体列表
            tasks: 任务列表
            process: 协作模式 (sequential/hierarchical)
            verbose: 是否输出详细日志

        Returns:
            创建的 Crew 实例
        """
        crew = Crew(
            agents=agents,
            tasks=tasks,
            process=process,
            verbose=verbose,
            memory=self.memory_manager.get_crew_memory(),
        )

        self._crews[crew_id] = crew
        logger.info(f"Crew 创建成功: {crew_id}, 包含 {len(agents)} 个智能体")
        return crew

    def execute_crew(
        self,
        crew_id: str,
        user_input: str,
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        执行 Crew

        Args:
            crew_id: Crew ID
            user_input: 用户输入
            context: 上下文信息

        Returns:
            执行结果
        """
        if crew_id not in self._crews:
            raise ValueError(f"Crew 不存在: {crew_id}")

        crew = self._crews[crew_id]

        # 注入上下文到记忆
        if context:
            self.memory_manager.add_context(user_input, context)

        # 发布开始事件
        self.event_bus.publish_tool_start(
            tool_name=f"crew:{crew_id}",
            user_input=user_input,
        )

        try:
            # 执行 Crew
            result = crew.kickoff(inputs={"user_input": user_input})

            # 发布完成事件
            self.event_bus.publish_tool_end(
                tool_name=f"crew:{crew_id}",
                result=str(result),
            )

            return {
                "status": "success",
                "result": str(result),
                "crew_id": crew_id,
            }

        except Exception as e:
            logger.error(f"Crew 执行失败 {crew_id}: {e}")
            self.event_bus.publish_error(
                tool_name=f"crew:{crew_id}",
                error=str(e),
            )
            return {
                "status": "error",
                "error": str(e),
                "crew_id": crew_id,
            }

    # ==================== 工作流执行 ====================

    def execute_workflow(
        self,
        workflow_name: str,
        user_input: str,
        user_role: str,
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        执行场景化工作流

        Args:
            workflow_name: 工作流名称
            user_input: 用户输入
            user_role: 用户角色
            context: 上下文信息

        Returns:
            执行结果
        """
        return self.workflow_engine.execute(
            workflow_name=workflow_name,
            user_input=user_input,
            user_role=user_role,
            context=context or {},
            agent_core=self,
        )

    # ==================== 能力发现 ====================

    def get_capabilities(self, user_role: str) -> Dict[str, Any]:
        """
        获取用户角色可用的能力

        Args:
            user_role: 用户角色

        Returns:
            可用的智能体、工具、工作流列表
        """
        return self.capability_discoverer.discover(
            user_role=user_role,
            agents_config=self._agents_config,
            tools_config=self._tools_config,
            workflows_config=self._workflows_config,
        )

    # ==================== 安全检查 ====================

    def check_action(self, action: str, user_role: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        检查操作是否安全

        Args:
            action: 操作名称
            user_role: 用户角色
            context: 上下文

        Returns:
            检查结果
        """
        return self.safety_middleware.pre_action_check(
            action=action,
            user_role=user_role,
            context=context,
        )

    def request_confirmation(self, action: str, user_role: str, details: Dict[str, Any]) -> str:
        """
        请求用户确认

        Args:
            action: 操作名称
            user_role: 用户角色
            details: 操作详情

        Returns:
            确认 ID
        """
        return self.safety_middleware.request_confirmation(
            action=action,
            user_role=user_role,
            details=details,
        )

    # ==================== 记忆管理 ====================

    def add_conversation(self, conversation_id: str, role: str, content: str) -> None:
        """添加对话记录"""
        self.memory_manager.add_conversation(conversation_id, role, content)

    def get_conversation_history(self, conversation_id: str, limit: int = 20) -> List[Dict]:
        """获取对话历史"""
        return self.memory_manager.get_conversation(conversation_id, limit)

    def summarize_conversation(self, conversation_id: str) -> str:
        """生成对话摘要"""
        return self.memory_manager.summarize(conversation_id)

    # ==================== 健康检查 ====================

    def health_check(self) -> Dict[str, Any]:
        """健康检查"""
        return {
            "status": "healthy",
            "timestamp": datetime.now().isoformat(),
            "agents_count": len(self._agents),
            "tools_count": len(self._tools),
            "crews_count": len(self._crews),
            "llm_provider": os.getenv("LLM_PROVIDER", "kimi"),
        }


# ==================== 单例模式 ====================

_instance: Optional[HRAgentCore] = None


def get_agent_core(config_path: Optional[str] = None) -> HRAgentCore:
    """
    获取 Agent Core 单例

    Args:
        config_path: 配置文件目录

    Returns:
        HRAgentCore 实例
    """
    global _instance
    if _instance is None:
        _instance = HRAgentCore(config_path)
    return _instance


# ==================== 主入口 ====================

if __name__ == "__main__":
    # 测试初始化
    agent_core = HRAgentCore()

    # 输出健康状态
    print("\n=== HR Agent Core 健康检查 ===")
    health = agent_core.health_check()
    for key, value in health.items():
        print(f"  {key}: {value}")

    # 输出可用智能体
    print("\n=== 可用智能体 ===")
    for agent in agent_core.list_agents():
        print(f"  - {agent['name']} ({agent['role']})")

    # 输出可用工具
    print("\n=== 可用工具 ===")
    for tool in agent_core.list_tools():
        print(f"  - {tool}")
