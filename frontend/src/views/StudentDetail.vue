<template>
  <div>
    <div class="toolbar">
      <el-button @click="$router.back()">返回</el-button>
    </div>

    <el-card>
      <template #header>
        <span>{{ student.name }} 的详细信息</span>
      </template>
      <div class="info-grid">
        <div class="info-item">
          <span class="label">电话</span>
          <span>{{ student.phone || '-' }}</span>
        </div>
        <div class="info-item">
          <span class="label">家长姓名</span>
          <span>{{ student.parent_name || '-' }}</span>
        </div>
        <div class="info-item">
          <span class="label">家长电话</span>
          <span>{{ student.parent_phone || '-' }}</span>
        </div>
        <div class="info-item">
          <span class="label">生日</span>
          <span>{{ fmtDate(student.birthday) }}</span>
        </div>
        <div class="info-item">
          <span class="label">级别</span>
          <el-tag :type="levelType(student.level)" size="small">{{ levelText(student.level) }}</el-tag>
        </div>
        <div class="info-item">
          <span class="label">备注</span>
          <span>{{ student.remark || '-' }}</span>
        </div>
      </div>
    </el-card>

    <el-card v-if="recentStatus" style="margin-top: 16px;">
      <template #header>
        <span>最近状态变更</span>
      </template>
      <div class="status-card">
        <div class="status-row">
          <span class="label">状态</span>
          <span>
            <span v-if="recentStatus.previous_status">{{ statusText(recentStatus.previous_status) }}</span>
            <span v-if="recentStatus.previous_status" class="arrow"> → </span>
            <el-tag :type="statusType(recentStatus.new_status)" size="small">{{ statusText(recentStatus.new_status) }}</el-tag>
          </span>
        </div>
        <div class="status-row">
          <span class="label">操作人</span>
          <span>{{ recentStatus.operator_name || '-' }}</span>
        </div>
        <div class="status-row">
          <span class="label">操作时间</span>
          <span>{{ fmtDateTime(recentStatus.created_at) }}</span>
        </div>
        <div class="status-row" v-if="recentStatus.remark">
          <span class="label">备注</span>
          <span>{{ recentStatus.remark }}</span>
        </div>
      </div>
    </el-card>

    <el-card style="margin-top: 16px;">
      <template #header>
        <span>报名记录</span>
      </template>
      <el-table :data="enrollments" size="small" border>
        <el-table-column prop="course.name" label="课程" />
        <el-table-column prop="schedule.teacher.name" label="教师" width="100" />
        <el-table-column prop="total_lessons" label="总课时" width="90" />
        <el-table-column prop="used_lessons" label="已用课时" width="90" />
        <el-table-column label="剩余" width="90">
          <template #default="{ row }">{{ row.total_lessons - row.used_lessons }}</template>
        </el-table-column>
        <el-table-column prop="amount" label="金额" width="100">
          <template #default="{ row }">¥{{ row.amount }}</template>
        </el-table-column>
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="statusType(row.status)" size="small">{{ statusText(row.status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="状态流转" width="200">
          <template #default="{ row }">
            <el-button size="small" text @click="showStatusLogs(row)">查看</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-dialog v-model="logsVisible" title="状态流转记录" width="560px">
      <el-table :data="currentLogs" size="small" border>
        <el-table-column prop="previous_status" label="原状态" width="100">
          <template #default="{ row }">{{ row.previous_status ? statusText(row.previous_status) : '-' }}</template>
        </el-table-column>
        <el-table-column prop="new_status" label="新状态" width="100">
          <template #default="{ row }">
            <el-tag :type="statusType(row.new_status)" size="small">{{ statusText(row.new_status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="operator_name" label="操作人" width="100" />
        <el-table-column prop="created_at" label="时间" width="150">
          <template #default="{ row }">{{ fmtDateTime(row.created_at) }}</template>
        </el-table-column>
        <el-table-column prop="remark" label="备注" />
      </el-table>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { getStudent, getEnrollment } from '../api/student.js'
import { getEnrollment as getEnrollmentDetail } from '../api/enrollment.js'

const route = useRoute()
const student = ref({})
const enrollments = ref([])
const recentStatus = ref(null)
const logsVisible = ref(false)
const currentLogs = ref([])

const levelText = (l) => {
  const map = { beginner: '初级', intermediate: '中级', advanced: '高级' }
  return map[l] || l
}
const levelType = (l) => {
  const map = { beginner: 'info', intermediate: 'warning', advanced: 'success' }
  return map[l] || 'info'
}
const statusText = (s) => {
  const map = {
    active: '进行中',
    enrolled: '已报名',
    payed: '已缴费',
    partial_refund: '部分退费',
    transfer_pending: '转班待确认',
    cancelled: '已取消',
    completed: '已完成'
  }
  return map[s] || s
}
const statusType = (s) => {
  const map = {
    active: 'primary',
    enrolled: 'primary',
    payed: 'success',
    partial_refund: 'warning',
    transfer_pending: 'warning',
    cancelled: 'danger',
    completed: 'info'
  }
  return map[s] || 'info'
}
const fmtDate = (d) => {
  if (!d) return '-'
  return d.split('T')[0]
}
const fmtDateTime = (d) => {
  if (!d) return '-'
  const dt = new Date(d)
  return `${dt.getFullYear()}-${String(dt.getMonth() + 1).padStart(2, '0')}-${String(dt.getDate()).padStart(2, '0')} ${String(dt.getHours()).padStart(2, '0')}:${String(dt.getMinutes()).padStart(2, '0')}`
}

async function load() {
  const id = route.params.id
  const data = await getStudent(id)
  student.value = data
  enrollments.value = data.enrollments || []
  recentStatus.value = data.recent_status || null
}

async function showStatusLogs(row) {
  const detail = await getEnrollmentDetail(row.id)
  currentLogs.value = detail.status_logs || []
  logsVisible.value = true
}

onMounted(load)
</script>

<style scoped>
.toolbar { margin-bottom: 16px; }
.info-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px; }
.info-item { display: flex; flex-direction: column; }
.info-item .label { font-size: 12px; color: #999; margin-bottom: 4px; }
.status-card { padding: 8px 0; }
.status-row { display: flex; justify-content: space-between; padding: 6px 0; border-bottom: 1px solid #f0f0f0; }
.status-row:last-child { border-bottom: none; }
.status-row .label { color: #999; }
.arrow { color: #666; margin: 0 4px; }
</style>