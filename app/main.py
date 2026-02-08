"""FastAPI 메인 애플리케이션"""
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from config import get_settings
from routers import auth, pages, posts, comments, admin


@asynccontextmanager
async def lifespan(app: FastAPI):
    """앱 시작/종료 시 실행"""
    # 시작 시
    print("AIZEVA 서버 시작...")
    yield
    # 종료 시
    print("AIZEVA 서버 종료...")


settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    description="AIZEVA 커뮤니티 서비스",
    version="1.0.0",
    lifespan=lifespan
)

# CORS 설정
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 정적 파일 마운트
app.mount("/static", StaticFiles(directory="static"), name="static")

# 템플릿 설정
templates = Jinja2Templates(directory="templates")

# 라우터 등록
app.include_router(auth.router, prefix="/api/auth", tags=["인증"])
app.include_router(posts.router, prefix="/api/posts", tags=["게시글"])
app.include_router(comments.router, prefix="/api/comments", tags=["댓글"])
app.include_router(admin.router, prefix="/api/admin", tags=["관리자"])
app.include_router(pages.router, tags=["페이지"])


@app.get("/health")
async def health_check():
    """헬스 체크 엔드포인트"""
    return {"status": "healthy", "app": settings.app_name}
