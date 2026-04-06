# HR 智能平台

基于 CrewAI 多智能体框架 + LobeChat 前端的 AI 驱动 HR 智能平台。

## 架构

```
用户端 (LobeChat) <---> 智能体核心层 (CrewAI) <---> 网关层 (FastAPI) <---> HR 系统
管理端 (Vue Admin) <--——————————————————————————————> 网关层 (FastAPI)
```

## 目录

| 目录 | 说明 |
|------|------|
| `frontend/lobe-chat/` | 用户对话端 (LobeChat) |
| `frontend/admin-dashboard/` | 管理后台 (Vue3 + Element Plus) |
| `agent-core/` | 智能体核心 (CrewAI + LangChain) |
| `gateway/` | 统一数据网关 (FastAPI) |
| `docker/` | 部署配置 |
| `docs/` | 方案文档 |

## 核心模块

- **三层记忆架构**: ConversationMemory (Redis) + EmployeeMemory (MySQL) + OrganizationMemory (向量DB)
- **安全中间件**: AgentSafetyMiddleware (禁止操作硬拦截 + 敏感操作用户确认)
- **工作流引擎**: YAML 驱动的多步骤编排 (条件分支/并行/用户确认)
- **动态能力发现**: 根据用户角色返回可用智能体列表
- **错误降级**: 熔断器 + 缓存兜底 + 重试策略

## 快速开始

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 配置环境变量
cp .env.example .env

# 3. 启动网关
uvicorn gateway.main:app --reload --port 8080

# 4. 启动前端 (开发模式)
cd frontend/admin-dashboard && npm install && npm run dev
```

## 技术栈

| 层级 | 技术 |
|------|------|
| 用户前端 | LobeChat (Next.js) |
| 管理后台 | Vue3 + Element Plus + Pinia |
| 智能体 | CrewAI + LangChain |
| 网关 | FastAPI + SQLAlchemy |
| 认证 | JWT + OAuth2 (SSO/飞书) |
| 缓存 | Redis |
| 数据库 | MySQL 8.0 |
| 向量DB | Milvus / pgvector |
| LLM | Kimi Code API / 内网模型 |
| 监控 | Prometheus + Grafana |

## 部署

```bash
cd docker
docker-compose up -d
```
