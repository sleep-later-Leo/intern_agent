from fastapi import FastAPI, UploadFile, File, Form
from fastapi.responses import StreamingResponse
from core.agent_scheduler import agent_run, agent_run_stream
import io
from PyPDF2 import PdfReader
from docx import Document

app = FastAPI(title="双Agent项目：知识库+简历优化助手")

# 读取PDF/Word文本工具函数
def extract_text(file: UploadFile):
    suffix = file.filename.split(".")[-1].lower()
    content = file.file.read()
    stream = io.BytesIO(content)
    text = ""
    if suffix == "pdf":
        reader = PdfReader(stream)
        for page in reader.pages:
            text += page.extract_text()
    elif suffix == "docx":
        doc = Document(stream)
        for para in doc.paragraphs:
            text += para.text
    elif suffix == "txt":
        text = stream.read().decode("utf-8")
    return text

# 通用对话接口（无文件，纯提问）
@app.post("/chat")
async def chat(query: str = Form(...)):
    res = await agent_run(user_query=query)
    return res

# 带文档上传的对话接口（知识库/简历上传共用）
@app.post("/chat_with_file")
async def chat_upload(file: UploadFile = File(...), query: str = Form(...)):
    text = extract_text(file)
    res = await agent_run(
        user_query=query,
        file_text=text,
        file_name=file.filename
    )
    return res

# ======================== 流式 SSE 接口 ========================

@app.post("/chat/stream")
async def chat_stream(query: str = Form(...)):
    """流式对话 — SSE 实时推送 Token 和工具进度"""
    return StreamingResponse(
        agent_run_stream(user_query=query),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no"  # 禁用 nginx 缓冲
        }
    )

@app.post("/chat_with_file/stream")
async def chat_upload_stream(file: UploadFile = File(...), query: str = Form(...)):
    """带文档上传的流式对话"""
    text = extract_text(file)
    return StreamingResponse(
        agent_run_stream(user_query=query, file_text=text, file_name=file.filename),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no"
        }
    )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)