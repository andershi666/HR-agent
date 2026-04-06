# HR 智能平台 - 完整架构方案 v3

> 基于 Agent First 模式，LobeChat 对话入口 + Vue Element Admin 管理后台
> CrewAI 多智能体 + FastAPI 统一网关 + 10+ 套现有 HR 系统

---

## 一、系统架构

### 1.1 五层架构总览

```
┌─────────────────────────────────────────────────────────────────────────┐
│  Layer 0: 管理后台 (Vue Element Admin)  ← 独立部署 (Nginx)               │
│                                                                         │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐      │
│  │ 监控仪表盘│ │ 智能体管理│ │ 工作流编排│ │ 工具管理  │ │ 适配器管理│      │
│  ├──────────┼──────────┼──────────┼──────────┼──────────┤      │
│  │ 知识库管理│ │ 对话历史  │ │ 权限管理  │ │ 审计日志  │ │ 系统设置  │      │
│  └──────────┘ └──────────┘ └──────────┘ └──────────┘ └──────────┘      │
└─────────────────────────────────┬───────────────────────────────────────┘
                                  │ /admin/api/v1/*
                                  ▼
┌─────────────────────────────────────────────────────────────────────────┐
│  Layer 1: 用户前端 (LobeChat)                                           │
│                                                                         │
│  ┌──────────┐ ┌──────────────┐ ┌─────────────┐ ┌───────────────┐       │
│  │多角色切换 │ │ 工具执行可视化│ │ 能力动态渲染 │ │ Example Query │       │
│  └──────────┘ └──────────────┘ └─────────────┘ └───────────────┘       │
└─────────────────────────────────┬───────────────────────────────────────┘
                                  │ /api/v1/* + SSE
                                  ▼
┌─────────────────────────────────────────────────────────────────────────┐
│  Layer 2: 智能体核心层 (CrewAI + LangChain)                              │
│                                                                         │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌───────────────────┐          │
│  │对话上下文 │ │ 工作流引擎│ │ 安全中间件│ │  三层记忆架构     │          │
│  │管理       │ │ (YAML驱动)│ │          │ │ Conv/Emp/Org     │          │
│  └──────────┘ └──────────┘ └──────────┘ └───────────────────┘          │
│  ┌──────────┐ ┌──────────┐ ┌──────────────────────────────┐            │
│  │动态能力  │ │ SSE事件  │ │       错误降级策略            │            │
│  │发现      │ │ 总线     │ │ (熔断/降级/重试)             │            │
│  └──────────┘ └──────────┘ └──────────────────────────────┘            │
└─────────────────────────────────┬───────────────────────────────────────┘
                                  │ HTTP
                                  ▼
┌─────────────────────────────────────────────────────────────────────────┐
│  Layer 3: 统一数据网关 (FastAPI)                                        │
│                                                                         │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐     │
│  │ 适配器   │ │ 权限控制  │ │ 数据脱敏  │ │ 审计日志  │ │ 可观测性  │     │
│  │ 模式     │ │ (RBAC)   │ │          │ │          │ │          │     │
│  └──────────┘ └──────────┘ └──────────┘ └──────────┘ └──────────┘     │
└─────────────────────────────────┬───────────────────────────────────────┘
                                  │ JDBC/REST
                                  ▼
┌─────────────────────────────────────────────────────────────────────────┐
│  Layer 4: 业务系统层 (现有 10+ Java+MySQL HR 系统)                       │
│                                                                         │
│  考勤 | 薪酬 | 绩效 | 招聘 | 培训 | 员工信息 | OA审批 | ...             │
└─────────────────────────────────────────────────────────────────────────┘
```

### 1.2 Agent First 请求处理链路

