"""pytest 설정"""
import pytest
import sys
import os

# 앱 경로 추가
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


@pytest.fixture(scope="session")
def test_email():
    """테스트용 이메일"""
    return "testuser@example.com"


@pytest.fixture(scope="session")
def test_password():
    """테스트용 비밀번호"""
    return "test123"
