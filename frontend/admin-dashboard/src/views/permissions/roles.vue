<template>
  <div class="permissions-roles">
    <el-card>
      <template #header>
        <span>角色定义</span>
      </template>
      <el-table :data="tableData" stripe>
        <el-table-column prop="id" label="角色ID" width="120" />
        <el-table-column prop="name" label="名称" width="120" />
        <el-table-column prop="description" label="描述" min-width="200" />
        <el-table-column label="系统权限" min-width="250">
          <template #default="{ row }">
            <el-tag v-for="perm in row.system_access.slice(0, 4)" :key="perm" size="small" style="margin-right: 4px">{{ perm }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="数据访问范围" width="150">
          <template #default="{ row }">
            {{ row.ai_capabilities?.data_access_scope === 'self_only' ? '仅自己' : row.ai_capabilities?.data_access_scope === 'department' ? '部门' : '团队' }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="100">
          <template #default>
            <el-button link type="primary" size="small">编辑</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'

const tableData = ref([
  { id: 'employee', name: '普通员工', description: '公司普通员工', system_access: ['self_info', 'attendance', 'leave'], ai_capabilities: { data_access_scope: 'self_only' } },
  { id: 'hr', name: 'HR专员', description: '人力资源部门员工', system_access: ['department_*', 'recruitment_*'], ai_capabilities: { data_access_scope: 'department' } },
  { id: 'manager', name: '部门经理', description: '部门管理岗位', system_access: ['team_*', 'performance_*'], ai_capabilities: { data_access_scope: 'team' } },
])
</script>
