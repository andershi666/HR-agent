<template>
  <el-container class="admin-layout">
    <!-- 侧边栏 -->
    <el-aside :width="isCollapsed ? '64px' : '220px'" class="sidebar">
      <div class="logo">
        <img src="@/assets/logo.svg" alt="HR AI" class="logo-icon" />
        <span v-show="!isCollapsed" class="logo-text">HR 智能平台</span>
      </div>

      <el-menu
        :default-active="activeMenu"
        :collapse="isCollapsed"
        :collapse-transition="false"
        router
        class="sidebar-menu"
      >
        <template v-for="item in menuItems" :key="item.path">
          <el-sub-menu v-if="item.children && item.children.length" :index="item.path">
            <template #title>
              <el-icon><component :is="item.icon" /></el-icon>
              <span>{{ item.title }}</span>
            </template>
            <el-menu-item
              v-for="child in item.children"
              :key="child.path"
              :index="child.path"
            >
              {{ child.title }}
            </el-menu-item>
          </el-sub-menu>

          <el-menu-item v-else :index="item.path">
            <el-icon><component :is="item.icon" /></el-icon>
            <span>{{ item.title }}</span>
          </el-menu-item>
        </template>
      </el-menu>
    </el-aside>

    <el-container>
      <!-- 顶栏 -->
      <el-header class="header">
        <div class="header-left">
          <el-button text @click="isCollapsed = !isCollapsed">
            <el-icon size="20"><Expand v-if="isCollapsed" /><Fold v-else /></el-icon>
          </el-button>

          <el-breadcrumb separator="/">
            <el-breadcrumb-item :to="{ path: '/' }">首页</el-breadcrumb-item>
            <el-breadcrumb-item v-for="item in breadcrumbItems" :key="item">
              {{ item }}
            </el-breadcrumb-item>
          </el-breadcrumb>
        </div>

        <div class="header-right">
          <el-dropdown @command="handleCommand">
            <span class="user-info">
              <el-avatar :size="32" src="https://cube.elemecdn.com/0/88/03b0d39583f48206768a7534e55bcpng.png" />
              <span class="username">管理员</span>
              <el-icon><ArrowDown /></el-icon>
            </span>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="profile">个人设置</el-dropdown-item>
                <el-dropdown-item command="help">帮助文档</el-dropdown-item>
                <el-dropdown-item divided command="logout">退出登录</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </el-header>

      <!-- 主内容区 -->
      <el-main class="main-content">
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup lang="ts">
import { ref, computed, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Fold, Expand, ArrowDown } from '@element-plus/icons-vue'

const route = useRoute()
const router = useRouter()

const isCollapsed = ref(false)

// 菜单配置
const menuItems = [
  { path: '/dashboard', title: '监控仪表盘', icon: 'Odometer' },
  { path: '/agents', title: '智能体管理', icon: 'Robot' },
  { path: '/workflows', title: '工作流管理', icon: 'Guide' },
  { path: '/tools', title: '工具管理', icon: 'Tools' },
  { path: '/adapters', title: '适配器管理', icon: 'Connection' },
  { path: '/knowledge', title: '知识库管理', icon: 'Books' },
  { path: '/conversations', title: '对话历史', icon: 'ChatLineSquare' },
  { path: '/permissions', title: '权限管理', icon: 'Key', children: [
    { path: '/permissions/roles', title: '角色定义' },
    { path: '/permissions/ai-boundary', title: 'AI 操作边界' },
  ]},
  { path: '/audit', title: '审计日志', icon: 'Document' },
  { path: '/settings', title: '系统设置', icon: 'Setting' },
]

// 当前激活的菜单
const activeMenu = computed(() => route.path)

// 面包屑
const breadcrumbItems = computed(() => {
  const items: string[] = []
  for (const item of menuItems) {
    if (item.path === route.path) {
      items.push(item.title)
    } else if (item.children) {
      const child = item.children.find(c => c.path === route.path)
      if (child) {
        items.push(item.title)
        items.push(child.title)
      }
    }
  }
  return items
})

// 用户操作
const handleCommand = (command: string) => {
  switch (command) {
    case 'logout':
      localStorage.removeItem('token')
      router.push('/login')
      break
    case 'profile':
      break
    case 'help':
      break
  }
}
</script>

<style lang="scss" scoped>
.admin-layout {
  height: 100vh;
}

.sidebar {
  background: #001529;
  transition: width 0.3s;

  .logo {
    height: 60px;
    display: flex;
    align-items: center;
    padding: 0 16px;
    border-bottom: 1px solid rgba(255, 255, 255, 0.1);

    .logo-icon {
      width: 32px;
      height: 32px;
    }

    .logo-text {
      color: #fff;
      font-size: 16px;
      font-weight: 600;
      margin-left: 12px;
      white-space: nowrap;
    }
  }

  .sidebar-menu {
    border-right: none;
    background: transparent;

    :deep(.el-menu-item),
    :deep(.el-sub-menu__title) {
      color: rgba(255, 255, 255, 0.7);

      &:hover {
        background: rgba(255, 255, 255, 0.1);
        color: #fff;
      }
    }

    :deep(.el-menu-item.is-active) {
      background: #1890ff;
      color: #fff;
    }
  }
}

.header {
  background: #fff;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 16px;
  border-bottom: 1px solid #e8e8e8;

  .header-left {
    display: flex;
    align-items: center;
    gap: 16px;
  }

  .header-right {
    .user-info {
      display: flex;
      align-items: center;
      gap: 8px;
      cursor: pointer;

      .username {
        font-size: 14px;
      }
    }
  }
}

.main-content {
  background: #f5f7fa;
  padding: 16px;
  overflow-y: auto;
}
</style>
