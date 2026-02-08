"""게시글 API 라우터"""
from fastapi import APIRouter, HTTPException, Request, Form
from fastapi.responses import RedirectResponse
from typing import Optional
import bleach

from database import get_db
from routers.auth import get_current_user

router = APIRouter()

# 허용된 HTML 태그 (Quill.js 에디터용)
ALLOWED_TAGS = [
    'p', 'br', 'strong', 'em', 'u', 's', 'h1', 'h2', 'h3',
    'ul', 'ol', 'li', 'blockquote', 'pre', 'code', 'a', 'img'
]
ALLOWED_ATTRIBUTES = {
    'a': ['href', 'target'],
    'img': ['src', 'alt', 'width', 'height']
}


def sanitize_html(content: str) -> str:
    """XSS 방어를 위한 HTML 정화"""
    return bleach.clean(
        content,
        tags=ALLOWED_TAGS,
        attributes=ALLOWED_ATTRIBUTES,
        strip=True
    )


def sanitize_text(text: str) -> str:
    """XSS 방어를 위한 텍스트 정화"""
    return bleach.clean(text, strip=True)


def check_write_permission(user: Optional[dict], board: dict) -> bool:
    """글쓰기 권한 확인"""
    permission = board.get("write_permission", "member")

    if permission == "all":
        return True
    elif permission == "member":
        return user is not None
    elif permission == "admin":
        return user is not None and user.get("is_admin", False)
    return False


@router.get("")
async def get_posts(
    request: Request,
    board_slug: Optional[str] = None,
    page: int = 1,
    limit: int = 20
):
    """게시글 목록 조회"""
    db = get_db()

    try:
        offset = (page - 1) * limit

        # 게시글 조회 (is_active=true만)
        query = db.table("posts").select("*").eq("is_active", True)

        # 게시판 필터
        if board_slug:
            # 게시판 ID 조회
            board_result = db.table("boards").select("id").eq("slug", board_slug).single().execute()
            if board_result.data:
                query = query.eq("board_id", board_result.data["id"])

        # 정렬 및 페이지네이션
        result = query.order("is_pinned", desc=True).order("created_at", desc=True).limit(limit).offset(offset).execute()

        posts = result.data if result.data else []

        # 작성자 정보 추가
        for post in posts:
            author = db.table("profiles").select("username").eq("id", post["author_id"]).single().execute()
            post["author_name"] = author.data["username"] if author.data else "알 수 없음"

        return {"posts": posts, "page": page, "limit": limit}

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"게시글 조회 실패: {str(e)}")


@router.get("/{post_id}")
async def get_post(request: Request, post_id: str):
    """게시글 상세 조회"""
    db = get_db()

    try:
        # 게시글 조회
        result = db.table("posts").select("*").eq("id", post_id).eq("is_active", True).single().execute()

        if not result.data:
            raise HTTPException(status_code=404, detail="게시글을 찾을 수 없습니다.")

        post = result.data

        # 조회수 증가
        db.table("posts").update({"view_count": post["view_count"] + 1}).eq("id", post_id).execute()
        post["view_count"] += 1

        # 작성자 정보 추가
        author = db.table("profiles").select("username").eq("id", post["author_id"]).single().execute()
        post["author_name"] = author.data["username"] if author.data else "알 수 없음"

        # 게시판 정보 추가
        board = db.table("boards").select("*").eq("id", post["board_id"]).single().execute()
        post["board"] = board.data

        return post

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"게시글 조회 실패: {str(e)}")


