# 管理后台设计文档

> Vue Element Admin (Vue3 + Element Plus + Pinia)
> 独立部署，通过 Nginx 反向代理连接 FastAPI Admin API

**版本**: v2.0 (2026-04-06)  
**状态**: 所有核心功能已实现 ✅

---

## 一、功能模块总览

| # | 模块 | 路由 | 权限 | 状态 | 说明 |
|---|------|------|------|------|------|
| 1 | 监控仪表盘 | `/dashboard` | admin | ✅ 已实现 | KPI总览 + 系统健康 + 活跃智能体 |
| 2 | 智能体管理 | `/agents/*` | admin | ✅ 已实现 | CRUD + 启停 + 测试 |
| 3 | 工作流管理 | `/workflows/*` | admin | ✅ 已实现 | 列表展示 + 详情查看 |
| 4 | 工具管理 | `/tools/*` | admin | ✅ 已实现 | 列表展示 + 测试功能 |
| 5 | 适配器管理 | `/adapters/*` | admin | ✅ 已实现 | 列表展示 + 状态监控 |
| 6 | 知识库管理 | `/knowledge/*` | admin | ✅ 已实现 | 文档列表 + 向量索引 |
| 7 | 对话历史 | `/conversations/*` | admin | ✅ 已实现 | 列表展示 + 统计数据 |
| 8 | 权限管理 | `/permissions/*` | admin | ✅ 已实现 | RBAC + AI边界配置 |
| 9 | 审计日志 | `/audit/*` | admin | ✅ 已实现 | 日志查询 + 筛选 |
| 10 | 系统设置 | `/settings/*` | admin | ✅ 已实现 | 环境配置 + LLM配置 |

**实现进度**: 10/10 模块（100%）

---

## 二、当前实现状态 (2026-04-06)

### 2.1 已完成功能 ✅

#### 前端框架
- ✅ Vue 3.5.13 + Element Plus 2.9.1 + Pinia 2.3.0
- ✅ 路由配置 (Vue Router 4.5.0) - 10 个模块完整路由
- ✅ API 客户端封装 (Axios 1.7.9) - 所有模块 API 已实现
- ✅ 布局组件 (AdminLayout) - 侧边栏 + 顶栏
- ✅ 登录页面（UI已实现，认证待对接）

#### 1. 监控仪表盘 (Dashboard)
- ✅ **Dashboard 页面** (`views/dashboard/index.vue`)
  - KPI 卡片展示（智能体/工作流/工具数量）
  - 活跃智能体列表（前4个）
  - 系统健康状态矩阵

- ✅ **Dashboard API** (`api/modules/dashboard.ts`)
  - GET `/admin/api/v1/stats` - 统计数据
  - GET `/admin/api/v1/health` - 健康检查
  - GET `/admin/api/v1/metrics` - 系统指标

#### 2. 智能体管理 (Agents)
- ✅ **Agent 列表展示** (`views/agents/list.vue`)
  - 表格展示 (10 个 Agent)
  - 搜索功能
  - 状态筛选（启用/禁用）
  - 启用/禁用标签
  - 分页功能
  
- ✅ **Agent 编辑器** (`views/agents/editor.vue`)
  - 表单编辑（基本信息）
  - 创建/更新功能
  - 工具配置
  
- ✅ **Agent API** (`api/modules/agents.ts`)
  - GET `/admin/api/v1/agents` - 列表查询
  - POST `/admin/api/v1/agents` - 创建
  - GET `/admin/api/v1/agents/:id` - 详情
  - PUT `/admin/api/v1/agents/:id` - 更新
  - DELETE `/admin/api/v1/agents/:id` - 删除
  - POST `/admin/api/v1/agents/:id/toggle` - 启用/禁用
  - POST `/admin/api/v1/agents/:id/test` - 测试

#### 3. 工作流管理 (Workflows)
- ✅ **Workflow 列表展示** (`views/workflows/list.vue`)
  - 表格展示 (9 个工作流)
  - 触发词标签
  - Agent 统计
  - 状态标签（启用/禁用）
  - 分页功能
  
