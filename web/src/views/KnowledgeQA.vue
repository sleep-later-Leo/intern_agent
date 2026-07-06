<template>
  <div class="page">
    <h2>知识库问答</h2>
    <p class="desc">上传企业文档（PDF/DOCX/TXT），基于文档内容进行智能问答</p>

    <!-- 文件上传区域 -->
    <FileUploader
      accept=".pdf,.docx,.txt"
      accept-text="PDF / DOCX / TXT"
      @file-change="onFileChange"
    />

    <!-- 上下文提示 -->
    <el-alert
      v-if="uploadedFile"
      type="success"
      :title="'已上传: ' + uploadedFile.name"
      closable
      show-icon
      style="margin-top: 12px"
      @close="uploadedFile = null"
    />

    <!-- 输入区域 -->
    <div class="input-area">
      <el-input
        v-model="query"
        placeholder="输入问题，如：请将文档存入知识库 / 公司的新员工入职流程是什么？"
        clearable
        @keyup.enter="handleSend"
      >
        <template #append>
          <el-button type="primary" :loading="loading" @click="handleSend">
            发送
          </el-button>
        </template>
      </el-input>
    </div>

    <!-- 回答展示区域 -->
    <div v-if="messages.length > 0" class="chat-area">
      <div
        v-for="(msg, i) in messages"
        :key="i"
        class="msg"
        :class="msg.role"
      >
        <div class="msg-header">
          <el-tag :type="msg.role === 'user' ? 'info' : 'success'" size="small">
            {{ msg.role === 'user' ? '用户' : 'AI 助手' }}
          </el-tag>
          <!-- 流式状态提示 -->
          <span v-if="msg.statusText" class="stream-status">
            <el-icon class="is-loading"><Loading /></el-icon>
            {{ msg.statusText }}
          </span>
        </div>
        <div class="msg-body" v-text="msg.content" />
      </div>
    </div>

    <!-- 空状态 -->
    <el-empty v-else description="上传文档并提问开始对话" style="margin-top: 40px" />
  </div>
</template>

<script setup>
import { ref, nextTick, onUnmounted } from 'vue'
import { chatStream, chatStreamWithFile } from '../api'
import FileUploader from '../components/FileUploader.vue'

const query = ref('')           // 当前输入的问题
const loading = ref(false)       // 请求加载状态
const uploadedFile = ref(null)   // 已上传的文件
const messages = ref([])         // 对话消息列表
let streamCtrl = null            // AbortController 引用，用于取消流式请求

/** 文件变化回调 */
function onFileChange(file) {
  uploadedFile.value = file
}

/** 发送消息 — 使用流式接口，实时展示回答 */
function handleSend() {
  const text = query.value.trim()
  const file = uploadedFile.value
  if (!text && !file) return

  // 记录用户消息
  messages.value.push({ role: 'user', content: text || '(上传文件)' })

  // 预插入一条空的 AI 消息，后续流式追加内容
  const aiMsg = { role: 'assistant', content: '', references: [], statusText: '思考中...' }
  messages.value.push(aiMsg)

  loading.value = true

  // 取消上一次未完成的流式请求
  if (streamCtrl) streamCtrl.abort()

  // 根据是否有文件选择流式接口
  const streamCall = file
    ? (cb) => chatStreamWithFile(file, text || '请解析这份文档，支持后续问答', cb)
    : (cb) => chatStream(text, cb)

  streamCtrl = streamCall(({ event, data }) => {
    switch (event) {
      case 'status':
        aiMsg.statusText = data
        break
      case 'tool_start':
        if (data === '文档上传入库' && file) {
          aiMsg.statusText = '正在上传文档并向量化...'
        } else {
          aiMsg.statusText = `正在执行：${data}`
        }
        break
      case 'tool_done':
        aiMsg.statusText = data
        break
      case 'token':
        aiMsg.content += data
        aiMsg.statusText = ''
        nextTick(() => {
          const el = document.querySelector('.chat-area')
          if (el) el.scrollTop = el.scrollHeight
        })
        break
      case 'done':
        aiMsg.statusText = ''  // 清除状态标签，避免残留
        loading.value = false
        query.value = ''
        if (file) uploadedFile.value = null
        break
      case 'error':
        aiMsg.content += aiMsg.content ? '\n' : '' + '请求失败: ' + data
        aiMsg.statusText = ''
        loading.value = false
        break
    }
  })
}

// 组件卸载时取消流式请求
onUnmounted(() => {
  if (streamCtrl) streamCtrl.abort()
})

</script>

<style scoped>
.page {
  max-width: 900px;
  margin: 0 auto;
  padding: 24px;
}
.desc {
  color: #909399;
  margin-bottom: 20px;
}
.input-area {
  margin-top: 20px;
}
.chat-area {
  margin-top: 30px;
}
.msg {
  margin-bottom: 20px;
  padding: 16px;
  border-radius: 8px;
  background: #fff;
  box-shadow: 0 1px 4px rgba(0,0,0,0.06);
}
.msg.user {
  background: #ecf5ff;
}
.msg-header {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 10px;
}
.stream-status {
  font-size: 13px;
  color: #409eff;
}
.msg-body {
  white-space: pre-wrap;
  line-height: 1.7;
  color: #303133;
}
.refs {
  margin-top: 14px;
  padding: 12px;
  background: #fafafa;
  border-radius: 6px;
  border-left: 3px solid #409eff;
}
.refs-title {
  font-weight: 600;
  margin-bottom: 8px;
  color: #606266;
}
.ref-item {
  padding: 8px 0;
  border-bottom: 1px solid #ebeef5;
  font-size: 14px;
}
.ref-item:last-child {
  border-bottom: none;
}
.ref-score {
  color: #67c23a;
  margin-left: 8px;
  font-size: 12px;
}
.ref-snippet {
  color: #909399;
  font-size: 13px;
  margin: 4px 0 0 18px;
}
</style>
