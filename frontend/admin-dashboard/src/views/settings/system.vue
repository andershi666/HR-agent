<template>
  <div class="settings-system">
    <el-card>
      <template #header>
        <span>系统设置</span>
      </template>

      <el-tabs v-model="activeTab">
        <el-tab-pane label="LLM 配置" name="llm">
          <el-form label-width="120px">
            <el-form-item label="Provider">
              <el-select v-model="llmConfig.provider" style="width: 200px">
                <el-option label="Kimi" value="kimi" />
                <el-option label="GPT-4" value="gpt-4" />
                <el-option label="内网模型" value="local" />
              </el-select>
            </el-form-item>
            <el-form-item label="Model">
              <el-input v-model="llmConfig.model" style="width: 300px" />
            </el-form-item>
            <el-form-item label="API Base">
              <el-input v-model="llmConfig.api_base" style="width: 400px" />
            </el-form-item>
            <el-form-item label="Temperature">
              <el-slider v-model="llmConfig.temperature" :min="0" :max="1" :step="0.1" style="width: 300px" />
            </el-form-item>
            <el-form-item>
              <el-button type="primary">保存</el-button>
            </el-form-item>
          </el-form>
        </el-tab-pane>

        <el-tab-pane label="安全策略" name="security">
          <el-form label-width="150px">
            <el-form-item label="数据脱敏">
              <el-switch v-model="securityConfig.data_masking_enabled" />
            </el-form-item>
            <el-form-item label="会话超时(分钟)">
              <el-input-number v-model="securityConfig.session_timeout_minutes" :min="5" :max="120" />
            </el-form-item>
            <el-form-item label="审计级别">
              <el-select v-model="securityConfig.audit_level" style="width: 200px">
                <el-option label="无" value="none" />
                <el-option label="基础" value="basic" />
                <el-option label="高" value="high" />
              </el-select>
            </el-form-item>
            <el-form-item>
              <el-button type="primary">保存</el-button>
            </el-form-item>
          </el-form>
        </el-tab-pane>

        <el-tab-pane label="系统信息" name="info">
          <el-descriptions :column="2" border>
            <el-descriptions-item label="版本">1.0.0</el-descriptions-item>
            <el-descriptions-item label="Python">3.11.0</el-descriptions-item>
            <el-descriptions-item label="CrewAI">0.80.0</el-descriptions-item>
            <el-descriptions-item label="LangChain">0.3.0</el-descriptions-item>
            <el-descriptions-item label="运行时长">24h 30m</el-descriptions-item>
            <el-descriptions-item label="最后更新">2026-04-01</el-descriptions-item>
          </el-descriptions>
        </el-tab-pane>
      </el-tabs>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive } from 'vue'

const activeTab = ref('llm')

const llmConfig = reactive({
  provider: 'kimi',
  model: 'moonshot-v1-8k',
  api_base: 'https://api.moonshot.cn/v1',
  temperature: 0.7,
})

const securityConfig = reactive({
  data_masking_enabled: true,
  session_timeout_minutes: 30,
  audit_level: 'high',
})
</script>

<style lang="scss" scoped>
.settings-system {}
</style>