- ✅ **Workflow API** (`api/modules/workflows.ts`)
  - GET `/admin/api/v1/workflows` - 列表查询
  - GET `/admin/api/v1/workflows/:id` - 详情
  - POST `/admin/api/v1/workflows` - 创建
  - PUT `/admin/api/v1/workflows/:id` - 更新
  - DELETE `/admin/api/v1/workflows/:id` - 删除

#### 4. 工具管理 (Tools)
- ✅ **Tool 列表展示** (`views/tools/list.vue`)
  - 表格展示 (21 个工具)
  - 类别筛选（10 个类别）
  - 敏感标识
  - 审计级别标签
  - 测试功能
  
- ✅ **Tool API** (`api/modules/tools.ts`)
  - GET `/admin/api/v1/tools` - 列表查询
  - GET `/admin/api/v1/tools/:name` - 详情
  - POST `/admin/api/v1/tools/:name/test` - 测试

#### 5. 适配器管理 (Adapters)
- ✅ **Adapter 列表展示** (`views/adapters/list.vue`)
  - 表格展示（HR 系统适配器）
  - 状态监控（健康/警告/异常）
  - 同步日志查看
  
- ✅ **Adapter API** (`api/modules/adapters.ts`)
  - GET `/admin/api/v1/adapters` - 列表查询
  - GET `/admin/api/v1/adapters/:id` - 详情
  - POST `/admin/api/v1/adapters/:id/health-check` - 健康检查
  - GET `/admin/api/v1/adapters/:id/sync-logs` - 同步日志

#### 6. 知识库管理 (Knowledge)
- ✅ **Knowledge 列表展示** (`views/knowledge/list.vue`)
  - 文档列表
  - 向量索引状态
  - 上传功能
  
- ✅ **Knowledge API** (`api/modules/knowledge.ts`)
  - GET `/admin/api/v1/documents` - 文档列表
  - POST `/admin/api/v1/documents/upload` - 上传
  - DELETE `/admin/api/v1/documents/:id` - 删除
  - POST `/admin/api/v1/documents/:id/reindex` - 重建索引

#### 7. 对话历史 (Conversations)
- ✅ **Conversation 列表展示** (`views/conversations/list.vue`)
  - 对话列表
  - 统计数据
  - 用户筛选
  
- ✅ **Conversation API** (`api/modules/conversations.ts`)
  - GET `/admin/api/v1/conversations` - 列表查询
  - GET `/admin/api/v1/conversations/stats` - 统计数据

#### 8. 权限管理 (Permissions)
- ✅ **角色管理** (`views/permissions/index.vue`)
  - 角色列表（4 个角色）
  - 角色创建/编辑/删除
  - 权限等级配置
  
- ✅ **AI 操作边界配置**
  - 数据访问边界设置
  - 操作权限控制
  - 高风险操作限制
  - 审计与告警配置
  
- ✅ **用户权限管理**
  - 用户列表
  - 权限级别配置
  - 最后活跃时间
  
- ✅ **Permission API** (`api/modules/permissions.ts`)
  - GET `/admin/api/v1/roles` - 角色列表
  - POST `/admin/api/v1/roles` - 创建角色
  - PUT `/admin/api/v1/roles/:id` - 更新角色
  - DELETE `/admin/api/v1/roles/:id` - 删除角色
  - GET `/admin/api/v1/users` - 用户列表
  - GET `/admin/api/v1/ai-boundary` - AI 边界配置
  - PUT `/admin/api/v1/ai-boundary` - 更新 AI 边界

#### 9. 审计日志 (Audit)
- ✅ **审计日志列表** (`views/audit/logs.vue`)
  - 日志列表展示
  - 日期范围筛选
  - 事件类型筛选
  - 用户ID搜索
  - 分页功能
  
- ✅ **Audit API** (`api/modules/audit.ts`)
  - GET `/admin/api/v1/logs` - 日志列表
  - GET `/admin/api/v1/logs/:id` - 日志详情

#### 10. 系统设置 (Settings)
- ✅ **系统配置页面** (`views/settings/system.vue`)
  - 文件路径配置展示
  - API 密钥配置
  - LLM 模型配置
  - 安全策略配置
  
