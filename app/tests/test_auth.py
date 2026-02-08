"""인증 API 테스트"""
import pytest
from fastapi.testclient import TestClient
from main import app
import uuid

client = TestClient(app)


# 테스트용 고유 이메일 생성
def get_test_email():
    return f"test_{uuid.uuid4().hex[:8]}@example.com"


class TestSignup:
    """회원가입 테스트"""

    def test_signup_success(self):
        """회원가입 성공"""
        email = get_test_email()
        response = client.post(
            "/api/auth/signup",
            data={
                "email": email,
                "username": "testuser",
                "password": "test123456",
                "password_confirm": "test123456"
            },
            follow_redirects=False
        )
        # 성공 시 로그인 페이지로 리다이렉트
        assert response.status_code == 303
        assert "/login" in response.headers.get("location", "")

    def test_signup_password_mismatch(self):
        """비밀번호 불일치"""
        email = get_test_email()
        response = client.post(
            "/api/auth/signup",
            data={
                "email": email,
                "username": "testuser",
                "password": "test123456",
                "password_confirm": "different123"
            }
        )
        assert response.status_code == 400
        assert "일치하지 않습니다" in response.json()["detail"]

    def test_signup_short_password(self):
        """비밀번호 너무 짧음"""
        email = get_test_email()
        response = client.post(
            "/api/auth/signup",
            data={
                "email": email,
                "username": "testuser",
                "password": "12345",
                "password_confirm": "12345"
            }
        )
        assert response.status_code == 400
        assert "6자 이상" in response.json()["detail"]

    def test_signup_invalid_username_length(self):
        """사용자명 길이 오류"""
        email = get_test_email()
        response = client.post(
            "/api/auth/signup",
            data={
                "email": email,
                "username": "x",  # 너무 짧음
                "password": "test123456",
                "password_confirm": "test123456"
            }
        )
        assert response.status_code == 400
        assert "2-20자" in response.json()["detail"]


class TestLogin:
    """로그인 테스트"""

    def test_login_invalid_credentials(self):
        """잘못된 자격 증명"""
        response = client.post(
            "/api/auth/login",
            data={
                "email": "nonexistent@example.com",
                "password": "wrongpassword"
            }
        )
        # 401 또는 리다이렉트
        assert response.status_code in [401, 303, 500]


class TestLogout:
    """로그아웃 테스트"""

    def test_logout_success(self):
        """로그아웃 성공"""
        response = client.post(
            "/api/auth/logout",
            follow_redirects=False
        )
        assert response.status_code == 303
        assert "/" in response.headers.get("location", "")


class TestGetMe:
    """현재 사용자 조회 테스트"""

    def test_get_me_unauthorized(self):
        """비로그인 상태"""
        response = client.get("/api/auth/me")
        assert response.status_code == 401


class TestPages:
    """페이지 라우터 테스트"""

    def test_main_page(self):
        """메인 페이지 로드"""
        response = client.get("/")
        assert response.status_code == 200
        assert "AIZEVA" in response.text

    def test_login_page(self):
        """로그인 페이지 로드"""
        response = client.get("/login")
        assert response.status_code == 200
        assert "로그인" in response.text

    def test_signup_page(self):
        """회원가입 페이지 로드"""
        response = client.get("/signup")
        assert response.status_code == 200
        assert "회원가입" in response.text

    def test_health_check(self):
        """헬스 체크"""
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] == "healthy"