```
用户(LobeChat) ──自然语言──→ FastAPI网关
                              │
                              ├─→ 安全中间件: 权限预检 + AI操作边界判断
                              │     ├─ FORBIDDEN → 直接拒绝 + 审计日志
                              │     ├─ CONFIRM_REQUIRED → 注入确认节点
                              │     └─ ALLOW → 继续
                              │
                              ├─→ 能力发现: 路由到对应智能体
                              │
                              ├─→ 三层记忆: 加载上下文
                              │     ├─ ConversationMemory: 当前对话历史
                              │     ├─ EmployeeMemory: 员工偏好/未完成任务
                              │     └─ OrganizationMemory: 政策库/FAQ
                              │
                              ├─→ CrewAI引擎: 智能体推理 + 工具调用
                              │     ├─ 工作流引擎: YAML步骤编排
                              │     ├─ SSE事件流: 实时推送执行状态
                              │     └─ 错误降级: 超时/熔断/缓存兜底
                              │
                              └─→ 适配器层: 对接具体HR系统
                                    ├─ 数据脱敏
                                    ├─ 结果标准化
                                    └─ 审计记录

FastAPI网关 ──SSE流式──→ LobeChat
                     ├─ 对话文本 (Markdown)
                     └─ 可视化事件 (工具执行进度)
```

---

## 二、技术栈

| 层级 | 技术 | 版本 | 说明 |
|------|------|------|------|
| 用户前端 | LobeChat | latest | Agent First 对话入口 |
| 管理后台 | Vue3 + Element Plus + Pinia | Vue 3.4+ | 独立部署管理端 |
| 智能体框架 | CrewAI + LangChain | latest | YAML 配置驱动 |
| API 网关 | FastAPI + Uvicorn | Python 3.11+ | 异步高性能 |
| ORM | SQLAlchemy 2.0 | 2.0+ | 异步 ORM |
| 认证 | JWT + OAuth2 | - | SSO + 飞书双通道 |
| 缓存 | Redis | 7.0+ | 对话记忆 + 结果缓存 + Pub/Sub |
| 消息队列 | Redis Streams | - | 事件推送 |
| 向量数据库 | Milvus / pgvector | - | 组织知识 RAG |
| 数据库 | MySQL | 8.0+ | 员工记忆 + 审计日志 + 业务数据 |
| LLM(开发) | Kimi Code API | - | 开发调试 |
| LLM(生产) | 内网模型 | - | 私有化部署 |
| 监控 | Prometheus + Grafana | - | 指标采集 + 可视化 |
| 日志 | ELK Stack | - | 结构化日志 |
| 容器化 | Docker + Nginx | - | 部署编排 |

---

## 三、目录结构

