"""댓글 API 라우터"""
from fastapi import APIRouter, HTTPException, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from typing import Optional
import bleach

from database import get_db
from routers.auth import get_current_user

router = APIRouter()


def sanitize_text(text: str) -> str:
    """XSS 방어를 위한 텍스트 정화"""
    return bleach.clean(text, strip=True)


@router.get("")
async def get_comments(request: Request, post_id: str):
    """댓글 목록 조회"""
    db = get_db()

    try:
        # 댓글 조회 (is_active=true만, parent_id=null인 것만 먼저)
        result = db.table("comments").select("*").eq("post_id", post_id).eq("is_active", True).order("created_at").execute()

        comments = result.data if result.data else []

        # 작성자 정보 추가
        for comment in comments:
            author = db.table("profiles").select("username").eq("id", comment["author_id"]).single().execute()
            comment["author_name"] = author.data["username"] if author.data else "알 수 없음"

        # 계층 구조로 변환 (부모-자식 관계)
        parent_comments = [c for c in comments if c.get("parent_id") is None]
        child_comments = [c for c in comments if c.get("parent_id") is not None]

        # 부모 댓글에 자식 댓글 추가
        for parent in parent_comments:
            parent["replies"] = [c for c in child_comments if c.get("parent_id") == parent["id"]]

        return {"comments": parent_comments, "total_count": len(comments)}

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"댓글 조회 실패: {str(e)}")


@router.post("")
async def create_comment(
    request: Request,
    post_id: str = Form(...),
    content: str = Form(...),
    parent_id: Optional[str] = Form(None)
):
    """댓글 작성"""
    user = await get_current_user(request)
    if not user:
        raise HTTPException(status_code=401, detail="로그인이 필요합니다.")

    db = get_db()

    try:
        # 게시글 존재 확인
        post_result = db.table("posts").select("id").eq("id", post_id).eq("is_active", True).single().execute()
        if not post_result.data:
            raise HTTPException(status_code=404, detail="게시글을 찾을 수 없습니다.")

        # 부모 댓글 확인 (대댓글인 경우)
        if parent_id:
            parent_result = db.table("comments").select("id, parent_id").eq("id", parent_id).eq("is_active", True).single().execute()
            if not parent_result.data:
                raise HTTPException(status_code=404, detail="부모 댓글을 찾을 수 없습니다.")
            # 2단계까지만 허용 (대댓글의 대댓글 불가)
            if parent_result.data.get("parent_id"):
                raise HTTPException(status_code=400, detail="대댓글에는 답글을 달 수 없습니다.")

        # 입력값 검증
        content = sanitize_text(content.strip())
        if len(content) < 1 or len(content) > 1000:
            raise HTTPException(status_code=400, detail="댓글은 1-1000자여야 합니다.")

        # 댓글 저장
        insert_data = {
            "post_id": post_id,
            "author_id": user["id"],
            "content": content,
            "is_active": True
        }
        if parent_id:
            insert_data["parent_id"] = parent_id

        result = db.table("comments").insert(insert_data).execute()

        if result.data:
            # 페이지 새로고침 (해당 게시글로 리다이렉트)
            return RedirectResponse(url=f"/post/{post_id}#comments-section", status_code=303)

        raise HTTPException(status_code=500, detail="댓글 작성에 실패했습니다.")

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"댓글 작성 실패: {str(e)}")


@router.post("/{comment_id}/update")
async def update_comment(
    request: Request,
    comment_id: str,
    content: str = Form(...)
):
    """댓글 수정"""
    user = await get_current_user(request)
    if not user:
        raise HTTPException(status_code=401, detail="로그인이 필요합니다.")

    db = get_db()

    try:
        # 댓글 조회
        comment_result = db.table("comments").select("*").eq("id", comment_id).eq("is_active", True).single().execute()
        if not comment_result.data:
            raise HTTPException(status_code=404, detail="댓글을 찾을 수 없습니다.")

        comment = comment_result.data

        # 권한 확인 (작성자 또는 관리자)
        if comment["author_id"] != user["id"] and not user.get("is_admin", False):
            raise HTTPException(status_code=403, detail="수정 권한이 없습니다.")

        # 입력값 검증
        content = sanitize_text(content.strip())
        if len(content) < 1 or len(content) > 1000:
            raise HTTPException(status_code=400, detail="댓글은 1-1000자여야 합니다.")

        # 댓글 수정
        db.table("comments").update({"content": content}).eq("id", comment_id).execute()

        # 페이지 새로고침
        return RedirectResponse(url=f"/post/{comment['post_id']}#comments-section", status_code=303)

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"댓글 수정 실패: {str(e)}")


@router.post("/{comment_id}/delete")
async def delete_comment(request: Request, comment_id: str):
    """댓글 삭제 (소프트 삭제)"""
    user = await get_current_user(request)
    if not user:
        raise HTTPException(status_code=401, detail="로그인이 필요합니다.")

    db = get_db()

    try:
        # 댓글 조회
        comment_result = db.table("comments").select("*").eq("id", comment_id).eq("is_active", True).single().execute()
        if not comment_result.data:
            raise HTTPException(status_code=404, detail="댓글을 찾을 수 없습니다.")

        comment = comment_result.data

        # 권한 확인 (작성자 또는 관리자)
        if comment["author_id"] != user["id"] and not user.get("is_admin", False):
            raise HTTPException(status_code=403, detail="삭제 권한이 없습니다.")

        # post_id 저장 (리다이렉트용)
        post_id = comment["post_id"]

        # 소프트 삭제
        db.table("comments").update({"is_active": False}).eq("id", comment_id).execute()

        # 대댓글도 함께 삭제
        db.table("comments").update({"is_active": False}).eq("parent_id", comment_id).execute()

        # 페이지 새로고침
        return RedirectResponse(url=f"/post/{post_id}#comments-section", status_code=303)

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"댓글 삭제 실패: {str(e)}")
