<template>
  <div class="agent-editor">
    <el-card>
      <template #header>
        <div class="card-header">
          <el-button @click="$router.back()">
            <el-icon><ArrowLeft /></el-icon>
            返回
          </el-button>
          <span>{{ isEdit ? '编辑智能体' : '创建智能体' }}</span>
        </div>
      </template>

      <el-form ref="formRef" :model="form" :rules="rules" label-width="120px">
        <el-form-item label="名称" prop="name">
          <el-input v-model="form.name" placeholder="智能体名称" />
        </el-form-item>

        <el-form-item label="角色" prop="role">
          <el-input v-model="form.role" placeholder="智能体角色描述" />
        </el-form-item>

        <el-form-item label="目标" prop="goal">
          <el-input v-model="form.goal" type="textarea" :rows="3" placeholder="智能体的核心目标" />
        </el-form-item>

        <el-form-item label="背景故事" prop="backstory">
          <el-input v-model="form.backstory" type="textarea" :rows="4" placeholder="智能体的背景故事" />
        </el-form-item>

        <el-form-item label="工具">
          <el-select v-model="form.tools" multiple placeholder="选择工具" style="width: 100%">
            <el-option label="查询员工信息" value="query_employee_info" />
            <el-option label="检查假期余额" value="check_leave_balance" />
            <el-option label="提交请假申请" value="submit_leave_request" />
            <el-option label="查询考勤" value="query_attendance" />
            <el-option label="搜索简历" value="search_candidates" />
          </el-select>
        </el-form-item>

        <el-form-item label="LLM 模型">
          <el-select v-model="form.llm_model" style="width: 100%">
            <el-option label="Kimi" value="kimi" />
            <el-option label="GPT-4" value="gpt-4" />
            <el-option label="内网模型" value="local" />
          </el-select>
        </el-form-item>

        <el-form-item label="温度参数">
          <el-slider v-model="form.temperature" :min="0" :max="1" :step="0.1" show-stops />
        </el-form-item>

        <el-form-item label="最大迭代次数">
          <el-input-number v-model="form.max_iterations" :min="1" :max="20" />
        </el-form-item>

        <el-form-item label="允许委托">
          <el-switch v-model="form.allow_delegation" />
        </el-form-item>

        <el-form-item label="启用状态">
          <el-switch v-model="form.enabled" />
        </el-form-item>

        <el-form-item>
          <el-button type="primary" @click="handleSubmit" :loading="submitting">
            {{ isEdit ? '保存' : '创建' }}
          </el-button>
          <el-button @click="$router.back()">取消</el-button>
        </el-form-item>
      </el-form>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { ArrowLeft } from '@element-plus/icons-vue'

const router = useRouter()
const route = useRoute()

const formRef = ref()
const submitting = ref(false)

const isEdit = computed(() => !!route.params.id)

const form = reactive({
  name: '',
  role: '',
  goal: '',
  backstory: '',
  tools: [] as string[],
  llm_model: 'kimi',
  temperature: 0.7,
  max_iterations: 5,
  allow_delegation: false,
  enabled: true,
})

const rules = {
  name: [{ required: true, message: '请输入名称', trigger: 'blur' }],
  role: [{ required: true, message: '请输入角色', trigger: 'blur' }],
  goal: [{ required: true, message: '请输入目标', trigger: 'blur' }],
}

const handleSubmit = async () => {
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return

  submitting.value = true
  try {
    // 实际调用 API
    ElMessage.success(isEdit.value ? '保存成功' : '创建成功')
    router.push('/agents')
  } catch (error) {
    ElMessage.error('操作失败')
  } finally {
    submitting.value = false
  }
}

onMounted(() => {
  if (isEdit.value) {
    // 加载数据
  }
})
</script>

<style lang="scss" scoped>
.agent-editor {
  .card-header {
    display: flex;
    align-items: center;
    gap: 12px;
  }
}
</style>
