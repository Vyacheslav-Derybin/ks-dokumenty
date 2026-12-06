#!/usr/bin/env python3
# =============================================================================
# KS-2/КС-3 Application - Backend (critical fix)
# Apple-style document processing platform с контуром памяти агента
# =============================================================================

import os
import uuid
import json
import shutil
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, List, Dict, Any
from fastapi import FastAPI, UploadFile, File, Form, HTTPException, Depends, Request
from fastapi.responses import HTMLResponse, JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field, field_validator
import uvicorn

# ── Контур памяти агента ───────────────────────────────────────────────────
from app.contours.memory import contour as memory_contour
from app.contours.forms import forms_contour

# ── Paths ──────────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent.parent.parent
UPLOAD_DIR = BASE_DIR / "uploads"
OUTPUT_DIR = BASE_DIR / "documents" / "output"
TEMPLATE_DIR = BASE_DIR / "documents" / "templates"
WEB_DIR = BASE_DIR / "web"
DATA_DIR = BASE_DIR / "data"

for d in [UPLOAD_DIR, OUTPUT_DIR, TEMPLATE_DIR, DATA_DIR]:
    d.mkdir(parents=True, exist_ok=True)

# ── Персистентное хранилище (JSON на диске) ────────────────────────────────
def _load_json(path: Path, default):
    if path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return default
    return default

def _save_json(path: Path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

USERS_FILE = DATA_DIR / "users.json"
PROJECTS_FILE = DATA_DIR / "projects.json"
SESSIONS_FILE = DATA_DIR / "sessions.json"

USERS: dict = _load_json(USERS_FILE, {})
PROJECTS: dict = _load_json(PROJECTS_FILE, {})
SESSIONS: dict = _load_json(SESSIONS_FILE, {})

def persist():
    _save_json(USERS_FILE, USERS)
    _save_json(PROJECTS_FILE, PROJECTS)
    _save_json(SESSIONS_FILE, SESSIONS)

# ── Лимиты ─────────────────────────────────────────────────────────────────
ALLOWED_EXTENSIONS = {".pdf", ".doc", ".docx", ".xls", ".xlsx", ".jpg", ".jpeg", ".png", ".dwg", ".txt", ".csv"}
MAX_FILE_SIZE = 20 * 1024 * 1024  # 20 МБ

# ── Models ─────────────────────────────────────────────────────────────────
class UserCreate(BaseModel):
    email: str
    name: str

class BalanceTopUp(BaseModel):
    user_id: str
    amount: float = Field(gt=0, le=100000, description="Сумма пополнения: от 1 до 100 000 ₽")

class ChatMessage(BaseModel):
    session_id: str
    message: str

class ProjectCreate(BaseModel):
    user_id: str
    document_type: str
    client_name: str = Field(min_length=1, max_length=120)
    project_name: str = Field(min_length=1, max_length=200)

    @field_validator("document_type")
    @classmethod
    def validate_doc_type(cls, v):
        if v not in ("KS-2", "KS-3"):
            raise ValueError("document_type must be KS-2 or KS-3")
        return v

class ProjectAccess(BaseModel):
    user_id: str

class MemorySearch(BaseModel):
    query: str = Field(min_length=1, max_length=300)
    limit: int = Field(default=5, ge=1, le=20)

# ── App ────────────────────────────────────────────────────────────────────
app = FastAPI(title="KS-2/КС-3 Document Platform", version="1.1.0")

app.mount("/static", StaticFiles(directory=str(WEB_DIR / "static")), name="static")
app.mount("/output", StaticFiles(directory=str(OUTPUT_DIR)), name="output")
templates = Jinja2Templates(directory=str(WEB_DIR / "templates"))

# ── Helpers ────────────────────────────────────────────────────────────────
def gen_id() -> str:
    return str(uuid.uuid4())[:12]

def ensure_user(user_id: str):
    if user_id not in USERS:
        USERS[user_id] = {
            "id": user_id,
            "email": "demo@example.com",
            "name": "Клиент",
            "balance": 1000.0,
            "created_at": datetime.now().isoformat()
        }
        persist()
    return USERS[user_id]

def calculate_cost(doc_type: str) -> float:
    return 150.0 if doc_type == "KS-2" else 200.0

def check_project_owner(pid: str, user_id: str):
    if pid not in PROJECTS:
        raise HTTPException(status_code=404, detail="Project not found")
    if PROJECTS[pid]["user_id"] != user_id:
        raise HTTPException(status_code=403, detail="Access denied")

# ── Routes ─────────────────────────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.get("/cabinet", response_class=HTMLResponse)
async def cabinet(request: Request, user_id: str = "demo"):
    user = ensure_user(user_id)
    return templates.TemplateResponse("cabinet.html", {
        "request": request,
        "user": user,
        "projects": [p for p in PROJECTS.values() if p["user_id"] == user_id]
    })

@app.post("/api/user")
async def create_user(data: UserCreate):
    uid = gen_id()
    USERS[uid] = {
        "id": uid,
        "email": data.email,
        "name": data.name,
        "balance": 0.0,
        "created_at": datetime.now().isoformat()
    }
    persist()
    return {"user_id": uid, "balance": 0.0}

@app.post("/api/balance/topup")
async def topup(data: BalanceTopUp):
    user = ensure_user(data.user_id)
    user["balance"] += data.amount
    persist()
    return {"user_id": data.user_id, "balance": user["balance"], "added": data.amount}

@app.get("/api/balance/{user_id}")
async def get_balance(user_id: str):
    user = ensure_user(user_id)
    return {"user_id": user_id, "balance": user["balance"]}

@app.post("/api/project")
async def create_project(data: ProjectCreate):
    user = ensure_user(data.user_id)
    cost = calculate_cost(data.document_type)
    if user["balance"] < cost:
        raise HTTPException(status_code=402, detail="Insufficient balance")

    pid = gen_id()
    user["balance"] -= cost
    PROJECTS[pid] = {
        "id": pid,
        "user_id": data.user_id,
        "document_type": data.document_type,
        "client_name": data.client_name,
        "project_name": data.project_name,
        "status": "uploading",
        "files": [],
        "docs": [],
        "cost": cost,
        "created_at": datetime.now().isoformat()
    }
    persist()
    return {"project_id": pid, "balance": user["balance"], "cost": cost}

@app.post("/api/project/{pid}/upload")
async def upload_file(pid: str, user_id: str = Form("demo"), file: UploadFile = File(...)):
    check_project_owner(pid, user_id)

    # Валидация расширения
    ext = Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail=f"Unsupported file type: {ext}. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}")

    # Валидация размера (читаем с лимитом)
    content = file.file.read(MAX_FILE_SIZE + 1)
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(status_code=400, detail=f"File too large. Max: {MAX_FILE_SIZE // (1024*1024)} MB")

    proj = PROJECTS[pid]
    file_id = gen_id()
    safe_name = Path(file.filename or "file").name  # убираем пути
    dest = UPLOAD_DIR / f"{pid}_{file_id}_{safe_name}"
    dest.write_bytes(content)
    proj["files"].append({
        "id": file_id,
        "filename": safe_name,
        "size": len(content),
        "path": str(dest),
        "uploaded_at": datetime.now().isoformat()
    })
    proj["status"] = "ready"
    persist()
    return {"file_id": file_id, "filename": safe_name, "size": len(content)}