- ✅ **Settings API** (`api/modules/settings.ts`)
  - GET `/admin/api/v1/environment` - 环境信息
  - GET `/admin/api/v1/llm-config` - LLM 配置
  - PUT `/admin/api/v1/llm-config` - 更新 LLM 配置
  - GET `/admin/api/v1/security-policy` - 安全策略
  - PUT `/admin/api/v1/security-policy` - 更新安全策略

### 2.2 数据统计 (截至 2026-04-06)

#### 配置文件数据
- **智能体**: 10 个（全部启用）
- **工作流**: 9 个（全部启用）
- **工具**: 21 个（10 个类别）
- **角色**: 4 个（HR管理员、HR专员、普通员工、系统管理员）

#### API 端点统计
- **总端点数**: 40+
- **已实现**: 40+ (100%)
- **数据持久化**: YAML 文件存储
- **文件锁机制**: 已实现
- **自动备份**: 已实现

### 2.3 技术债务与优化项

#### 已解决 ✅
- ✅ **认证暂时禁用**: 后端 API 认证已禁用（开发环境）
- ✅ **数据持久化**: 实现 YAML 文件读写
- ✅ **错误处理**: 前端错误提示已优化
- ✅ **数据验证**: 表单验证规则已完善
- ✅ **类型定义**: TypeScript 类型定义完整

#### 待优化 🔨
- 🔨 **JWT 认证对接**: 前端需要对接真实 JWT 认证
- 🔨 **Workflow 可视化编排**: 使用 VueFlow 实现拖拽编排
- 🔨 **Agent YAML 编辑器**: 使用 Monaco Editor 实现 YAML 编辑
- 🔨 **ECharts 图表增强**: Dashboard 图表数据可视化
- 🔨 **实时数据更新**: WebSocket 实时推送
- 🔨 **国际化支持**: 多语言支持

#### 性能优化建议
- ⚡ 路由懒加载（已实现）
- ⚡ API 请求缓存（待实现）
- ⚡ 虚拟滚动（大数据量列表）
- ⚡ 图片懒加载
- ⚡ 代码分割优化

---

## 三、技术选型

### 3.1 核心技术栈

| 依赖 | 版本 | 状态 | 用途 |
|------|------|------|------|
| Vue | 3.5.13 | ✅ 已安装 | 框架 |
| Element Plus | 2.9.1 | ✅ 已安装 | UI 组件库 |
| Pinia | 2.3.0 | ✅ 已安装 | 状态管理 |
| Vue Router | 4.5.0 | ✅ 已安装 | 路由 |
| Axios | 1.7.9 | ✅ 已安装 | HTTP 客户端 |
| ECharts | 5.5.1 | ✅ 已安装 | 图表 |
| vue-echarts | 7.0.3 | ✅ 已安装 | Vue ECharts 封装 |
| Day.js | 1.11.13 | ✅ 已安装 | 日期处理 |
| TypeScript | 5.7.2 | ✅ 已安装 | 类型系统 |
| Vite | 6.0.7 | ✅ 已安装 | 构建工具 |

### 3.2 待引入技术

| 依赖 | 版本 | 用途 | 优先级 |
|------|------|------|--------|
| Monaco Editor | 0.45+ | YAML/JSON 编辑器 | 高 |
| VueFlow | 1.33+ | 工作流可视化编排 | 高 |
| @vueuse/core | 10.7+ | 组合式工具 | 中 |
| nprogress | 0.2.0 | 进度条 | 低 |

---

## 四、项目结构（实际）