@router.post("")
async def create_post(
    request: Request,
    board_slug: str = Form(...),
    title: str = Form(...),
    content: str = Form(...)
):
    """게시글 작성"""
    user = await get_current_user(request)
    if not user:
        raise HTTPException(status_code=401, detail="로그인이 필요합니다.")

    db = get_db()

    try:
        # 게시판 조회
        board_result = db.table("boards").select("*").eq("slug", board_slug).eq("is_active", True).single().execute()
        if not board_result.data:
            raise HTTPException(status_code=404, detail="게시판을 찾을 수 없습니다.")

        board = board_result.data

        # 권한 확인
        if not check_write_permission(user, board):
            raise HTTPException(status_code=403, detail="글쓰기 권한이 없습니다.")

        # 입력값 검증
        title = sanitize_text(title.strip())
        if len(title) < 1 or len(title) > 200:
            raise HTTPException(status_code=400, detail="제목은 1-200자여야 합니다.")

        content = sanitize_html(content.strip())
        if len(content) < 1:
            raise HTTPException(status_code=400, detail="내용을 입력해주세요.")

        # 이미지 크기 검증 (Base64 이미지 1MB 제한)
        if "data:image" in content:
            import re
            images = re.findall(r'data:image/[^;]+;base64,[^"\']+', content)
            for img in images:
                # Base64 데이터 크기 계산 (대략적)
                base64_data = img.split(",")[1] if "," in img else ""
                size_bytes = len(base64_data) * 3 / 4
                if size_bytes > 1024 * 1024:  # 1MB
                    raise HTTPException(status_code=400, detail="이미지 크기는 1MB를 초과할 수 없습니다.")

        # 게시글 저장
        result = db.table("posts").insert({
            "board_id": board["id"],
            "author_id": user["id"],
            "title": title,
            "content": content,
            "is_pinned": False,
            "is_active": True
        }).execute()

        if result.data:
            post_id = result.data[0]["id"] if isinstance(result.data, list) else result.data["id"]
            return RedirectResponse(url=f"/post/{post_id}", status_code=303)

        raise HTTPException(status_code=500, detail="게시글 작성에 실패했습니다.")

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"게시글 작성 실패: {str(e)}")


@router.post("/{post_id}/update")
async def update_post(
    request: Request,
    post_id: str,
    title: str = Form(...),
    content: str = Form(...)
):
    """게시글 수정"""
    user = await get_current_user(request)
    if not user:
        raise HTTPException(status_code=401, detail="로그인이 필요합니다.")

    db = get_db()

    try:
        # 게시글 조회
        post_result = db.table("posts").select("*").eq("id", post_id).eq("is_active", True).single().execute()
        if not post_result.data:
            raise HTTPException(status_code=404, detail="게시글을 찾을 수 없습니다.")

        post = post_result.data

        # 권한 확인 (작성자 또는 관리자)
        if post["author_id"] != user["id"] and not user.get("is_admin", False):
            raise HTTPException(status_code=403, detail="수정 권한이 없습니다.")

        # 입력값 검증
        title = sanitize_text(title.strip())
        if len(title) < 1 or len(title) > 200:
            raise HTTPException(status_code=400, detail="제목은 1-200자여야 합니다.")

        content = sanitize_html(content.strip())
        if len(content) < 1:
            raise HTTPException(status_code=400, detail="내용을 입력해주세요.")

        # 게시글 수정
        db.table("posts").update({
            "title": title,
            "content": content
        }).eq("id", post_id).execute()

        return RedirectResponse(url=f"/post/{post_id}", status_code=303)

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"게시글 수정 실패: {str(e)}")


@router.post("/{post_id}/delete")
async def delete_post(request: Request, post_id: str):
    """게시글 삭제 (소프트 삭제)"""
    user = await get_current_user(request)
    if not user:
        raise HTTPException(status_code=401, detail="로그인이 필요합니다.")

    db = get_db()

    try:
        # 게시글 조회
        post_result = db.table("posts").select("*").eq("id", post_id).eq("is_active", True).single().execute()
        if not post_result.data:
            raise HTTPException(status_code=404, detail="게시글을 찾을 수 없습니다.")

        post = post_result.data

        # 권한 확인 (작성자 또는 관리자)
        if post["author_id"] != user["id"] and not user.get("is_admin", False):
            raise HTTPException(status_code=403, detail="삭제 권한이 없습니다.")

        # 게시판 정보 조회 (리다이렉트용)
        board = db.table("boards").select("slug").eq("id", post["board_id"]).single().execute()
        board_slug = board.data["slug"] if board.data else "free"

        # 소프트 삭제
        db.table("posts").update({"is_active": False}).eq("id", post_id).execute()

        return RedirectResponse(url=f"/board/{board_slug}", status_code=303)

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"게시글 삭제 실패: {str(e)}")