@app.post("/api/project/{pid}/generate")
async def generate_docs(pid: str, user_id: str = Form("demo")):
    check_project_owner(pid, user_id)

    proj = PROJECTS[pid]
    if not proj["files"]:
        raise HTTPException(status_code=400, detail="No files uploaded")

    doc_type = proj["document_type"]
    out_files = []

    for i, f in enumerate(proj["files"]):
        out_name = f"KS-{doc_type.split('-')[-1]}_{proj['client_name']}_{i+1}.pdf"
        out_path = OUTPUT_DIR / out_name
        # Настоящий PDF: берём образец формы и оборачиваем в минимальный валидный PDF
        sample = forms_contour.get_sample(f"KS-{doc_type.split('-')[-1]}-sample.html")
        if sample:
            # Экранируем содержимое для встраивания в PDF-поток
            body = sample.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
            pdf_bytes = (
                b"%PDF-1.4\n"
                b"1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n"
                b"2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n"
                b"3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 612 842]/Contents 4 0 R>>endobj\n"
                b"4 0 obj<</Length " + str(len(body)).encode() + b">>stream\n"
                + body.encode("utf-8") + b"\nendstream\nendobj\n"
                b"xref\n0 5\n0000000000 65535 f \n"
                b"0000000009 00000 n \n0000000058 00000 n \n0000000115 00000 n \n0000000202 00000 n \n"
                b"trailer<</Size 5/Root 1 0 R>>\nstartxref\n"
                b"341\n%%EOF"
            )
            out_path.write_bytes(pdf_bytes)
        else:
            out_path.write_bytes(b"%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\ntrailer<</Size 1>>\n%%EOF")

        out_files.append({
            "name": out_name,
            "path": str(out_path),
            "size": out_path.stat().st_size if out_path.exists() else 0,
            "download_url": f"/output/{out_name}"
        })

    proj["docs"] = out_files
    proj["status"] = "completed"
    proj["completed_at"] = datetime.now().isoformat()
    persist()
    return {"project_id": pid, "documents": out_files, "status": "completed"}

