"""페이지 라우터"""
from fastapi import APIRouter, Request, HTTPException
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse, RedirectResponse
from typing import Optional
from datetime import datetime

from database import get_db
from routers.auth import get_current_user

router = APIRouter()
templates = Jinja2Templates(directory="templates")


def format_datetime(dt_str: str) -> str:
    """날짜/시간 포맷팅"""
    try:
        dt = datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
        return dt.strftime("%Y-%m-%d %H:%M")
    except:
        return dt_str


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


@router.get("/", response_class=HTMLResponse)
async def main_page(request: Request):
    """메인 페이지"""
    user = await get_current_user(request)

    # 게시판 목록 조회
    boards = []
    try:
        db = get_db()
        result = db.table("boards").select("*").order("display_order").execute()
        boards = result.data if result.data else []
    except Exception:
        pass

    return templates.TemplateResponse(
        "pages/main.html",
        {
            "request": request,
            "user": user,
            "boards": boards,
            "current_board": None,
            "posts": []
        }
    )


@router.get("/login", response_class=HTMLResponse)
async def login_page(request: Request, signup: str = None, error: str = None):
    """로그인 페이지"""
    user = await get_current_user(request)
    if user:
        # 이미 로그인된 경우 메인으로 리다이렉트
        from fastapi.responses import RedirectResponse
        return RedirectResponse(url="/", status_code=303)

    message = None
    message_type = None
    if signup == "success":
        message = "회원가입이 완료되었습니다. 로그인해주세요."
        message_type = "success"
    elif error:
        message = error
        message_type = "error"

    return templates.TemplateResponse(
        "pages/login.html",
        {
            "request": request,
            "user": None,
            "message": message,
            "message_type": message_type
        }
    )


@router.get("/signup", response_class=HTMLResponse)
async def signup_page(request: Request, error: str = None):
    """회원가입 페이지"""
    user = await get_current_user(request)
    if user:
        # 이미 로그인된 경우 메인으로 리다이렉트
        return RedirectResponse(url="/", status_code=303)

    return templates.TemplateResponse(
        "pages/signup.html",
        {
            "request": request,
            "user": None,
            "error": error
        }
    )


@router.get("/board/{slug}", response_class=HTMLResponse)
async def board_page(request: Request, slug: str, page: int = 1, q: str = None):
    """게시판 페이지"""
    user = await get_current_user(request)
    db = get_db()

    # 게시판 목록 조회
    boards = []
    try:
        result = db.table("boards").select("*").eq("is_active", True).order("display_order").execute()
        boards = result.data if result.data else []
    except Exception:
        pass

    # 현재 게시판 조회
    current_board = None
    try:
        result = db.table("boards").select("*").eq("slug", slug).eq("is_active", True).single().execute()
        current_board = result.data
    except Exception:
        pass

    if not current_board:
        raise HTTPException(status_code=404, detail="게시판을 찾을 수 없습니다.")

    # 게시글 목록 조회
    posts = []
    limit = 20
    offset = (page - 1) * limit
    total_count = 0

    try:
        # 게시글 조회
        query = db.table("posts").select("*").eq("board_id", current_board["id"]).eq("is_active", True)

        # 검색 조건 추가
        if q and q.strip():
            search_term = q.strip()
            # 제목 또는 내용에서 검색
            query = query.or_(f"title.ilike.*{search_term}*,content.ilike.*{search_term}*")

        result = query.order("is_pinned", desc=True).order("created_at", desc=True).limit(limit).offset(offset).execute()
        posts = result.data if result.data else []

        # 작성자 정보 및 날짜 포맷팅
        for post in posts:
            author = db.table("profiles").select("username").eq("id", post["author_id"]).single().execute()
            post["author_name"] = author.data["username"] if author.data else "알 수 없음"
            post["created_at"] = format_datetime(post["created_at"])

        # 전체 게시글 수 조회 (페이지네이션용) - 검색 조건 포함
        count_query = db.table("posts").select("id").eq("board_id", current_board["id"]).eq("is_active", True)
        if q and q.strip():
            count_query = count_query.or_(f"title.ilike.*{q.strip()}*,content.ilike.*{q.strip()}*")
        count_result = count_query.execute()
        total_count = len(count_result.data) if count_result.data else 0

    except Exception as e:
        print(f"[BOARD PAGE ERROR] {e}")

    # 페이지네이션 정보
    total_pages = (total_count + limit - 1) // limit if total_count > 0 else 1
    can_write = check_write_permission(user, current_board)

    return templates.TemplateResponse(
        "pages/board.html",
        {
            "request": request,
            "user": user,
            "boards": boards,
            "current_board": current_board,
            "posts": posts,
            "page": page,
            "total_pages": total_pages,
            "can_write": can_write,
            "q": q
        }
    )


