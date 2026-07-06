/**
 * API 请求层 — 统一封装后端接口调用
 * 后端 FastAPI 服务运行在 127.0.0.1:8000
 * Vite 开发环境通过 proxy 将 /api 转发到后端
 */
import axios from 'axios'

const http = axios.create({
  baseURL: '/api',
  timeout: 120000 // 普通接口 120 秒超时
})

/**
 * 纯文本对话（知识库问答 / 简历处理均通过此接口）
 * @param {string} query - 用户提问 / 指令
 */
export function chat(query) {
  const form = new FormData()
  form.append('query', query)
  return http.post('/chat', form)
}

/**
 * 带文件上传的对话（文档入库 / 简历解析）
 * @param {File} file - 上传的文件对象
 * @param {string} query - 附带指令
 */
export function chatWithFile(file, query) {
  const form = new FormData()
  form.append('file', file)
  form.append('query', query)
  return http.post('/chat_with_file', form)
}

/** 通用 SSE 解析器 — 连接 + 读取 + 解析事件流 */
function sseFetch(url, form, signal, onEvent) {
  return fetch(url, { method: 'POST', body: form, signal })
    .then(async (response) => {
      if (!response.ok) {
        onEvent({ event: 'error', data: `HTTP ${response.status}` })
        return
      }
      const reader = response.body.getReader()
      const decoder = new TextDecoder()
      let buffer = ''

      while (true) {
        const { done, value } = await reader.read()
        if (done) break

        buffer += decoder.decode(value, { stream: true })
        const lines = buffer.split('\n\n')
        buffer = lines.pop()

        for (const line of lines) {
          if (line.startsWith('data: ')) {
            try {
              const json = JSON.parse(line.slice(6))
              onEvent({ event: json.event, data: json.data })
            } catch {}
          }
        }
      }
    })
    .catch((err) => {
      if (err.name !== 'AbortError') {
        onEvent({ event: 'error', data: err.message })
      }
    })
}

/**
 * 流式对话 — SSE 逐 token 实时推送
 * @param {string} query - 用户提问
 * @param {function} onEvent - 事件回调 ({ event, data })
 * @returns {AbortController} 用于取消请求
 *
 * 事件类型:
 *   status     — 状态提示（"正在分析..."）
 *   tool_start — 工具开始执行
 *   tool_done  — 工具执行完成（含结果摘要）
 *   token      — LLM 输出 token
 *   done       — 对话结束
 *   error      — 异常
 */
export function chatStream(query, onEvent) {
  const controller = new AbortController()
  const form = new FormData()
  form.append('query', query)
  sseFetch('/api/chat/stream', form, controller.signal, onEvent)
  return controller
}

/**
 * 带文件上传的流式对话
 * @param {File} file - 上传的文件对象
 * @param {string} query - 用户提问 / 指令
 * @param {function} onEvent - SSE 事件回调
 * @returns {AbortController}
 */
export function chatStreamWithFile(file, query, onEvent) {
  const controller = new AbortController()
  const form = new FormData()
  form.append('file', file)
  form.append('query', query)
  sseFetch('/api/chat_with_file/stream', form, controller.signal, onEvent)
  return controller
}