```
crewAI/
├── docs/                                        # 方案文档
│   ├── architecture-v3.md                       # 完整架构方案（本文档）
│   ├── admin-design.md                          # 管理后台设计文档
│   ├── api-design.md                            # API 接口规范
│   └── security-policy.md                       # 安全策略文档
│
├── frontend/                                    # 前端
│   ├── lobe-chat/                               # 用户端 (LobeChat) ✅ 已集成
│   └── admin-dashboard/                         # 管理端 (Vue3 + Element Plus) ✅ 已实现
│       ├── src/
│       │   ├── api/                             # Admin API 客户端
│       │   │   └── modules/
│       │   │       ├── agents.ts                # Agent API ✅
│       │   │       ├── workflows.ts             # Workflow API ✅
│       │   │       └── tools.ts                # Tool API ✅
│       │   ├── components/                      # 通用组件
│       │   ├── layouts/                         # 布局
│       │   ├── router/                          # 路由
│       │   ├── stores/                          # Pinia 状态管理
│       │   └── views/                           # 页面视图 (10大模块)
│       │       ├── dashboard/                   # 监控仪表盘 ✅
│       │       ├── agents/                      # 智能体管理 ✅
│       │       │   ├── list.vue                 # Agent 列表页
│       │       │   └── editor.vue               # Agent 编辑页
│       │       ├── workflows/                   # 工作流管理 ✅
│       │       │   └── list.vue                 # Workflow 列表页
│       │       ├── tools/                       # 工具管理 ✅
│       │       │   └── list.vue                 # Tool 列表页
│       │       ├── adapters/                    # 适配器管理
│       │       ├── knowledge/                   # 知识库管理
│       │       ├── conversations/               # 对话历史
│       │       ├── permissions/                 # 权限管理
│       │       ├── audit/                       # 审计日志
│       │       └── settings/                    # 系统设置
│       ├── vite.config.ts                       # Vite 配置 (proxy: 8000)
│       ├── .env.development                     # 环境变量 (API: localhost:8000)
│       └── package.json
│
├── agent-core/                                  # 智能体核心 ✅
│   ├── config/                                  # 配置文件 ✅
│   │   ├── agents.yaml                          # 智能体配置 (10 个) ✅
│   │   ├── roles.yaml                           # 角色权限映射 ✅
│   │   ├── tools.yaml                           # 工具注册配置 (21 个) ✅
│   │   ├── workflows.yaml                       # 场景化工作流定义 (9 个) ✅
│   │   └── conversation_context.yaml            # 对话上下文配置 ✅
│   ├── memory/                                  # 三层记忆架构 (待实现)
│   │   ├── base.py                              # 记忆基类
│   │   ├── conversation_memory.py               # 对话记忆 (Redis)
│   │   ├── employee_memory.py                   # 员工档案记忆 (MySQL)
│   │   ├── organization_memory.py               # 组织知识记忆 (向量DB)
│   │   └── memory_manager.py                    # 记忆统一管理器
│   ├── safety/                                  # 安全中间件 (待实现)
│   │   ├── middleware.py                        # AgentSafetyMiddleware
│   │   ├── rules.py                             # 安全规则定义
│   │   └── confirmation_handler.py              # 用户确认处理器
│   ├── workflow/                                # 工作流引擎 (待实现)
│   │   ├── engine.py                            # YAML 驱动引擎
│   │   ├── executor.py                          # 步骤执行器
│   │   └── context.py                           # 工作流上下文
│   ├── capabilities/                            # 动态能力发现
│   │   ├── discoverer.py                        # 能力发现服务
│   │   └── models.py                            # 能力数据模型
│   ├── visualization/                           # 工具执行可视化
│   │   ├── event_bus.py                         # SSE 事件总线
│   │   ├── event_types.py                       # 事件类型定义
│   │   └── formatter.py                         # 事件格式化
│   ├── resilience/                              # 错误降级策略
│   │   ├── circuit_breaker.py                   # 熔断器
│   │   ├── fallback.py                          # 降级策略
│   │   └── retry.py                             # 重试策略
│   ├── agents/                                  # 智能体实现
│   │   ├── factory.py                           # 智能体工厂
│   │   └── predefined/                          # 预定义智能体
│   ├── tools/                                   # 工具实现
│   └── main.py                                  # 入口
│
├── gateway/                                     # 统一数据网关 ✅
│   ├── api/
│   │   ├── user/                                # 用户 API 路由组 ✅
│   │   │   ├── chat.py                          # 对话接口 ✅
│   │   │   ├── conversations.py                 # 会话管理 ✅
│   │   │   ├── capabilities.py                  # 能力发现 ✅
│   │   │   └── openai_compat.py                 # OpenAI 兼容接口 ✅
│   │   └── admin/                               # 管理 API 路由组 ✅
│   │       ├── __init__.py                      # 路由注册 ✅
│   │       ├── agents.py                        # 智能体管理 ✅ (CRUD + YAML)
│   │       ├── workflows.py                     # 工作流管理 ✅ (CRUD + YAML)
│   │       ├── tools.py                         # 工具管理 ✅ (只读 + YAML)
│   │       ├── adapters.py                      # 适配器管理
│   │       ├── knowledge.py                    # 知识库管理
│   │       ├── conversations.py                 # 对话历史
│   │       ├── permissions.py                  # 权限管理
│   │       ├── audit.py                         # 审计日志
│   │       ├── settings.py                     # 系统设置
│   │       └── dashboard.py                     # 监控指标
│   ├── core/
│   │   ├── auth.py                              # 统一认证 ✅
│   │   ├── config_manager.py                    # 配置管理器 ✅ (YAML读写)
│   │   ├── permissions.py                       # RBAC 权限
│   │   ├── desensitization.py                   # 数据脱敏
│   │   ├── audit.py                             # 审计日志
│   │   └── observability.py                     # 可观测性 ✅
│   ├── adapters/                                # HR 系统适配器
│   │   ├── base.py                              # 适配器基类
│   │   ├── attendance_adapter.py                # 考勤系统适配器
│   │   ├── payroll_adapter.py                   # 薪酬系统适配器
│   │   └── ...
│   └── main.py                                  # 网关入口 ✅
│
├── tests/                                       # 测试 ✅
│   ├── test_safety_middleware.py
│   ├── test_memory_architecture.py
│   ├── test_workflow_engine.py
│   ├── test_capabilities_discoverer.py
│   ├── test_circuit_breaker.py
│   └── test_integration.py                      # 集成测试 ✅
│
├── .env.example                                 # 环境变量模板 ✅
├── .env                                         # 环境变量 ✅
├── requirements.txt                             # Python 依赖 ✅
├── start_gateway.sh                            # Gateway 启动脚本 ✅
└── README.md                                    # 项目总览 ✅
```