@router.get("/post/{post_id}", response_class=HTMLResponse)
async def post_detail_page(request: Request, post_id: str):
    """게시글 상세 페이지"""
    user = await get_current_user(request)
    db = get_db()

    # 게시판 목록 조회
    boards = []
    try:
        result = db.table("boards").select("*").eq("is_active", True).order("display_order").execute()
        boards = result.data if result.data else []
    except Exception:
        pass

    # 게시글 조회
    post = None
    try:
        result = db.table("posts").select("*").eq("id", post_id).eq("is_active", True).single().execute()
        post = result.data
    except Exception:
        pass

    if not post:
        raise HTTPException(status_code=404, detail="게시글을 찾을 수 없습니다.")

    # 조회수 증가
    try:
        db.table("posts").update({"view_count": post["view_count"] + 1}).eq("id", post_id).execute()
        post["view_count"] += 1
    except Exception:
        pass

    # 작성자 정보 추가
    try:
        author = db.table("profiles").select("username").eq("id", post["author_id"]).single().execute()
        post["author_name"] = author.data["username"] if author.data else "알 수 없음"
    except Exception:
        post["author_name"] = "알 수 없음"

    # 게시판 정보 추가
    current_board = None
    try:
        result = db.table("boards").select("*").eq("id", post["board_id"]).single().execute()
        current_board = result.data
    except Exception:
        pass

    # 날짜 포맷팅
    post["created_at"] = format_datetime(post["created_at"])
    post["updated_at"] = format_datetime(post["updated_at"])

    # 수정/삭제 권한 확인
    can_edit = user and (post["author_id"] == user["id"] or user.get("is_admin", False))

    # 댓글 목록 조회
    comments = []
    try:
        result = db.table("comments").select("*").eq("post_id", post_id).eq("is_active", True).order("created_at").execute()
        all_comments = result.data if result.data else []

        # 작성자 정보 및 날짜 포맷팅
        for comment in all_comments:
            author = db.table("profiles").select("username").eq("id", comment["author_id"]).single().execute()
            comment["author_name"] = author.data["username"] if author.data else "알 수 없음"
            comment["created_at"] = format_datetime(comment["created_at"])
            # 댓글 수정/삭제 권한
            comment["can_edit"] = user and (comment["author_id"] == user["id"] or user.get("is_admin", False))

        # 계층 구조로 변환 (부모-자식 관계)
        parent_comments = [c for c in all_comments if c.get("parent_id") is None]
        child_comments = [c for c in all_comments if c.get("parent_id") is not None]

        # 부모 댓글에 자식 댓글 추가
        for parent in parent_comments:
            parent["replies"] = [c for c in child_comments if c.get("parent_id") == parent["id"]]

        comments = parent_comments
    except Exception as e:
        print(f"[COMMENT ERROR] {e}")

    return templates.TemplateResponse(
        "pages/post_detail.html",
        {
            "request": request,
            "user": user,
            "boards": boards,
            "current_board": current_board,
            "post": post,
            "can_edit": can_edit,
            "comments": comments
        }
    )


@router.get("/write", response_class=HTMLResponse)
async def write_page(request: Request, board: str = None):
    """글쓰기 페이지"""
    user = await get_current_user(request)
    if not user:
        return RedirectResponse(url="/login", status_code=303)

    db = get_db()

    # 게시판 목록 조회
    boards = []
    try:
        result = db.table("boards").select("*").eq("is_active", True).order("display_order").execute()
        boards = result.data if result.data else []
    except Exception:
        pass

    # 현재 선택된 게시판
    current_board = None
    if board:
        try:
            result = db.table("boards").select("*").eq("slug", board).eq("is_active", True).single().execute()
            current_board = result.data
        except Exception:
            pass

    # 글쓰기 가능한 게시판만 필터링
    writable_boards = [b for b in boards if check_write_permission(user, b)]

    if not writable_boards:
        raise HTTPException(status_code=403, detail="글쓰기 가능한 게시판이 없습니다.")

    return templates.TemplateResponse(
        "pages/write.html",
        {
            "request": request,
            "user": user,
            "boards": boards,
            "writable_boards": writable_boards,
            "current_board": current_board
        }
    )


