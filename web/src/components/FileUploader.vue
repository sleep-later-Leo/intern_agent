<template>
  <!-- 文件拖拽上传组件 — 支持 PDF/DOCX/TXT -->
  <div
    class="uploader"
    :class="{ 'is-dragover': isDragover }"
    @dragover.prevent="isDragover = true"
    @dragleave.prevent="isDragover = false"
    @drop.prevent="handleDrop"
  >
    <input
      ref="fileInput"
      type="file"
      :accept="accept"
      style="display: none"
      @change="handleSelect"
    />
    <div class="uploader-content" @click="$refs.fileInput.click()">
      <el-icon :size="40" color="#909399">
        <UploadFilled />
      </el-icon>
      <p v-if="!file">将文件拖拽到此处，或 <em>点击上传</em></p>
      <p v-else class="file-selected">
        <el-tag type="success" size="large">{{ file.name }}</el-tag>
        <el-button text type="danger" size="small" @click.stop="clearFile">移除</el-button>
      </p>
      <p class="hint">支持 {{ acceptText }} 格式</p>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'

const props = defineProps({
  accept: { type: String, default: '.pdf,.docx,.txt' },
  acceptText: { type: String, default: 'PDF / DOCX / TXT' }
})

const emit = defineEmits(['file-change'])

const file = ref(null)        // 当前选中的文件
const isDragover = ref(false)  // 是否处于拖拽悬停状态
const fileInput = ref(null)    // 隐藏的 input 引用

/** 拖拽放下时读取文件 */
function handleDrop(e) {
  isDragover.value = false
  const files = e.dataTransfer.files
  if (files.length > 0) setFile(files[0])
}

/** 点击选择文件 */
function handleSelect(e) {
  const files = e.target.files
  if (files.length > 0) setFile(files[0])
}

/** 设置文件并通知父组件 */
function setFile(f) {
  file.value = f
  emit('file-change', f)
}

/** 清除已选文件 */
function clearFile() {
  file.value = null
  if (fileInput.value) fileInput.value.value = ''
  emit('file-change', null)
}
</script>

<style scoped>
.uploader {
  border: 2px dashed #dcdfe6;
  border-radius: 8px;
  padding: 30px;
  text-align: center;
  cursor: pointer;
  transition: border-color 0.3s, background 0.3s;
}
.uploader:hover,
.uploader.is-dragover {
  border-color: #409eff;
  background: #ecf5ff;
}
.uploader-content p {
  margin: 8px 0;
  color: #606266;
}
.uploader-content em {
  color: #409eff;
  font-style: normal;
}
.hint {
  font-size: 12px;
  color: #c0c4cc;
}
.file-selected {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 12px;
}
</style>