---

## 四、当前实现状态 (2026-04-06)

### 4.1 已完成功能 ✅

#### 管理后台 (Admin Dashboard)
- ✅ **Vue 3 + Element Plus 前端框架**
  - 端口: 3000
  - 状态: 运行中
  - 访问: http://localhost:3000

- ✅ **智能体管理模块**
  - Agent 列表展示 (10 个 Agent)
  - Agent 创建/编辑/删除
  - Agent 详情查看
  - 启用/禁用状态切换
  - 测试功能

- ✅ **工具管理模块**
  - Tool 列表展示 (21 个工具)
  - 按类别筛选 (10 个类别)
  - Tool 详情查看
  - 工具测试功能

- ✅ **工作流管理模块**
  - Workflow 列表展示 (9 个工作流)
  - Workflow 详情查看
  - 执行记录查看

#### Gateway API (FastAPI)
- ✅ **管理端 API** (`/admin/api/v1/*`)
  - Agents CRUD API (增删改查)
  - Tools Read API (只读)
  - Workflows CRUD API (增删改查)
  - 健康检查接口

- ✅ **配置管理器** (`gateway/core/config_manager.py`)
  - YAML 文件读写
  - 文件锁保证并发安全
  - 自动备份机制
  - 单例模式实现

- ✅ **用户端 API** (`/api/v1/*`)
  - 对话接口
  - 会话管理
  - 能力发现
  - OpenAI 兼容接口

#### 配置文件 (YAML)
- ✅ `agents.yaml` - 10 个智能体配置
- ✅ `tools.yaml` - 21 个工具配置 (10 个类别)
- ✅ `workflows.yaml` - 9 个工作流配置
- ✅ `roles.yaml` - 角色权限映射
- ✅ `conversation_context.yaml` - 对话上下文配置

### 4.2 待实现功能 🔨

#### 高优先级
- 🔨 **数据持久化增强**
  - Agent 创建时的数据校验
  - Workflow 步骤验证
  - 配置文件版本管理

- 🔨 **认证系统**
  - JWT 认证恢复
  - 登录页面实现
  - 权限控制增强

- 🔨 **错误处理**
  - 前端错误提示优化
  - API 异常处理增强
  - 数据校验提示

#### 中优先级
- 🔨 **三层记忆架构**
  - ConversationMemory (Redis)
  - EmployeeMemory (MySQL)
  - OrganizationMemory (向量DB)

- 🔨 **安全中间件**
  - AI 操作边界控制
  - 用户确认机制
  - 审计日志记录

