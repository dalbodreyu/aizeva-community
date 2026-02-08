"""Supabase API 클라이언트 설정"""
import httpx
from functools import lru_cache
from typing import Optional, Any
from config import get_settings


class SupabaseAuth:
    """Supabase Auth API 래퍼"""

    def __init__(self, url: str, key: str):
        self.url = url
        self.key = key
        self.auth_url = f"{url}/auth/v1"

    def sign_up(self, credentials: dict) -> dict:
        """회원가입"""
        with httpx.Client() as client:
            response = client.post(
                f"{self.auth_url}/signup",
                headers={
                    "apikey": self.key,
                    "Content-Type": "application/json"
                },
                json={
                    "email": credentials["email"],
                    "password": credentials["password"]
                }
            )
            if response.status_code >= 400:
                error_data = response.json()
                raise Exception(error_data.get("msg", error_data.get("error_description", "회원가입 실패")))
            return response.json()

    def sign_in_with_password(self, credentials: dict) -> dict:
        """로그인"""
        with httpx.Client() as client:
            response = client.post(
                f"{self.auth_url}/token?grant_type=password",
                headers={
                    "apikey": self.key,
                    "Content-Type": "application/json"
                },
                json={
                    "email": credentials["email"],
                    "password": credentials["password"]
                }
            )
            if response.status_code >= 400:
                error_data = response.json()
                raise Exception(error_data.get("msg", error_data.get("error_description", "로그인 실패")))
            return response.json()

    def get_user(self, access_token: str) -> Optional[dict]:
        """현재 사용자 정보 조회"""
        with httpx.Client() as client:
            response = client.get(
                f"{self.auth_url}/user",
                headers={
                    "apikey": self.key,
                    "Authorization": f"Bearer {access_token}"
                }
            )
            if response.status_code >= 400:
                return None
            return response.json()


class SupabaseTable:
    """Supabase REST API 테이블 래퍼"""

    def __init__(self, url: str, key: str, table_name: str):
        self.url = url
        self.key = key
        self.table_name = table_name
        self.rest_url = f"{url}/rest/v1/{table_name}"
        self._query_params = {}
        self._select_columns = "*"
        self._is_single = False

    def select(self, columns: str = "*") -> "SupabaseTable":
        self._select_columns = columns
        return self

    def eq(self, column: str, value: Any) -> "SupabaseTable":
        self._query_params[column] = f"eq.{value}"
        return self

    def neq(self, column: str, value: Any) -> "SupabaseTable":
        self._query_params[column] = f"neq.{value}"
        return self

    def is_(self, column: str, value: Any) -> "SupabaseTable":
        self._query_params[column] = f"is.{value}"
        return self

    def ilike(self, column: str, pattern: str) -> "SupabaseTable":
        """대소문자 구분 없는 패턴 매칭"""
        self._query_params[column] = f"ilike.{pattern}"
        return self

    def or_(self, conditions: str) -> "SupabaseTable":
        """OR 조건 (예: 'title.ilike.*검색어*,content.ilike.*검색어*')"""
        self._query_params["or"] = f"({conditions})"
        return self

    def order(self, column: str, desc: bool = False) -> "SupabaseTable":
        order_str = f"{column}.desc" if desc else column
        self._query_params["order"] = order_str
        return self

    def limit(self, count: int) -> "SupabaseTable":
        self._query_params["limit"] = str(count)
        return self

    def offset(self, count: int) -> "SupabaseTable":
        self._query_params["offset"] = str(count)
        return self

    def single(self) -> "SupabaseTable":
        self._query_params["limit"] = "1"
        self._is_single = True
        return self

    def execute(self) -> dict:
        """쿼리 실행"""
        headers = {
            "apikey": self.key,
            "Authorization": f"Bearer {self.key}",
            "Content-Type": "application/json"
        }

        params = {"select": self._select_columns}
        params.update(self._query_params)

        with httpx.Client() as client:
            response = client.get(self.rest_url, headers=headers, params=params)
            data = response.json() if response.status_code < 400 else []

            # single()이 호출된 경우 첫 번째 항목만 반환
            if "limit" in self._query_params and self._query_params["limit"] == "1":
                return type("Response", (), {"data": data[0] if data else None})()

            return type("Response", (), {"data": data})()

    def insert(self, data: dict) -> "SupabaseTable":
        """데이터 삽입"""
        self._insert_data = data
        return self

    def _execute_insert(self) -> dict:
        """삽입 실행"""
        headers = {
            "apikey": self.key,
            "Authorization": f"Bearer {self.key}",
            "Content-Type": "application/json",
            "Prefer": "return=representation"
        }

        with httpx.Client() as client:
            response = client.post(
                self.rest_url,
                headers=headers,
                json=self._insert_data
            )
            if response.status_code >= 400:
                error_data = response.json()
                raise Exception(error_data.get("message", "삽입 실패"))
            return type("Response", (), {"data": response.json()})()


