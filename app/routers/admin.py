"""관리자 API 라우터"""
from fastapi import APIRouter, HTTPException, Request, Form
from fastapi.responses import RedirectResponse
from typing import Optional
from functools import wraps
import bleach

from database import get_db
from routers.auth import get_current_user

router = APIRouter()


def sanitize_text(text: str) -> str:
    """XSS 방어를 위한 텍스트 정화"""
    return bleach.clean(text, strip=True)


async def require_admin(request: Request) -> dict:
    """관리자 권한 확인"""
    user = await get_current_user(request)
    if not user:
        raise HTTPException(status_code=401, detail="로그인이 필요합니다.")
    if not user.get("is_admin", False):
        raise HTTPException(status_code=403, detail="관리자 권한이 필요합니다.")
    return user


# ==================== 게시판 관리 ====================

@router.get("/boards")
async def list_boards(request: Request):
    """게시판 목록 조회 (관리자용)"""
    await require_admin(request)
    db = get_db()

    try:
        result = db.table("boards").select("*").order("display_order").execute()
        boards = result.data if result.data else []
        return {"boards": boards}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"게시판 조회 실패: {str(e)}")


@router.post("/boards")
async def create_board(
    request: Request,
    name: str = Form(...),
    slug: str = Form(...),
    description: str = Form(""),
    write_permission: str = Form("member"),
    display_order: int = Form(0)
):
    """게시판 생성"""
    await require_admin(request)
    db = get_db()

    try:
        # 입력값 정화 및 검증
        name = sanitize_text(name.strip())
        slug = sanitize_text(slug.strip().lower())
        description = sanitize_text(description.strip())

        if len(name) < 1 or len(name) > 50:
            raise HTTPException(status_code=400, detail="게시판 이름은 1-50자여야 합니다.")

        if len(slug) < 1 or len(slug) > 30:
            raise HTTPException(status_code=400, detail="슬러그는 1-30자여야 합니다.")

        # 슬러그 형식 검증 (영문, 숫자, 하이픈만)
        import re
        if not re.match(r'^[a-z0-9-]+$', slug):
            raise HTTPException(status_code=400, detail="슬러그는 영문 소문자, 숫자, 하이픈만 사용할 수 있습니다.")

        # 권한 값 검증
        if write_permission not in ['all', 'member', 'admin']:
            raise HTTPException(status_code=400, detail="잘못된 권한 값입니다.")

        # 중복 슬러그 확인
        existing = db.table("boards").select("id").eq("slug", slug).execute()
        if existing.data and len(existing.data) > 0:
            raise HTTPException(status_code=400, detail="이미 사용 중인 슬러그입니다.")

        # 게시판 생성
        result = db.table("boards").insert({
            "name": name,
            "slug": slug,
            "description": description,
            "write_permission": write_permission,
            "display_order": display_order,
            "is_active": True
        }).execute()

        if result.data:
            return RedirectResponse(url="/admin/boards", status_code=303)

        raise HTTPException(status_code=500, detail="게시판 생성에 실패했습니다.")

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"게시판 생성 실패: {str(e)}")


@router.post("/boards/{board_id}/update")
async def update_board(
    request: Request,
    board_id: str,
    name: str = Form(...),
    description: str = Form(""),
    write_permission: str = Form("member"),
    display_order: int = Form(0),
    is_active: bool = Form(True)
):
    """게시판 수정"""
    await require_admin(request)
    db = get_db()

    try:
        # 게시판 존재 확인
        board_result = db.table("boards").select("*").eq("id", board_id).single().execute()
        if not board_result.data:
            raise HTTPException(status_code=404, detail="게시판을 찾을 수 없습니다.")

        # 입력값 정화 및 검증
        name = sanitize_text(name.strip())
        description = sanitize_text(description.strip())

        if len(name) < 1 or len(name) > 50:
            raise HTTPException(status_code=400, detail="게시판 이름은 1-50자여야 합니다.")

        if write_permission not in ['all', 'member', 'admin']:
            raise HTTPException(status_code=400, detail="잘못된 권한 값입니다.")

        # 게시판 수정
        db.table("boards").update({
            "name": name,
            "description": description,
            "write_permission": write_permission,
            "display_order": display_order,
            "is_active": is_active
        }).eq("id", board_id).execute()

        return RedirectResponse(url="/admin/boards", status_code=303)

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"게시판 수정 실패: {str(e)}")


@router.post("/boards/{board_id}/delete")
async def delete_board(request: Request, board_id: str):
    """게시판 삭제 (소프트 삭제)"""
    await require_admin(request)
    db = get_db()

    try:
        # 게시판 존재 확인
        board_result = db.table("boards").select("*").eq("id", board_id).single().execute()
        if not board_result.data:
            raise HTTPException(status_code=404, detail="게시판을 찾을 수 없습니다.")

        # 소프트 삭제 (is_active = False)
        db.table("boards").update({"is_active": False}).eq("id", board_id).execute()

        return RedirectResponse(url="/admin/boards", status_code=303)

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"게시판 삭제 실패: {str(e)}")


@router.post("/boards/{board_id}/restore")
async def restore_board(request: Request, board_id: str):
    """게시판 복원"""
    await require_admin(request)
    db = get_db()

    try:
        # 게시판 존재 확인
        board_result = db.table("boards").select("*").eq("id", board_id).single().execute()
        if not board_result.data:
            raise HTTPException(status_code=404, detail="게시판을 찾을 수 없습니다.")

        # 복원
        db.table("boards").update({"is_active": True}).eq("id", board_id).execute()

        return RedirectResponse(url="/admin/boards", status_code=303)

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"게시판 복원 실패: {str(e)}")


# ==================== 통계 ====================

@router.get("/stats")
async def get_stats(request: Request):
    """관리자 대시보드 통계"""
    await require_admin(request)
    db = get_db()

    try:
        # 사용자 수
        users_result = db.table("profiles").select("id").execute()
        user_count = len(users_result.data) if users_result.data else 0

        # 게시글 수
        posts_result = db.table("posts").select("id").eq("is_active", True).execute()
        post_count = len(posts_result.data) if posts_result.data else 0

        # 댓글 수
        comments_result = db.table("comments").select("id").eq("is_active", True).execute()
        comment_count = len(comments_result.data) if comments_result.data else 0

        # 게시판 수
        boards_result = db.table("boards").select("id").eq("is_active", True).execute()
        board_count = len(boards_result.data) if boards_result.data else 0

        return {
            "user_count": user_count,
            "post_count": post_count,
            "comment_count": comment_count,
            "board_count": board_count
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"통계 조회 실패: {str(e)}")
