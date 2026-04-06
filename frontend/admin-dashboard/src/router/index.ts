import { createRouter, createWebHistory, RouteRecordRaw } from 'vue-router'
import AdminLayout from '@/layouts/AdminLayout.vue'

// 路由类型定义
interface RouteConfig extends RouteRecordRaw {
  meta?: {
    title: string
    icon?: string
    hidden?: boolean
    alwaysShow?: boolean
  }
  children?: RouteConfig[]
}

// 静态导入页面组件
const dashboard = () => import('@/views/dashboard/index.vue')
const agentsList = () => import('@/views/agents/list.vue')
const agentsEditor = () => import('@/views/agents/editor.vue')
const workflowsList = () => import('@/views/workflows/list.vue')
const toolsList = () => import('@/views/tools/list.vue')
const adaptersList = () => import('@/views/adapters/list.vue')
const knowledgeList = () => import('@/views/knowledge/list.vue')
const conversationsList = () => import('@/views/conversations/list.vue')
const permissionsRoles = () => import('@/views/permissions/roles.vue')
const permissionsAiBoundary = () => import('@/views/permissions/ai-boundary.vue')
const auditLogs = () => import('@/views/audit/logs.vue')
const settingsSystem = () => import('@/views/settings/system.vue')
const login = () => import('@/views/login/index.vue')

// 路由配置
const routes: RouteConfig[] = [
  {
    path: '/login',
    name: 'Login',
    component: login,
    meta: { title: '登录' },
  },
  {
    path: '/',
    component: AdminLayout,
    redirect: '/dashboard',
    meta: { title: '首页' },
    children: [
      {
        path: '/dashboard',
        name: 'Dashboard',
        component: dashboard,
        meta: { title: '监控仪表盘', icon: 'Odometer' },
      },
    ],
  },
  {
    path: '/agents',
    component: AdminLayout,
    meta: { title: '智能体管理', icon: 'Robot' },
    children: [
      {
        path: '',
        name: 'AgentsList',
        component: agentsList,
        meta: { title: '智能体列表' },
      },
      {
        path: 'create',
        name: 'AgentsCreate',
        component: agentsEditor,
        meta: { title: '创建智能体' },
      },
      {
        path: 'edit/:id',
        name: 'AgentsEdit',
        component: agentsEditor,
        meta: { title: '编辑智能体', hidden: true },
      },
    ],
  },
  {
    path: '/workflows',
    component: AdminLayout,
    meta: { title: '工作流管理', icon: 'Guide' },
    children: [
      {
        path: '',
        name: 'WorkflowsList',
        component: workflowsList,
        meta: { title: '工作流列表' },
      },
    ],
  },
  {
    path: '/tools',
    component: AdminLayout,
    meta: { title: '工具管理', icon: 'Tools' },
    children: [
      {
        path: '',
        name: 'ToolsList',
        component: toolsList,
        meta: { title: '工具列表' },
      },
    ],
  },
  {
    path: '/adapters',
    component: AdminLayout,
    meta: { title: '适配器管理', icon: 'Connection' },
    children: [
      {
        path: '',
        name: 'AdaptersList',
        component: adaptersList,
        meta: { title: '适配器列表' },
      },
    ],
  },
  {
    path: '/knowledge',
    component: AdminLayout,
    meta: { title: '知识库管理', icon: 'Books' },
    children: [
      {
        path: '',
        name: 'KnowledgeList',
        component: knowledgeList,
        meta: { title: '文档管理' },
      },
    ],
  },
  {
    path: '/conversations',
    component: AdminLayout,
    meta: { title: '对话历史', icon: 'ChatLineSquare' },
    children: [
      {
        path: '',
        name: 'ConversationsList',
        component: conversationsList,
        meta: { title: '对话列表' },
      },
    ],
  },
  {
    path: '/permissions',
    component: AdminLayout,
    meta: { title: '权限管理', icon: 'Key' },
    children: [
      {
        path: 'roles',
        name: 'PermissionsRoles',
        component: permissionsRoles,
        meta: { title: '角色定义' },
      },
      {
        path: 'ai-boundary',
        name: 'PermissionsAiBoundary',
        component: permissionsAiBoundary,
        meta: { title: 'AI 操作边界' },
      },
    ],
  },
  {
    path: '/audit',
    component: AdminLayout,
    meta: { title: '审计日志', icon: 'Document' },
    children: [
      {
        path: '',
        name: 'AuditLogs',
        component: auditLogs,
        meta: { title: '日志列表' },
      },
    ],
  },
  {
    path: '/settings',
    component: AdminLayout,
    meta: { title: '系统设置', icon: 'Setting' },
    children: [
      {
        path: '',
        name: 'SettingsSystem',
        component: settingsSystem,
        meta: { title: '系统配置' },
      },
    ],
  },
]

// 创建路由实例
const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes,
})

// 路由守卫
router.beforeEach((to, from, next) => {
  const token = localStorage.getItem('token')

  if (to.path !== '/login' && !token) {
    next('/login')
  } else {
    next()
  }
})

export default router