class SupabaseTableInsert(SupabaseTable):
    """삽입 전용 테이블 래퍼"""

    def __init__(self, url: str, key: str, table_name: str, data: dict):
        super().__init__(url, key, table_name)
        self._insert_data = data

    def execute(self) -> dict:
        """삽입 실행"""
        headers = {
            "apikey": self.key,
            "Authorization": f"Bearer {self.key}",
            "Content-Type": "application/json",
            "Prefer": "return=representation"
        }

        with httpx.Client() as client:
            response = client.post(
                self.rest_url,
                headers=headers,
                json=self._insert_data
            )
            if response.status_code >= 400:
                error_data = response.json()
                raise Exception(error_data.get("message", "삽입 실패"))
            return type("Response", (), {"data": response.json()})()


class SupabaseTableUpdate(SupabaseTable):
    """업데이트 전용 테이블 래퍼"""

    def __init__(self, url: str, key: str, table_name: str, data: dict):
        super().__init__(url, key, table_name)
        self._update_data = data

    def execute(self) -> dict:
        """업데이트 실행"""
        headers = {
            "apikey": self.key,
            "Authorization": f"Bearer {self.key}",
            "Content-Type": "application/json",
            "Prefer": "return=representation"
        }

        # 쿼리 파라미터 구성
        params = dict(self._query_params)

        with httpx.Client() as client:
            response = client.patch(
                self.rest_url,
                headers=headers,
                params=params,
                json=self._update_data
            )
            if response.status_code >= 400:
                error_data = response.json()
                raise Exception(error_data.get("message", "업데이트 실패"))
            data = response.json()
            if self._is_single:
                return type("Response", (), {"data": data[0] if data else None})()
            return type("Response", (), {"data": data})()


class SupabaseTableDelete(SupabaseTable):
    """삭제 전용 테이블 래퍼"""

    def __init__(self, url: str, key: str, table_name: str):
        super().__init__(url, key, table_name)

    def execute(self) -> dict:
        """삭제 실행"""
        headers = {
            "apikey": self.key,
            "Authorization": f"Bearer {self.key}",
            "Content-Type": "application/json",
            "Prefer": "return=representation"
        }

        # 쿼리 파라미터 구성
        params = dict(self._query_params)

        with httpx.Client() as client:
            response = client.delete(
                self.rest_url,
                headers=headers,
                params=params
            )
            if response.status_code >= 400:
                error_data = response.json()
                raise Exception(error_data.get("message", "삭제 실패"))
            data = response.json()
            return type("Response", (), {"data": data})()


class SupabaseClient:
    """Supabase 클라이언트"""

    def __init__(self, url: str, key: str):
        self.url = url
        self.key = key
        self.auth = SupabaseAuth(url, key)

    def table(self, table_name: str) -> SupabaseTable:
        """테이블 접근"""
        return SupabaseTableWrapper(self.url, self.key, table_name)


class SupabaseTableWrapper:
    """테이블 래퍼 (insert/select/update/delete 지원)"""

    def __init__(self, url: str, key: str, table_name: str):
        self.url = url
        self.key = key
        self.table_name = table_name

    def select(self, columns: str = "*") -> SupabaseTable:
        table = SupabaseTable(self.url, self.key, self.table_name)
        return table.select(columns)

    def insert(self, data: dict) -> SupabaseTableInsert:
        return SupabaseTableInsert(self.url, self.key, self.table_name, data)

    def update(self, data: dict) -> SupabaseTableUpdate:
        return SupabaseTableUpdate(self.url, self.key, self.table_name, data)

    def delete(self) -> SupabaseTableDelete:
        return SupabaseTableDelete(self.url, self.key, self.table_name)


@lru_cache()
def get_supabase_client() -> SupabaseClient:
    """Supabase 클라이언트 반환"""
    settings = get_settings()
    return SupabaseClient(
        settings.supabase_url,
        settings.supabase_secret_key
    )


def get_db() -> SupabaseClient:
    """의존성 주입용 Supabase 클라이언트"""
    return get_supabase_client()
