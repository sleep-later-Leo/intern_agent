<template>
  <div class="page">
    <h2>简历智能优化</h2>
    <p class="desc">上传简历 PDF，自动解析 → 匹配 JD → 优化措辞 → 生成面试题</p>

    <!-- 步骤条 -->
    <el-steps :active="step" align-center style="margin-bottom: 30px">
      <el-step title="上传简历" />
      <el-step title="填写 JD" />
      <el-step title="匹配分析" />
      <el-step title="简历优化" />
      <el-step title="面试题" />
    </el-steps>

    <!-- Step 0: 上传简历 -->
    <div v-if="step === 0">
      <FileUploader
        accept=".pdf"
        accept-text="PDF 简历文件"
        @file-change="onResumeFileChange"
      />
      <div v-if="resumeFile" style="margin-top: 16px; text-align: center">
        <el-button type="primary" :loading="parsing" @click="parseResume">
          解析简历
        </el-button>
      </div>
    </div>

    <!-- Step 1: 填写 JD -->
    <div v-else-if="step === 1">
      <el-alert
        v-if="resumeInfo"
        type="success"
        title="简历解析完成"
        :closable="false"
        show-icon
        style="margin-bottom: 16px"
      />
      <el-input
        v-model="jdText"
        type="textarea"
        :rows="6"
        placeholder="粘贴目标岗位 JD，例如：
岗位：高级前端工程师
要求：精通 React/Vue，3年以上经验，有大型项目架构经验..."
      />
      <div style="margin-top: 16px; text-align: center">
        <el-button @click="step = 0">上一步</el-button>
        <el-button type="primary" :disabled="!jdText.trim()" @click="step = 2">
          下一步 - 开始匹配
        </el-button>
      </div>
    </div>

    <!-- Step 2-4: 结果展示 + 操作按钮 -->
    <div v-else>
      <!-- 操作按钮栏 -->
      <div class="action-bar">
        <el-button
          :type="step === 2 ? 'primary' : ''"
          :loading="matching"
          @click="doMatch"
        >
          人岗匹配
        </el-button>
        <el-button
          :type="step === 3 ? 'primary' : ''"
          :loading="optimizing"
          :disabled="!matchResult"
          @click="doOptimize"
        >
          简历优化
        </el-button>
        <el-button
          :type="step === 4 ? 'primary' : ''"
          :loading="generating"
          :disabled="!matchResult"
          @click="doGenerateQuestions"
        >
          生成面试题
        </el-button>
        <el-button @click="reset">重新开始</el-button>
      </div>

      <!-- 结果面板 -->
      <div v-if="currentResult || streamingText || streamStatus || matching || optimizing || generating" class="result-panel">
        <!-- 流式进度指示 -->
        <el-alert
          v-if="streamStatus"
          :title="streamStatus"
          type="info"
          :closable="false"
          show-icon
          style="margin-bottom: 12px"
        />
        <div class="result-content" v-html="formatResult(streamingText || currentResult)" />
      </div>
      <el-empty v-else description="点击上方按钮开始分析" />
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onUnmounted } from 'vue'
import { chat, chatWithFile, chatStream } from '../api'
import FileUploader from '../components/FileUploader.vue'

const step = ref(0)             // 当前步骤 0-4
const resumeFile = ref(null)    // 简历文件
const resumeInfo = ref(null)    // 简历解析结果（文本）
const jdText = ref('')          // 岗位 JD 文本

const parsing = ref(false)      // 简历解析中
const matching = ref(false)     // 匹配中
const optimizing = ref(false)   // 优化中
const generating = ref(false)   // 面试题生成中

const matchResult = ref(null)      // 匹配分析结果
const optimizeResult = ref(null)   // 简历优化结果
const questionResult = ref(null)   // 面试题结果

// 流式输出相关状态
const streamingText = ref('')      // 实时累计的流式文本
const streamStatus = ref('')       // 当前状态提示
let streamCtrl = null              // AbortController 引用

/** 当前步骤对应的结果 */
const currentResult = computed(() => {
  if (step.value === 2) return matchResult.value
  if (step.value === 3) return optimizeResult.value
  if (step.value === 4) return questionResult.value
  return null
})

/** 文件变化回调 */
function onResumeFileChange(file) {
  resumeFile.value = file
}

