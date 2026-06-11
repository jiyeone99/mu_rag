from dotenv import load_dotenv
load_dotenv()
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .database import engine, Base
from .routers import productions, actors, shows, viewing_logs, rag, tags, admin

# 앱 시작 시 테이블 자동 생성
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Musical RAG API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],  # Vite 기본 포트
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(productions.router)
app.include_router(actors.router)
app.include_router(shows.router)
app.include_router(viewing_logs.router)
app.include_router(rag.router)
app.include_router(tags.router)
app.include_router(admin.router)

@app.get("/health")
def health_check():
    return {"status": "ok"}