- 🔨 **工作流引擎**
  - YAML 驱动执行
  - 步骤编排
  - 条件分支

#### 低优先级
- 🔨 **可观测性**
  - Prometheus 指标
  - Grafana 仪表盘
  - ELK 日志系统

- 🔨 **适配器层**
  - HR 系统适配器
  - 数据脱敏
  - 结果标准化

### 4.3 技术债务

- ⚠️ **认证暂时禁用**: 所有 Admin API 的认证已暂时禁用，生产环境需要恢复
- ⚠️ **模拟数据**: 部分 API 使用模拟数据，需要连接真实数据源
- ⚠️ **错误降级**: 未实现熔断器和重试机制
- ⚠️ **性能优化**: 未进行压力测试和性能调优

---

## 五、核心模块设计

### 4.1 对话上下文管理

**设计思路**：使用有限状态机 (FSM) 管理每种业务场景的对话流转。

**场景状态机**：

| 场景 | 最大轮数 | 状态流转 | 自动摘要触发 |
|------|---------|---------|-------------|
| 入职办理 | 20轮 | init→info_collecting→it_preparing→training_pushing→summary→completed | 第15轮 |
| 请假申请 | 10轮 | init→intent_confirm→balance_check→draft_generating→user_confirm→submitted | 第8轮 |
| 薪资查询 | 5轮 | init→identity_verify→querying→result_display→end | 第4轮 |
| 招聘流程 | 30轮 | init→requirement→searching→screening→interview→offer→completed | 第25轮 |

### 4.2 工具执行可视化 (SSE 事件协议)

**事件类型**：

| 事件 | 方向 | 数据 | 前端渲染 |
|------|------|------|---------|
| `tool_start` | 后端→前端 | `{tool_name, description}` | "正在查询考勤系统..." |
| `tool_progress` | 后端→前端 | `{tool_name, progress: 0-100, step}` | 进度条 |
| `tool_complete` | 后端→前端 | `{tool_name, result_summary}` | 结果卡片 |
| `tool_error` | 后端→前端 | `{tool_name, error, suggestion}` | 错误提示 + 重试按钮 |
| `confirmation_request` | 后端→前端 | `{action, detail, confirm_text}` | 确认对话框 |

### 4.3 动态能力发现

```
GET /api/v1/agents/capabilities?role=employee
Authorization: Bearer <JWT>

Response:
{
  "agents": [
    {
      "id": "leave_assistant",
      "name": "请假助手",
      "description": "帮你处理请假、销假等事务",
      "icon": "calendar",
      "example_queries": ["我想请3天年假", "帮我查下还剩多少假期"],
      "available_tools": ["query_leave_balance", "draft_leave_request"]
    }
  ]
}
```

### 4.4 安全中间件

**双层防护**：

```
第一层: 硬拦截 (AI_FORBIDDEN)
├─ delete_employee      → AgentForbiddenError
├─ adjust_salary        → AgentForbiddenError
├─ bulk_operations      → AgentForbiddenError
└─ override_approval    → AgentForbiddenError

第二层: 运行时确认 (CONFIRMATION_REQUIRED)
├─ submit_approval      → 注入确认节点，等待用户操作
├─ send_notification    → 注入确认节点
├─ export_data          → 注入确认节点
├─ modify_employee_data → 注入确认节点
└─ [自定义规则]         → 可通过 roles.yaml 扩展
```

### 4.5 三层记忆架构