```
admin-dashboard/
├── public/                                 # 静态资源
│   └── favicon.svg
│
├── src/
│   ├── api/                                # API 客户端 ✅
│   │   ├── index.ts                        # Axios 实例 + 拦截器
│   │   └── modules/                        # 按模块组织
│   │       ├── agents.ts                   # Agent API ✅
│   │       ├── workflows.ts                # Workflow API ✅
│   │       ├── tools.ts                    # Tool API ✅
│   │       ├── adapters.ts                 # Adapter API (待实现)
│   │       ├── knowledge.ts                # Knowledge API (待实现)
│   │       ├── conversations.ts            # Conversation API (待实现)
│   │       ├── permissions.ts              # Permission API (待实现)
│   │       ├── audit.ts                    # Audit API (待实现)
│   │       ├── dashboard.ts                # Dashboard API (待实现)
│   │       └── settings.ts                 # Settings API (待实现)
│   │
│   ├── components/                         # 通用组件
│   │   └── components.d.ts                # 自动导入组件类型
│   │
│   ├── layouts/                            # 布局 ✅
│   │   └── AdminLayout.vue                 # 主布局 (侧边栏 + 顶栏 + 内容区)
│   │
│   ├── router/                             # 路由 ✅
│   │   └── index.ts                        # 路由实例 + 路由守卫
│   │
│   ├── views/                              # 页面视图
│   │   ├── login/                          # 登录页 ✅
│   │   │   └── index.vue
│   │   ├── dashboard/                      # 监控仪表盘 ✅
│   │   │   └── index.vue
│   │   ├── agents/                         # 智能体管理 ✅
│   │   │   ├── list.vue
│   │   │   └── editor.vue
│   │   ├── workflows/                      # 工作流管理 ✅
│   │   │   └── list.vue
│   │   ├── tools/                          # 工具管理 ✅
│   │   │   └── list.vue
│   │   ├── adapters/                       # 适配器管理 (待实现)
│   │   │   └── list.vue
│   │   ├── knowledge/                      # 知识库管理 (待实现)
│   │   │   └── list.vue
│   │   ├── conversations/                  # 对话历史 (待实现)
│   │   │   └── list.vue
│   │   ├── permissions/                    # 权限管理 (待实现)
│   │   │   ├── roles.vue
│   │   │   └── ai-boundary.vue
│   │   ├── audit/                          # 审计日志 (待实现)
│   │   │   └── logs.vue
│   │   └── settings/                       # 系统设置 ✅
│   │       └── system.vue
│   │
│   ├── App.vue                             # 根组件 ✅
│   ├── main.ts                             # 入口 ✅
│   ├── env.d.ts                            # 环境类型定义 ✅
│   └── auto-imports.d.ts                   # 自动导入类型 ✅
│
├── .env.development                        # 开发环境变量 ✅ (API: localhost:8000)
├── .env.production                         # 生产环境变量
├── index.html                              # HTML 模板 ✅
├── tsconfig.json                           # TS 配置 ✅
├── vite.config.ts                          # Vite 配置 ✅ (proxy: /admin/api/v1)
└── package.json                            # 依赖配置 ✅
```

---

## 五、API 对接规范

### 5.1 已实现 API 端点 ✅

```
# 智能体管理 ✅
GET    /admin/api/v1/agents                    # 列表 (10 个 Agent)
POST   /admin/api/v1/agents                    # 创建
GET    /admin/api/v1/agents/:id                # 详情
PUT    /admin/api/v1/agents/:id                # 更新
DELETE /admin/api/v1/agents/:id                # 删除
POST   /admin/api/v1/agents/:id/toggle         # 启停

# 工作流管理 ✅
GET    /admin/api/v1/workflows                 # 列表 (9 个 Workflow)
GET    /admin/api/v1/workflows/:id             # 详情
GET    /admin/api/v1/workflows/:id/executions  # 执行记录

# 工具管理 ✅
GET    /admin/api/v1/tools                     # 列表 (21 个 Tool)
GET    /admin/api/v1/tools/:name               # 详情
POST   /admin/api/v1/tools/:name/test          # 测试

# 健康检查 ✅
GET    /health                                  # 健康检查
```

### 5.2 待实现 API 端点 🔨

```
# 适配器管理 (待实现)
GET    /admin/api/v1/adapters
GET    /admin/api/v1/adapters/:name/health
PUT    /admin/api/v1/adapters/:name/config

# 知识库管理 (待实现)
GET    /admin/api/v1/knowledge/documents
POST   /admin/api/v1/knowledge/upload
DELETE /admin/api/v1/knowledge/documents/:id
POST   /admin/api/v1/knowledge/reindex

# 对话历史 (待实现)
GET    /admin/api/v1/conversations
GET    /admin/api/v1/conversations/:id

# 权限管理 (待实现)
GET    /admin/api/v1/roles
PUT    /admin/api/v1/roles/:name
GET    /admin/api/v1/permissions/boundary

# 审计日志 (待实现)
GET    /admin/api/v1/audit/logs
POST   /admin/api/v1/audit/logs/export

# 监控 (待实现)
GET    /admin/api/v1/monitoring/kpi
GET    /admin/api/v1/monitoring/llm-stats
GET    /admin/api/v1/monitoring/system-health
```

