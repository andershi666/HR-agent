<template>
  <div class="permissions-container">
    <el-tabs v-model="activeTab" class="permissions-tabs">
      <!-- 角色管理 -->
      <el-tab-pane label="角色管理" name="roles">
        <el-card>
          <template #header>
            <div class="card-header">
              <span>角色列表</span>
              <el-button type="primary" @click="handleCreateRole">
                <el-icon><Plus /></el-icon>
                新建角色
              </el-button>
            </div>
          </template>

          <el-table :data="roles" v-loading="rolesLoading" border>
            <el-table-column prop="id" label="角色ID" width="120" />
            <el-table-column prop="name" label="角色名称" width="150" />
            <el-table-column prop="description" label="描述" />
            <el-table-column prop="level" label="权限等级" width="100">
              <template #default="{ row }">
                <el-tag :type="getLevelType(row.level)">{{ row.level }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="permissions" label="权限数量" width="100">
              <template #default="{ row }">
                <el-badge :value="row.permissions?.length || 0" type="primary" />
              </template>
            </el-table-column>
            <el-table-column prop="enabled" label="状态" width="80">
              <template #default="{ row }">
                <el-tag :type="row.enabled ? 'success' : 'danger'">
                  {{ row.enabled ? '启用' : '禁用' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column label="操作" width="180">
              <template #default="{ row }">
                <el-button link type="primary" @click="handleEditRole(row)">编辑</el-button>
                <el-button link type="warning" @click="handleManagePermissions(row)">权限</el-button>
                <el-button link type="danger" @click="handleDeleteRole(row)">删除</el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-tab-pane>

      <!-- AI操作边界 -->
      <el-tab-pane label="AI操作边界" name="ai-boundary">
        <el-card>
          <template #header>
            <div class="card-header">
              <span>AI 操作边界配置</span>
              <el-button type="primary" @click="handleSaveBoundary">
                <el-icon><Check /></el-icon>
                保存配置
              </el-button>
            </div>
          </template>

          <el-alert type="info" :closable="false" style="margin-bottom: 20px">
            <template #title>
              AI 操作边界用于限制智能体的操作范围，防止越权操作敏感数据
            </template>
          </el-alert>

          <el-form :model="aiBoundary" label-width="150px">
            <el-divider content-position="left">数据访问边界</el-divider>
            
            <el-form-item label="允许访问的数据">
              <el-checkbox-group v-model="aiBoundary.allowedData">
                <el-checkbox label="employee_basic">员工基本信息</el-checkbox>
                <el-checkbox label="employee_contact">员工联系方式</el-checkbox>
                <el-checkbox label="attendance">考勤数据</el-checkbox>
                <el-checkbox label="payroll">薪酬数据</el-checkbox>
                <el-checkbox label="performance">绩效数据</el-checkbox>
                <el-checkbox label="training">培训记录</el-checkbox>
              </el-checkbox-group>
            </el-form-item>

            <el-form-item label="敏感字段脱敏">
              <el-switch v-model="aiBoundary.enableDesensitization" />
              <span style="margin-left: 10px; color: #999">
                对敏感字段（如身份证号、薪资等）自动脱敏
              </span>
            </el-form-item>

            <el-divider content-position="left">操作权限边界</el-divider>

            <el-form-item label="允许的操作">
              <el-checkbox-group v-model="aiBoundary.allowedOperations">
                <el-checkbox label="query">查询</el-checkbox>
                <el-checkbox label="create">创建</el-checkbox>
                <el-checkbox label="update">更新</el-checkbox>
                <el-checkbox label="delete">删除</el-checkbox>
                <el-checkbox label="export">导出</el-checkbox>
              </el-checkbox-group>
            </el-form-item>

            <el-form-item label="需确认的操作">
              <el-checkbox-group v-model="aiBoundary.confirmationRequired">
                <el-checkbox label="create">创建</el-checkbox>
                <el-checkbox label="update">更新</el-checkbox>
                <el-checkbox label="delete">删除</el-checkbox>
                <el-checkbox label="export">导出敏感数据</el-checkbox>
              </el-checkbox-group>
            </el-form-item>

            <el-divider content-position="left">高风险操作限制</el-divider>

            <el-form-item label="批量操作阈值">
              <el-input-number v-model="aiBoundary.batchThreshold" :min="1" :max="1000" />
              <span style="margin-left: 10px; color: #999">
                超过此数量的批量操作需要人工确认
              </span>
            </el-form-item>

            <el-form-item label="禁止操作范围">
              <el-select v-model="aiBoundary.forbiddenScopes" multiple placeholder="选择禁止操作的范围" style="width: 100%">
                <el-option label="薪资调整" value="salary_adjustment" />
                <el-option label="员工解雇" value="employee_termination" />
                <el-option label="合同签署" value="contract_signing" />
                <el-option label="权限变更" value="permission_change" />
                <el-option label="数据删除" value="data_deletion" />
              </el-select>
            </el-form-item>

            <el-divider content-position="left">审计与告警</el-divider>

            <el-form-item label="启用审计日志">
              <el-switch v-model="aiBoundary.enableAudit" />
            </el-form-item>

            <el-form-item label="高风险操作告警">
              <el-switch v-model="aiBoundary.enableAlert" />
            </el-form-item>

            <el-form-item label="告警接收人">
              <el-select v-model="aiBoundary.alertReceivers" multiple placeholder="选择告警接收人" style="width: 100%">
                <el-option label="HR管理员" value="hr_admin" />
                <el-option label="系统管理员" value="sys_admin" />
                <el-option label="安全员" value="security_officer" />
              </el-select>
            </el-form-item>
          </el-form>
        </el-card>
      </el-tab-pane>

      <!-- 用户权限 -->
      <el-tab-pane label="用户权限" name="users">
        <el-card>
          <template #header>
            <div class="card-header">
              <span>用户权限列表</span>
              <el-input
                v-model="userSearch"
                placeholder="搜索用户"
                style="width: 300px"
                clearable
              >
                <template #prefix>
                  <el-icon><Search /></el-icon>
                </template>
              </el-input>
            </div>
          </template>

          <el-table :data="filteredUsers" v-loading="usersLoading" border>
            <el-table-column prop="userId" label="用户ID" width="120" />
            <el-table-column prop="username" label="用户名" width="150" />
            <el-table-column prop="role" label="角色" width="150">
              <template #default="{ row }">
                <el-tag :type="getRoleType(row.role)">{{ getRoleName(row.role) }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="department" label="部门" width="150" />
            <el-table-column prop="aiLimitLevel" label="AI限制等级" width="120">
              <template #default="{ row }">
                <el-tag :type="getLevelType(row.aiLimitLevel)">{{ row.aiLimitLevel }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="lastActive" label="最后活跃" width="180">
              <template #default="{ row }">
                {{ formatTime(row.lastActive) }}
              </template>
            </el-table-column>
            <el-table-column label="操作" width="180">
              <template #default="{ row }">
                <el-button link type="primary" @click="handleEditUserPermission(row)">编辑权限</el-button>
                <el-button link type="warning" @click="handleViewUserAudit(row)">审计日志</el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-tab-pane>
    </el-tabs>

    <!-- 角色编辑对话框 -->
    <el-dialog v-model="roleDialogVisible" :title="roleDialogTitle" width="600px">
      <el-form :model="roleForm" label-width="100px">
        <el-form-item label="角色名称">
          <el-input v-model="roleForm.name" placeholder="请输入角色名称" />
        </el-form-item>
        <el-form-item label="角色描述">
          <el-input v-model="roleForm.description" type="textarea" :rows="3" placeholder="请输入角色描述" />
        </el-form-item>
        <el-form-item label="权限等级">
          <el-select v-model="roleForm.level" placeholder="请选择权限等级">
            <el-option label="1级 - 最高权限" :value="1" />
            <el-option label="2级 - 高级权限" :value="2" />
            <el-option label="3级 - 中级权限" :value="3" />
            <el-option label="4级 - 基础权限" :value="4" />
            <el-option label="5级 - 最低权限" :value="5" />
          </el-select>
        </el-form-item>
        <el-form-item label="状态">
          <el-switch v-model="roleForm.enabled" active-text="启用" inactive-text="禁用" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="roleDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleSaveRole">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Check, Search } from '@element-plus/icons-vue'
import dayjs from 'dayjs'

const activeTab = ref('roles')
const rolesLoading = ref(false)
const usersLoading = ref(false)
const userSearch = ref('')

// 角色列表
const roles = ref([
  {
    id: 'hr_admin',
    name: 'HR管理员',
    description: '人力资源管理员，拥有HR模块全部权限',
    level: 1,
    permissions: ['read', 'write', 'delete', 'manage'],
    enabled: true
  },
  {
    id: 'hr_staff',
    name: 'HR专员',
    description: '人力资源专员，拥有基础HR操作权限',
    level: 3,
    permissions: ['read', 'write'],
    enabled: true
  },
  {
    id: 'employee',
    name: '普通员工',
    description: '普通员工，只能查看个人信息',
    level: 5,
    permissions: ['read'],
    enabled: true
  },
  {
    id: 'system_admin',
    name: '系统管理员',
    description: '系统管理员，拥有全部系统权限',
    level: 1,
    permissions: ['read', 'write', 'delete', 'manage', 'admin'],
    enabled: true
  }
])

// AI 边界配置
const aiBoundary = ref({
  allowedData: ['employee_basic', 'attendance', 'performance'],
  enableDesensitization: true,
  allowedOperations: ['query', 'create', 'update'],
  confirmationRequired: ['create', 'update', 'delete'],
  batchThreshold: 50,
  forbiddenScopes: ['salary_adjustment', 'employee_termination'],
  enableAudit: true,
  enableAlert: true,
  alertReceivers: ['hr_admin', 'security_officer']
})

// 用户列表
const users = ref([
  {
    userId: 'U001',
    username: 'zhang.san',
    role: 'hr_admin',
    department: '人力资源部',
    aiLimitLevel: 1,
    lastActive: '2026-04-06T00:30:00'
  },
  {
    userId: 'U002',
    username: 'li.si',
    role: 'hr_staff',
    department: '人力资源部',
    aiLimitLevel: 3,
    lastActive: '2026-04-05T18:45:00'
  },
  {
    userId: 'U003',
    username: 'wang.wu',
    role: 'employee',
    department: '技术部',
    aiLimitLevel: 5,
    lastActive: '2026-04-05T16:20:00'
  }
])

const filteredUsers = computed(() => {
  if (!userSearch.value) return users.value
  return users.value.filter(user => 
    user.username.includes(userSearch.value) || 
    user.userId.includes(userSearch.value)
  )
})

// 角色对话框
const roleDialogVisible = ref(false)
const roleDialogTitle = ref('新建角色')
const roleForm = ref({
  id: '',
  name: '',
  description: '',
  level: 3,
  enabled: true
})

const getLevelType = (level: number) => {
  const types: Record<number, string> = {
    1: 'danger',
    2: 'warning',
    3: 'success',
    4: 'info',
    5: 'info'
  }
  return types[level] || 'info'
}

const getRoleType = (role: string) => {
  const types: Record<string, string> = {
    'hr_admin': 'danger',
    'system_admin': 'danger',
    'hr_staff': 'success',
    'employee': 'info'
  }
  return types[role] || 'info'
}

const getRoleName = (role: string) => {
  const names: Record<string, string> = {
    'hr_admin': 'HR管理员',
    'system_admin': '系统管理员',
    'hr_staff': 'HR专员',
    'employee': '普通员工'
  }
  return names[role] || role
}

const formatTime = (time: string) => {
  return dayjs(time).format('YYYY-MM-DD HH:mm:ss')
}

const handleCreateRole = () => {
  roleDialogTitle.value = '新建角色'
  roleForm.value = {
    id: '',
    name: '',
    description: '',
    level: 3,
    enabled: true
  }
  roleDialogVisible.value = true
}

const handleEditRole = (role: any) => {
  roleDialogTitle.value = '编辑角色'
  roleForm.value = { ...role }
  roleDialogVisible.value = true
}

const handleManagePermissions = (role: any) => {
  ElMessage.info(`管理角色权限: ${role.name}`)
}

const handleDeleteRole = (role: any) => {
  ElMessageBox.confirm(`确定要删除角色 ${role.name} 吗？`, '确认删除', {
    confirmButtonText: '删除',
    cancelButtonText: '取消',
    type: 'warning'
  }).then(() => {
    ElMessage.success('角色已删除')
  }).catch(() => {})
}

const handleSaveRole = () => {
  ElMessage.success('角色保存成功')
  roleDialogVisible.value = false
}

const handleSaveBoundary = () => {
  ElMessage.success('AI操作边界配置已保存')
}

const handleEditUserPermission = (user: any) => {
  ElMessage.info(`编辑用户权限: ${user.username}`)
}

const handleViewUserAudit = (user: any) => {
  ElMessage.info(`查看用户审计日志: ${user.username}`)
}

onMounted(() => {
  // 加载数据
})
</script>

<style scoped>
.permissions-container {
  padding: 20px;
}

.permissions-tabs {
  margin-bottom: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.el-divider {
  margin: 30px 0 20px 0;
}
</style>