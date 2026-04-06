# LobeChat 集成配置指南

**版本**: v1.1 (2026-04-06)  
**状态**: 前端已部署，集成待完善 🔨

---

## 一、当前集成状态 (2026-04-06)

### 1.1 已完成 ✅

- ✅ LobeChat 前端部署
  - 位置: `/Users/xiaoguangshi/Documents/codebuddy/crewAI/frontend/lobe-chat`
  - 技术栈: Next.js + React
  - 状态: 已集成到项目

- ✅ Gateway OpenAI 兼容接口
  - 端点: `/v1/chat/completions`
  - 文件: `gateway/api/user/openai_compat.py`
  - 状态: 基础实现完成

- ✅ 用户 API 路由
  - `/api/v1/chat` - 对话接口
  - `/api/v1/conversations` - 会话管理
  - `/api/v1/capabilities` - 能力发现

### 1.2 待实现 🔨

- 🔨 **完整的 SSE 流式协议**
  - 工具执行可视化
  - 实时状态推送
  - 确认流程对接

- 🔨 **Agent First 对话模式**
  - 多智能体路由
  - 上下文管理
  - 工作流编排

- 🔨 **三层记忆架构**
  - ConversationMemory (Redis)
  - EmployeeMemory (MySQL)
  - OrganizationMemory (向量DB)

---

## 二、配置方式

### 2.1 自定义 Agent 模型接入（推荐）

在 LobeChat 的「设置」->「语言模型」中添加自定义 OpenAI 兼容模型：

| 配置项 | 值 | 状态 |
|--------|-----|------|
| API 代理地址 | `http://localhost:8000/v1/chat/completions` | ✅ |
| API Key | `lobe-chat`（任意值） | ✅ |
| 模型名称 | `hr-agent` | ✅ |

### 2.2 Docker 部署配置

在 `docker-compose.yml` 中添加 LobeChat 服务：

```yaml
services:
  lobe-chat:
    image: lobehub/lobe-chat:latest
    container_name: lobe-chat
    ports:
      - "3210:3210"
    environment:
      - OPENAI_API_KEY=lobe-chat
      - OPENAI_PROXY_URL=http://gateway:8000/v1/chat/completions
      - CUSTOM_MODELS=-all,+hr-agent
      - PLUGINS=hr-tools
    volumes:
      - ./lobe-chat/data:/app/data
    depends_on:
      - gateway
    networks:
      - hr-platform
```

### 2.3 环境变量

| 变量名 | 说明 | 默认值 | 状态 |
|--------|------|--------|------|
| `OPENAI_API_KEY` | API Key | `lobe-chat` | ✅ |
| `OPENAI_PROXY_URL` | Gateway 地址 | `http://localhost:8000/v1/chat/completions` | ✅ |
| `CUSTOM_MODELS` | 自定义模型列表 | `-all,+hr-agent` | ✅ |
| `ACCESS_CODE` | 访问码（可选） | 空 | - |

---

## 三、SSE 流式协议（设计）

Gateway 的 `/v1/chat/completions` 接口应遵循 SSE 协议：

### 3.1 事件类型

```
event: start
data: {"conversation_id": "xxx", "status": "processing"}

event: tool_start
data: {"tool": "check_leave_balance", "status": "running"}

event: tool_progress
data: {"tool": "check_leave_balance", "progress": 50}

event: tool_end
data: {"tool": "check_leave_balance", "status": "completed"}

event: message
data: {"content": "您的年假余额为 5 天", "done": false}

event: message
data: {"content": "。需要请假吗？", "done": true}

event: done
data: {"conversation_id": "xxx", "agent_id": "leave_assistant"}
```

### 3.2 当前实现状态

- ✅ 基础 SSE 响应
- 🔨 工具执行事件（待实现）
- 🔨 进度推送事件（待实现）
- 🔨 确认流程事件（待实现）

---

## 四、多角色切换（设计）

通过请求头或参数指定用户角色：

```
GET /api/v1/agents/capabilities?user_role=employee
Authorization: Bearer <JWT>
```

### 4.1 角色定义

| 角色 | 权限范围 | 状态 |
|------|---------|------|
| `employee` | 仅自身数据 | 🔨 待实现 |
| `hr` | 部门数据 | 🔨 待实现 |
| `manager` | 全公司数据 | 🔨 待实现 |
| `candidate` | 受限访问（外部候选人） | 🔨 待实现 |

### 4.2 能力发现接口

```typescript
GET /api/v1/capabilities
Response: {
  "agents": [
    {
      "id": "leave_assistant",
      "name": "请假助手",
      "description": "帮你处理请假、销假等事务",
      "icon": "calendar",
      "example_queries": ["我想请3天年假", "帮我查下还剩多少假期"]
    }
  ]
}
```

---

## 五、确认流程（设计）

敏感操作（如提交审批）的确认流程：

### 5.1 流程步骤

```
1. Agent 检测到敏感操作
   └─> 发送 confirmation_request 事件

2. LobeChat 接收事件
   └─> 显示确认对话框
   └─> 展示操作详情

3. 用户操作
   ├─ 确认 -> POST /api/v1/chat/{conversation_id}/confirm {"confirmed": true}
   └─ 取消 -> POST /api/v1/chat/{conversation_id}/confirm {"confirmed": false}

4. Gateway 处理结果
   ├─ 确认 -> 继续执行
   └─ 取消 -> 终止流程，返回提示
```

### 5.2 实现状态

- 🔨 安全中间件（待实现）
- 🔨 确认请求事件（待实现）
- 🔨 确认结果处理（待实现）

---

## 六、当前测试方式

### 6.1 本地开发

```bash
# 1. 启动 Gateway (端口 8000)
cd /Users/xiaoguangshi/Documents/codebuddy/crewAI
PYTHONPATH=$(pwd) uvicorn gateway.main:app --host 0.0.0.0 --port 8000 --reload

# 2. 测试 OpenAI 兼容接口
curl -X POST http://localhost:8000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer test-key" \
  -d '{
    "model": "hr-agent",
    "messages": [{"role": "user", "content": "你好"}],
    "stream": false
  }'

# 3. 测试健康检查
curl http://localhost:8000/health
```

### 6.2 LobeChat 连接测试

在 LobeChat 中配置：
- API 地址: `http://localhost:8000`
- API Key: 任意值（如 `test-key`）
- 模型: `hr-agent`

---

## 七、后续优化计划

### 7.1 高优先级
- 🔨 实现 SSE 流式响应完整协议
- 🔨 添加 Agent First 对话路由
- 🔨 实现基础的三层记忆

### 7.2 中优先级
- 🔨 工具执行可视化事件
- 🔨 用户确认流程
- 🔨 多角色能力发现

### 7.3 低优先级
- 🔨 审计日志记录
- 🔨 对话历史分析
- 🔨 性能优化

---

## 八、版本历史

- **v1.1 (2026-04-06)**: 更新集成状态，添加当前测试方式
- **v1.0 (2026-04-04)**: 初始设计文档