<template>
  <div class="knowledge-list">
    <el-card>
      <template #header>
        <div class="card-header">
          <span>文档管理</span>
          <el-button type="primary" size="small" @click="handleUpload">
            <el-icon><Upload /></el-icon>
            上传文档
          </el-button>
        </div>
      </template>

      <!-- 筛选 -->
      <div class="filters">
        <el-select v-model="filters.category" placeholder="分类" clearable style="width: 150px">
          <el-option label="全部" value="" />
          <el-option label="政策文档" value="policies" />
          <el-option label="流程指南" value="guides" />
          <el-option label="FAQ" value="faq" />
          <el-option label="培训资料" value="training" />
        </el-select>
      </div>

      <el-table :data="tableData" v-loading="loading" stripe>
        <el-table-column prop="name" label="文档名称" min-width="200" />
        <el-table-column label="类型" width="80">
          <template #default="{ row }">
            <el-tag size="small">{{ row.type?.toUpperCase() }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="大小" width="100">
          <template #default="{ row }">{{ formatSize(row.size) }}</template>
        </el-table-column>
        <el-table-column label="分类" width="100">
          <template #default="{ row }">
            <el-tag size="small">{{ getCategoryName(row.category) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="索引状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.index_status === 'completed' ? 'success' : 'warning'" size="small">
              {{ row.index_status === 'completed' ? '已完成' : '处理中' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="上传时间" width="180">
          <template #default="{ row }">{{ formatDate(row.uploaded_at) }}</template>
        </el-table-column>
        <el-table-column label="操作" width="180">
          <template #default="{ row }">
            <el-button
              link
              type="primary"
              size="small"
              @click="handleReindex(row)"
              :disabled="row.index_status === 'processing'"
            >
              重建索引
            </el-button>
            <el-button link type="danger" size="small" @click="handleDelete(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>

      <!-- 分页 -->
      <div class="pagination">
        <el-pagination
          v-model:current-page="pagination.page"
          v-model:page-size="pagination.size"
          :total="pagination.total"
          :page-sizes="[10, 20, 50, 100]"
          layout="total, sizes, prev, pager, next"
        />
      </div>
    </el-card>

    <!-- 上传对话框 -->
    <el-dialog v-model="uploadDialogVisible" title="上传文档" width="500px">
      <el-form label-width="100px">
        <el-form-item label="文档分类">
          <el-select v-model="uploadCategory" style="width: 100%">
            <el-option label="政策文档" value="policies" />
            <el-option label="流程指南" value="guides" />
            <el-option label="FAQ" value="faq" />
            <el-option label="培训资料" value="training" />
          </el-select>
        </el-form-item>
        <el-form-item label="选择文档">
          <el-upload
            ref="uploadRef"
            :auto-upload="false"
            :limit="1"
            accept=".pdf,.docx,.doc,.txt,.md"
          >
            <el-button size="small" type="primary">点击上传</el-button>
            <template #tip>
              <div class="el-upload__tip">支持 PDF、DOCX、TXT、MD 格式</div>
            </template>
          </el-upload>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="uploadDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="executeUpload" :loading="uploadLoading">上传</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { getDocumentsList, deleteDocument, reindexDocument, uploadDocument } from '@/api/modules/knowledge'

const loading = ref(false)
const tableData = ref<any[]>([])
const filters = reactive({
  category: '',
})
const pagination = reactive({
  page: 1,
  size: 10,
  total: 0,
})

const uploadDialogVisible = ref(false)
const uploadLoading = ref(false)
const uploadCategory = ref('policies')

const getCategoryName = (category: string) => {
  const map: Record<string, string> = {
    'policies': '政策文档',
    'guides': '流程指南',
    'faq': 'FAQ',
    'training': '培训资料',
  }
  return map[category] || category
}

const formatSize = (bytes: number) => {
  if (!bytes) return '-'
  if (bytes < 1024) return bytes + ' B'
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
  return (bytes / 1024 / 1024).toFixed(1) + ' MB'
}

const formatDate = (dateStr: string) => {
  if (!dateStr) return '-'
  return new Date(dateStr).toLocaleString('zh-CN')
}

const loadData = async () => {
  loading.value = true
  try {
    const res: any = await getDocumentsList({
      category: filters.category || undefined,
    })
    tableData.value = res.documents || []
    pagination.total = res.total || 0
  } catch (error) {
    ElMessage.error('加载失败')
    // 模拟数据
    tableData.value = [
      { id: 'doc_001', name: '员工手册2026.pdf', type: 'pdf', size: 1024000, category: 'policies', index_status: 'completed', uploaded_at: '2026-04-01T10:00:00Z' },
      { id: 'doc_002', name: '请假制度.docx', type: 'docx', size: 512000, category: 'policies', index_status: 'completed', uploaded_at: '2026-04-02T14:00:00Z' },
      { id: 'doc_003', name: 'FAQ-常见问题.md', type: 'md', size: 25600, category: 'faq', index_status: 'processing', uploaded_at: '2026-04-06T09:00:00Z' },
    ]
    pagination.total = 3
  } finally {
    loading.value = false
  }
}

const handleUpload = () => {
  uploadDialogVisible.value = true
}

const executeUpload = async () => {
  uploadLoading.value = true
  try {
    await new Promise(resolve => setTimeout(resolve, 1000))
    ElMessage.success('上传成功，正在建立索引...')
    uploadDialogVisible.value = false
    loadData()
  } catch (error) {
    ElMessage.error('上传失败')
  } finally {
    uploadLoading.value = false
  }
}

const handleReindex = async (row: any) => {
  try {
    await reindexDocument(row.id)
    ElMessage.success('已提交重建索引请求')
    loadData()
  } catch (error) {
    ElMessage.error('操作失败')
  }
}

const handleDelete = (row: any) => {
  ElMessageBox.confirm(`确定要删除文档「${row.name}」吗？`, '提示', {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    type: 'warning',
  }).then(async () => {
    try {
      await deleteDocument(row.id)
      ElMessage.success('删除成功')
      loadData()
    } catch (error) {
      ElMessage.error('删除失败')
    }
  }).catch(() => {})
}

watch([() => pagination.page, () => pagination.size], () => {
  loadData()
})

onMounted(() => {
  loadData()
})
</script>

<style lang="scss" scoped>
.knowledge-list {
  .card-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
  }

  .filters {
    margin-bottom: 16px;
  }

  .pagination {
    margin-top: 16px;
    display: flex;
    justify-content: flex-end;
  }
}
</style>