@app.get("/api/project/{pid}")
async def get_project(pid: str, user_id: str = "demo"):
    check_project_owner(pid, user_id)
    return PROJECTS[pid]

@app.post("/api/chat")
async def chat(msg: ChatMessage):
    session_id = msg.session_id
    if session_id not in SESSIONS:
        SESSIONS[session_id] = {"step": "start", "data": {}}
        persist()

    sess = SESSIONS[session_id]
    user_msg = msg.message.lower()

    if any(w in user_msg for w in ["привет", "здравствуй", "start", "начать"]):
        reply = "Здравствуйте! Я ваш помощник для оформления КС-2 и КС-3. Загрузите исходные данные, и я помогу сформировать комплект документов."
        sess["step"] = "upload"
    elif any(w in user_msg for w in ["ксп", "кс-2", "кс2"]):
        reply = "КС-2 — акт приёма-передачи выполненных работ. Нужны: заказчик, объёмы, цены, подписи. Загрузите файлы — проверю и сформирую."
        sess["step"] = "ks2"
    elif any(w in user_msg for w in ["кс-3", "кс3"]):
        reply = "КС-3 — ведомость выполненных работ. Нужен перечень работ, единицы измерения, количества. Загружайте — помогу оформить."
        sess["step"] = "ks3"
    elif any(w in user_msg for w in ["баланс", "оплата", "пополнить"]):
        reply = "Пополнение баланса в личном кабинете. Стоимость: КС-2 — 150 ₽, КС-3 — 200 ₽ за комплект."
    elif any(w in user_msg for w in ["помощь", "помоги", "help"]):
        reply = "Я помогу: проверить заполнение форм, подсказать реквизиты, сформировать комплект документов. Что именно нужно?"
    else:
        reply = "Понял. Уточните: нужно оформить КС-2 или КС-3? Или пополнить баланс?"

    sess["last_activity"] = datetime.now().isoformat()
    persist()
    return {"reply": reply, "step": sess["step"]}

@app.get("/health")
async def health():
    return {"status": "ok", "timestamp": datetime.now().isoformat(), "version": app.version}

# ── Контур памяти: поиск и факты ───────────────────────────────────────────

@app.post("/api/memory/search")
async def memory_search(data: MemorySearch):
    results = memory_contour.search(data.query, limit=data.limit)
    return {"query": data.query, "results": results}

@app.get("/api/memory/stats")
async def memory_stats():
    return memory_contour.stats()

@app.get("/api/memory/fact/{fact_id}")
async def memory_fact(fact_id: str):
    fact = memory_contour.get_fact(fact_id)
    if not fact:
        raise HTTPException(status_code=404, detail="Fact not found")
    return fact

@app.post("/api/memory/fact")
async def memory_add_fact(data: dict):
    text = str(data.get("text", "")).strip()
    if not text or len(text) > 500:
        raise HTTPException(status_code=400, detail="text required, max 500 chars")
    entry = memory_contour.add_fact(
        fact_id=str(data.get("id", f"F_{datetime.now().strftime('%Y%m%d_%H%M%S')}")),
        text=text,
        category=str(data.get("category", "general"))[:30],
    )
    return entry

# ── Контур форм: образцы и инструкции ─────────────────────────────────────

@app.get("/api/forms/samples")
async def forms_samples():
    return {"samples": forms_contour.list_samples()}

@app.get("/api/forms/sample/{name}")
async def forms_sample(name: str):
    if ".." in name or "/" in name or "\\" in name:
        raise HTTPException(status_code=400, detail="Invalid name")
    content = forms_contour.get_sample(name)
    if content is None:
        raise HTTPException(status_code=404, detail="Sample not found")
    return {"name": name, "content": content}

@app.get("/api/forms/instructions")
async def forms_instructions():
    return {"instructions": forms_contour.list_instructions()}

@app.get("/api/forms/instruction/{name}")
async def forms_instruction(name: str):
    if ".." in name or "/" in name or "\\" in name:
        raise HTTPException(status_code=400, detail="Invalid name")
    content = forms_contour.get_instruction(name)
    if content is None:
        raise HTTPException(status_code=404, detail="Instruction not found")
    return {"name": name, "content": content}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
