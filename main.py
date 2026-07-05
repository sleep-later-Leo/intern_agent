from fastapi import FastAPI, UploadFile, File, Form
from core.agent_scheduler import agent_run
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

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)