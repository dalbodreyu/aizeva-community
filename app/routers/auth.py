"""인증 API 라우터"""
from fastapi import APIRouter, HTTPException, Response, Request, Form
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, EmailStr
from typing import Optional
import secrets
import bleach

from database import get_db
from config import get_settings

router = APIRouter()
settings = get_settings()


class UserResponse(BaseModel):
    """사용자 응답"""
    id: str
    email: str
    username: str
    is_admin: bool


def sanitize_input(text: str) -> str:
    """XSS 방어를 위한 입력값 정화"""
    return bleach.clean(text, strip=True)


def set_auth_cookies(response: Response, access_token: str, refresh_token: str):
    """인증 쿠키 설정"""
    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        max_age=3600  # 1시간
    )
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        max_age=604800  # 7일
    )


def clear_auth_cookies(response: Response):
    """인증 쿠키 삭제"""
    response.delete_cookie("access_token")
    response.delete_cookie("refresh_token")


def generate_csrf_token() -> str:
    """CSRF 토큰 생성"""
    return secrets.token_urlsafe(32)


def set_csrf_cookie(response: Response, token: str):
    """CSRF 쿠키 설정 (Double Submit Cookie)"""
    response.set_cookie(
        key="csrf_token",
        value=token,
        httponly=False,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        max_age=3600
    )


async def get_current_user(request: Request) -> Optional[dict]:
    """현재 로그인된 사용자 반환"""
    access_token = request.cookies.get("access_token")
    if not access_token:
        return None

    try:
        db = get_db()
        # Supabase에서 사용자 정보 조회
        user_data = db.auth.get_user(access_token)
        if user_data and user_data.get("id"):
            user_id = user_data.get("id")
            user_email = user_data.get("email")
            # profiles 테이블에서 추가 정보 조회
            profile = db.table("profiles").select("*").eq("id", user_id).single().execute()
            if profile.data:
                return {
                    "id": user_id,
                    "email": user_email,
                    "username": profile.data.get("username", ""),
                    "is_admin": profile.data.get("is_admin", False)
                }
        return None
    except Exception:
        return None


@router.post("/signup")
async def signup(
    request: Request,
    email: str = Form(...),
    username: str = Form(...),
    password: str = Form(...),
    password_confirm: str = Form(...)
):
    """회원가입"""
    # 입력값 정화
    email = sanitize_input(email)
    username = sanitize_input(username)

    # 비밀번호 확인
    if password != password_confirm:
        raise HTTPException(status_code=400, detail="비밀번호가 일치하지 않습니다.")

    # 비밀번호 길이 검증
    if len(password) < 6:
        raise HTTPException(status_code=400, detail="비밀번호는 6자 이상이어야 합니다.")

    # 사용자명 길이 검증
    if len(username) < 2 or len(username) > 20:
        raise HTTPException(status_code=400, detail="사용자명은 2-20자여야 합니다.")

    try:
        db = get_db()

        # Supabase Auth로 사용자 생성
        auth_response = db.auth.sign_up({
            "email": email,
            "password": password
        })

        # 응답에서 user 정보 추출
        user_data = auth_response.get("user")
        if not user_data:
            raise HTTPException(status_code=400, detail="회원가입에 실패했습니다.")

        user_id = user_data.get("id")

        # profiles 테이블에 사용자 정보 저장
        db.table("profiles").insert({
            "id": user_id,
            "email": email,
            "username": username,
            "is_admin": False
        }).execute()

        # 회원가입 성공 후 로그인 페이지로 리다이렉트
        return RedirectResponse(url="/login?signup=success", status_code=303)

    except HTTPException:
        raise
    except Exception as e:
        import traceback
        print(f"[SIGNUP ERROR] {e}")
        print(traceback.format_exc())
        error_msg = str(e)
        if "already registered" in error_msg.lower() or "already exists" in error_msg.lower():
            raise HTTPException(status_code=400, detail="이미 등록된 이메일입니다.")
        raise HTTPException(status_code=500, detail=f"서버 오류: {error_msg}")


@router.post("/login")
async def login(
    request: Request,
    email: str = Form(...),
    password: str = Form(...)
):
    """로그인"""
    email = sanitize_input(email)

    try:
        db = get_db()

        # Supabase Auth로 로그인
        auth_response = db.auth.sign_in_with_password({
            "email": email,
            "password": password
        })

        # 응답에서 토큰 추출
        access_token = auth_response.get("access_token")
        refresh_token = auth_response.get("refresh_token")

        if not access_token:
            raise HTTPException(status_code=401, detail="이메일 또는 비밀번호가 올바르지 않습니다.")

        # 쿠키 설정
        response = RedirectResponse(url="/", status_code=303)
        set_auth_cookies(response, access_token, refresh_token)

        # CSRF 토큰 설정
        csrf_token = generate_csrf_token()
        set_csrf_cookie(response, csrf_token)

        return response

    except HTTPException:
        raise
    except Exception as e:
        error_msg = str(e)
        if "invalid" in error_msg.lower() or "credentials" in error_msg.lower():
            raise HTTPException(status_code=401, detail="이메일 또는 비밀번호가 올바르지 않습니다.")
        raise HTTPException(status_code=500, detail="서버 오류가 발생했습니다.")


@router.post("/logout")
async def logout(request: Request):
    """로그아웃"""
    response = RedirectResponse(url="/", status_code=303)
    clear_auth_cookies(response)
    response.delete_cookie("csrf_token")
    return response


@router.get("/me")
async def get_me(request: Request):
    """현재 사용자 정보"""
    user = await get_current_user(request)
    if not user:
        raise HTTPException(status_code=401, detail="로그인이 필요합니다.")
    return UserResponse(**user)