/** 解析简历 — 调用 /chat_with_file */
async function parseResume() {
  if (!resumeFile.value) return
  parsing.value = true
  try {
    const res = await chatWithFile(
      resumeFile.value,
      '请解析这份简历，提取教育背景、技术栈、项目经历、实习经验、个人信息'
    )
    resumeInfo.value = res.data.answer || JSON.stringify(res.data)
    step.value = 1  // 进入 JD 输入步骤
  } catch (e) {
    alert('简历解析失败: ' + (e.response?.data?.detail || e.message))
  } finally {
    parsing.value = false
  }
}

/** 通用流式请求封装 — 处理 status/token/tool 事件 */
function startStream(queryText, loadingRef, resultRef) {
  // 取消上一次流式请求
  if (streamCtrl) streamCtrl.abort()

  loadingRef.value = true
  streamingText.value = ''
  streamStatus.value = '正在处理...'
  resultRef.value = null

  streamCtrl = chatStream(queryText, ({ event, data }) => {
    switch (event) {
      case 'status':
        streamStatus.value = data
        break
      case 'tool_start':
        streamStatus.value = `正在执行：${data}`
        break
      case 'tool_done':
        streamStatus.value = data
        break
      case 'token':
        streamingText.value += data
        break
      case 'done':
        resultRef.value = streamingText.value
        streamingText.value = ''
        streamStatus.value = ''
        loadingRef.value = false
        break
      case 'error':
        resultRef.value = '请求失败: ' + data
        streamingText.value = ''
        streamStatus.value = ''
        loadingRef.value = false
        break
    }
  })
}

/** 人岗匹配 — 流式 */
function doMatch() {
  step.value = 2
  startStream(
    `请对比以下简历信息和岗位JD，计算匹配度，输出技能重合/缺失清单、优势短板、提升建议。\n\n` +
    `=== 简历信息 ===\n${resumeInfo.value}\n\n=== 岗位JD ===\n${jdText.value}`,
    matching,
    matchResult
  )
}

/** 简历优化 — 流式 */
function doOptimize() {
  step.value = 3
  startStream(
    `请根据以下匹配诊断结果和原始简历，优化简历措辞，使用STAR法则量化项目成果，对齐JD关键词提高ATS通过率。\n\n` +
    `=== 匹配诊断 ===\n${matchResult.value}\n\n=== 原始简历 ===\n${resumeInfo.value}`,
    optimizing,
    optimizeResult
  )
}

/** 生成面试题 — 流式 */
function doGenerateQuestions() {
  step.value = 4
  startStream(
    `请根据以下岗位JD和候选人简历，生成岗位针对性面试题（覆盖技术基础、项目深挖、系统设计、行为面试、短板验证五大维度，每个维度1道共5道题），并附带参考答案。\n\n` +
    `=== 岗位JD ===\n${jdText.value}\n\n=== 简历信息 ===\n${resumeInfo.value}`,
    generating,
    questionResult
  )
}

/** 重置全部状态 */
function reset() {
  if (streamCtrl) streamCtrl.abort()
  step.value = 0
  resumeFile.value = null
  resumeInfo.value = null
  jdText.value = ''
  matchResult.value = null
  optimizeResult.value = null
  questionResult.value = null
  streamingText.value = ''
  streamStatus.value = ''
}

// 组件卸载时取消流式请求
onUnmounted(() => {
  if (streamCtrl) streamCtrl.abort()
})

/** 简单格式化 AI 返回文本为 HTML（换行转换） */
function formatResult(text) {
  if (!text) return ''
  return text
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/\n/g, '<br>')
    .replace(/^### (.+)$/gm, '<h4>$1</h4>')
    .replace(/\*\*(.+?)\*\*/g, '<b>$1</b>')
}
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
.action-bar {
  display: flex;
  gap: 10px;
  justify-content: center;
  margin-bottom: 20px;
  flex-wrap: wrap;
}
.result-panel {
  background: #fff;
  border-radius: 8px;
  padding: 24px;
  box-shadow: 0 1px 4px rgba(0,0,0,0.06);
  min-height: 200px;
}
.result-content {
  line-height: 1.8;
  color: #303133;
  white-space: pre-wrap;
}
.result-content :deep(h4) {
  color: #409eff;
  margin: 16px 0 8px;
}
.result-content :deep(b) {
  color: #e6a23c;
}
</style>