```
┌───────────────────────────────────────────┐
│  ConversationMemory (Redis, TTL 24h)      │
│  - 当前会话历史                            │
│  - 第 N 轮自动摘要压缩                     │
│  - 会话结束时生成最终摘要                  │
└───────────────┬───────────────────────────┘
                ↓ 会话结束时
┌───────────────▼───────────────────────────┐
│  EmployeeMemory (MySQL, 持久化)           │
│  - 员工查询偏好                            │
│  - 未完成任务                              │
│  - 重要事件提醒                            │
│  - 按 employee_id 索引                    │
└───────────────┬───────────────────────────┘
                ↓ 定期同步
┌───────────────▼───────────────────────────┐
│  OrganizationMemory (向量DB + 文档)        │
│  - 公司政策文档                            │
│  - HR 规章制度                            │
│  - 常见问答库 (FAQ)                        │
│  - HR 系统接口文档                         │
│  - RAG 检索增强                           │
└───────────────────────────────────────────┘
```

### 4.6 错误降级策略

| 故障场景 | 策略 | 用户体验 |
|---------|------|---------|
| LLM 超时 (30s) | 切换备用模型 | "正在切换到备用服务，请稍候..." |
| LLM 熔断 | 降级到规则引擎 | "当前 AI 服务不可用，已切换到规则模式" |
| HR 系统不可用 | 返回缓存数据 | "数据更新时间: 2小时前，可能非最新" |
| 网络异常 | 自动重试(3次) | "连接异常，正在重试 (1/3)..." |

---

## 五、认证与权限

### 5.1 双通道认证

```
公司员工 ──→ 公司统一 SSO ──→ JWT ──→ 网关 ──→ 角色: employee/hr/manager
外部候选人 ──→ 飞书登录 ──→ JWT ──→ 网关 ──→ 角色: candidate (受限)
系统管理员 ──→ 公司统一 SSO ──→ JWT + admin_scope ──→ Admin 后台
```

### 5.2 RBAC 角色权限矩阵

| 能力 | employee | hr | manager | admin |
|------|----------|-----|---------|-------|
| 查看自身信息 | ✅ | ✅ | ✅ | ✅ |
| 查看部门信息 | - | ✅ | ✅ | ✅ |
| 查看全公司 | - | - | ✅ | ✅ |
| 提交请假/审批 | ✅(草稿) | ✅ | ✅ | ✅ |
| 审批操作 | - | ✅ | ✅ | ✅ |
| AI 查询薪资 | ✅(自身) | ✅(部门) | ✅(全部) | ✅ |
| AI 导出数据 | ✅(需确认) | ✅(需确认) | ✅(需确认) | ✅ |
| 管理智能体 | - | - | - | ✅ |
| 管理工作流 | - | - | - | ✅ |
| 查看审计日志 | - | - | - | ✅ |
| 系统配置 | - | - | - | ✅ |

### 5.3 数据脱敏规则

| 数据类型 | 规则 | 示例 |
|---------|------|------|
| 手机号 | 前3后4明文 | `138****8888` |
| 身份证 | 前6后4明文 | `110101********1234` |
| 银行卡 | 后4位 | `****1234` |
| 薪资 | 范围展示 | `20k-30k` |
| 家庭住址 | 仅显示城市 | `北京市***` |
| 姓名(高管) | 仅显示姓氏 | `张**` |

---

## 六、监控与可观测性

### 6.1 三支柱

| 支柱 | 技术 | 用途 |
|------|------|------|
| Logs | JSON 结构化日志 → ELK | 问题排查、审计 |
| Metrics | Prometheus → Grafana | 实时监控、告警 |
| Tracing | OpenTelemetry | 请求全链路追踪 |

### 7.2 关键指标

| 指标 | 类型 | 告警阈值 |
|------|------|---------|
| 对话响应时间 P99 | Histogram | > 10s |
| LLM 调用成功率 | Gauge | < 95% |
| HR 系统可用率 | Gauge | < 99% |
| 活跃会话数 | Gauge | - |
| 安全拦截次数 | Counter | - |
| 工具调用延迟 P50 | Histogram | > 3s |

---

## 七、部署架构