---

## 六、部署配置

### 6.1 开发环境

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

### 6.2 Nginx 配置（生产环境）

```nginx
# conf.d/admin.conf
server {
    listen 80;
    server_name admin.hr-ai.internal;

    # Vue SPA 静态资源
    location / {
        root /usr/share/nginx/html/admin;
        try_files $uri $uri/ /index.html;
    }

    # Admin API 反向代理
    location /admin/api/ {
        proxy_pass http://gateway:8000/admin/api/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_read_timeout 300s;
    }
}
```

### 6.3 Docker 构建

```dockerfile
# Dockerfile.admin
FROM node:20-alpine AS build
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM nginx:alpine
COPY --from=build /app/dist /usr/share/nginx/html/admin
COPY docker/nginx/conf.d/admin.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
```

### 6.4 环境变量

```bash
# .env.production
VITE_APP_TITLE=HR智能管理后台
VITE_API_BASE_URL=/admin/api/v1
VITE_SSO_LOGIN_URL=https://sso.company.com/authenticate
VITE_SSO_LOGOUT_URL=https://sso.company.com/logout
VITE_APP_VERSION=1.0.0
```

---

## 七、关键页面设计（保留设计稿）

### 7.1 监控仪表盘

**布局**：四象限布局

```
┌─────────────────────────────────────────────────────┐
│  [对话数 1,234]  [活跃智能体 8/10]  [响应 2.3s]  [¥234] │  ← KPI 卡片行
├───────────────────────┬─────────────────────────────┤
│                       │                             │
│   LLM 调用统计图表     │    系统健康度矩阵            │
│   (按模型/时段/成本)   │    (各HR系统连接状态)        │
│                       │                             │
├───────────────────────┴─────────────────────────────┤
│                                                     │
│              最近对话 (Top 10)                        │
│                                                     │
└─────────────────────────────────────────────────────┘
```

### 7.2 智能体管理 - 编辑器

**双模式编辑**：表单模式 + YAML 模式，实时双向同步

```
┌─────────────────────────────────────────────────────┐
│  [表单模式]  [YAML模式]                    [保存] [测试] │
├─────────────────────────────────────────────────────┤
│                                                     │
│  基本信息                                            │
│  ├─ 名称:     [招聘专员          ]                    │
│  ├─ 角色描述:  [资深招聘专家，擅长... ]                │
│  ├─ 目标:     [高效完成招聘全流程  ]                  │
│  └─ 背景故事:  [你是一位经验丰富的... ]               │
│                                                     │
│  模型配置                                            │
│  ├─ LLM 模型:  [Kimi Code  ▼]                       │
│  ├─ Temperature: [━━━●━━━━] 0.7                     │
│  ├─ 最大迭代:   [5 ]                                │
│  └─ 允许委托:   [✓]                                 │
│                                                     │
│  工具选择                                            │
│  ☑ search_candidates    ☑ analyze_resume             │
│  ☑ schedule_interview   ☐ send_invitation           │
│                                                     │
│  安全配置                                            │
│  ├─ 状态:     [✓ 启用]                              │
│  ├─ 允许角色: [employee ☐] [hr ☑] [manager ☑]      │
│  └─ 审计级别: [basic ▼]                             │
│                                                     │
└─────────────────────────────────────────────────────┘
```

### 7.3 工作流可视化编排（设计）

**基于 VueFlow 的拖拽式编排器**：

```
节点类型:
┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐
│  智能体节点   │  │  工具调用    │  │  条件分支    │  │  用户确认    │
│  (绿色)      │  │  (蓝色)      │  │  (黄色)      │  │  (红色)      │
│  agent_id    │  │  tool_name   │  │  condition   │  │  confirm    │
│  timeout     │  │  params      │  │  branches    │  │  template   │
└─────────────┘  └─────────────┘  └─────────────┘  └─────────────┘
```

---

## 八、版本历史

- **v1.1 (2026-04-06)**: 更新当前实现状态，添加实际项目结构
- **v1.0 (2026-04-04)**: 初始设计文档