@router.get("/edit/{post_id}", response_class=HTMLResponse)
async def edit_page(request: Request, post_id: str):
    """글수정 페이지"""
    user = await get_current_user(request)
    if not user:
        return RedirectResponse(url="/login", status_code=303)

    db = get_db()

    # 게시판 목록 조회
    boards = []
    try:
        result = db.table("boards").select("*").eq("is_active", True).order("display_order").execute()
        boards = result.data if result.data else []
    except Exception:
        pass

    # 게시글 조회
    post = None
    try:
        result = db.table("posts").select("*").eq("id", post_id).eq("is_active", True).single().execute()
        post = result.data
    except Exception:
        pass

    if not post:
        raise HTTPException(status_code=404, detail="게시글을 찾을 수 없습니다.")

    # 권한 확인
    if post["author_id"] != user["id"] and not user.get("is_admin", False):
        raise HTTPException(status_code=403, detail="수정 권한이 없습니다.")

    # 게시판 정보
    current_board = None
    try:
        result = db.table("boards").select("*").eq("id", post["board_id"]).single().execute()
        current_board = result.data
    except Exception:
        pass

    return templates.TemplateResponse(
        "pages/edit.html",
        {
            "request": request,
            "user": user,
            "boards": boards,
            "current_board": current_board,
            "post": post
        }
    )


# ==================== 관리자 페이지 ====================

@router.get("/admin", response_class=HTMLResponse)
async def admin_dashboard(request: Request):
    """관리자 대시보드"""
    user = await get_current_user(request)
    if not user:
        return RedirectResponse(url="/login", status_code=303)
    if not user.get("is_admin", False):
        raise HTTPException(status_code=403, detail="관리자 권한이 필요합니다.")

    db = get_db()

    # 통계 조회
    stats = {
        "user_count": 0,
        "post_count": 0,
        "comment_count": 0,
        "board_count": 0
    }

    try:
        # 사용자 수
        users_result = db.table("profiles").select("id").execute()
        stats["user_count"] = len(users_result.data) if users_result.data else 0

        # 게시글 수
        posts_result = db.table("posts").select("id").eq("is_active", True).execute()
        stats["post_count"] = len(posts_result.data) if posts_result.data else 0

        # 댓글 수
        comments_result = db.table("comments").select("id").eq("is_active", True).execute()
        stats["comment_count"] = len(comments_result.data) if comments_result.data else 0

        # 게시판 수
        boards_result = db.table("boards").select("id").eq("is_active", True).execute()
        stats["board_count"] = len(boards_result.data) if boards_result.data else 0
    except Exception:
        pass

    return templates.TemplateResponse(
        "pages/admin.html",
        {
            "request": request,
            "user": user,
            "stats": stats
        }
    )


@router.get("/admin/boards", response_class=HTMLResponse)
async def admin_boards_page(request: Request):
    """게시판 관리 페이지"""
    user = await get_current_user(request)
    if not user:
        return RedirectResponse(url="/login", status_code=303)
    if not user.get("is_admin", False):
        raise HTTPException(status_code=403, detail="관리자 권한이 필요합니다.")

    db = get_db()

    # 모든 게시판 조회 (비활성 포함)
    boards = []
    try:
        result = db.table("boards").select("*").order("display_order").execute()
        boards = result.data if result.data else []

        # 각 게시판의 게시글 수 조회
        for board in boards:
            posts_result = db.table("posts").select("id").eq("board_id", board["id"]).eq("is_active", True).execute()
            board["post_count"] = len(posts_result.data) if posts_result.data else 0
    except Exception:
        pass

    return templates.TemplateResponse(
        "pages/admin_boards.html",
        {
            "request": request,
            "user": user,
            "boards": boards
        }
    )


@router.get("/admin/boards/new", response_class=HTMLResponse)
async def admin_board_new_page(request: Request):
    """게시판 생성 페이지"""
    user = await get_current_user(request)
    if not user:
        return RedirectResponse(url="/login", status_code=303)
    if not user.get("is_admin", False):
        raise HTTPException(status_code=403, detail="관리자 권한이 필요합니다.")

    return templates.TemplateResponse(
        "pages/admin_board_form.html",
        {
            "request": request,
            "user": user,
            "board": None,
            "is_edit": False
        }
    )


@router.get("/admin/boards/{board_id}/edit", response_class=HTMLResponse)
async def admin_board_edit_page(request: Request, board_id: str):
    """게시판 수정 페이지"""
    user = await get_current_user(request)
    if not user:
        return RedirectResponse(url="/login", status_code=303)
    if not user.get("is_admin", False):
        raise HTTPException(status_code=403, detail="관리자 권한이 필요합니다.")

    db = get_db()

    # 게시판 조회
    board = None
    try:
        result = db.table("boards").select("*").eq("id", board_id).single().execute()
        board = result.data
    except Exception:
        pass

    if not board:
        raise HTTPException(status_code=404, detail="게시판을 찾을 수 없습니다.")

    return templates.TemplateResponse(
        "pages/admin_board_form.html",
        {
            "request": request,
            "user": user,
            "board": board,
            "is_edit": True
        }
    )