```
                    ┌──────────────┐
                    │   Nginx      │
                    │  (反向代理)   │
                    └──────┬───────┘
                           │
              ┌────────────┼────────────┐
              ▼            ▼            ▼
        ┌──────────┐ ┌──────────┐ ┌──────────┐
        │ LobeChat │ │  Admin   │ │ 静态资源  │
        │ (Next.js)│ │ (Vue3)   │ │          │
        └──────────┘ └──────────┘ └──────────┘
                           │
              ┌────────────┼────────────┐
              ▼            ▼            ▼
        ┌──────────┐ ┌──────────┐ ┌──────────┐
        │ FastAPI  │ │ FastAPI  │ │ FastAPI  │
        │ Instance │ │ Instance │ │ Instance │
        └──────────┘ └──────────┘ └──────────┘
              │            │            │
              ▼            ▼            ▼
        ┌──────────────────────────────────┐
        │         Redis Cluster             │
        │   (缓存 + 会话 + Pub/Sub)        │
        └──────────────────────────────────┘
              │            │            │
              ▼            ▼            ▼
        ┌──────────────────────────────────┐
        │         MySQL (主从)              │
        │   (记忆 + 审计 + 业务数据)        │
        └──────────────────────────────────┘
              │
              ▼
        ┌──────────────────────────────────┐
        │     Milvus / pgvector            │
        │     (组织知识向量索引)             │
        └──────────────────────────────────┘
```

---

## 九、实施路线图

### 阶段一：基础框架（4周）✅ **已完成**

- ✅ FastAPI 网关骨架 + JWT 认证
- ✅ 配置管理器实现 (YAML 读写)
- ✅ Admin Dashboard 基础版 (Vue3 + Element Plus)
- ✅ 管理 API 实现 (Agents/Tools/Workflows CRUD)
- ✅ LobeChat 前端集成
- ✅ YAML 配置文件 (10 Agents / 21 Tools / 9 Workflows)

### 阶段二：核心引擎（6周）🔨 **进行中**

- 🔨 9 大场景智能体实现
- 🔨 工作流引擎 (YAML 驱动)
- 🔨 安全中间件 (AI 边界控制)
- 🔨 SSE 可视化事件流
- 🔨 三层记忆架构 (Redis/MySQL/向量DB)

### 阶段三：系统完善（4周）

- [ ] 全部 10+ 系统适配器
- [ ] 错误降级 + 熔断
- [ ] Admin 全部功能模块 (权限/审计/知识库)
- [ ] 监控告警体系 (Prometheus + Grafana)
- [ ] 性能调优

### 阶段四：上线运维（2周）

- [ ] 安全加固 (认证恢复 + 数据脱敏)
- [ ] 压力测试
- [ ] 文档完善
- [ ] 用户培训
- [ ] 正式上线

---

## 十、快速开始

### 10.1 本地开发环境

```bash
# 1. 启动 Gateway API (端口 8000)
cd /Users/xiaoguangshi/Documents/codebuddy/crewAI
PYTHONPATH=$(pwd) uvicorn gateway.main:app --host 0.0.0.0 --port 8000 --reload

# 2. 启动 Admin Dashboard (端口 3000)
cd frontend/admin-dashboard
npm run dev

# 3. 访问管理后台
open http://localhost:3000
```

### 10.2 API 文档

- Gateway API: http://localhost:8000/docs
- Health Check: http://localhost:8000/health

### 10.3 配置文件位置

```bash
# Agent 配置 (10 个)
/Users/xiaoguangshi/Documents/codebuddy/crewAI/agent-core/config/agents.yaml

# Tool 配置 (21 个，10 个类别)
/Users/xiaoguangshi/Documents/codebuddy/crewAI/agent-core/config/tools.yaml

# Workflow 配置 (9 个)
/Users/xiaoguangshi/Documents/codebuddy/crewAI/agent-core/config/workflows.yaml
```

---

## 十一、版本历史

- **v3.1 (2026-04-06)**: 完成 Admin Dashboard 基础功能，实现配置管理器和 YAML 持久化
- **v3.0 (2026-04-04)**: 初始架构设计，Agent First 模式
