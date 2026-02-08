## 빈번한 실수와 해결 방법

### 1. Supabase API 키 형식
**문제**: 새로운 형식의 Supabase 키(`sb_secret_...`)를 supabase-py 라이브러리에서 사용하면 "Invalid API key" 오류 발생

**해결**: database.py에서 httpx를 사용하여 직접 REST API 호출
```python
# supabase-py 대신 직접 API 호출
import httpx
response = client.post(
    f"{auth_url}/signup",
    headers={"apikey": key},
    json={...}
)
```

### 2. Email confirmation 설정
**문제**: 회원가입 시 "email rate limit exceeded" 오류

**해결**: Supabase Dashboard > Authentication > Providers > Email에서 "Confirm email" 비활성화

### 3. 테이블 생성 순서
**문제**: profiles 테이블이 auth.users를 참조하므로, Supabase Auth가 먼저 설정되어 있어야 함

**해결**:
1. 먼저 Supabase Auth 설정 (Email confirmation OFF)
2. 그 다음 SQL 스크립트로 테이블 생성

### 4. Playwright MCP 브라우저 충돌
**문제**: "기존 브라우저 세션에서 여는 중입니다" 오류로 브라우저 실행 실패

**해결**: 모든 Chrome 프로세스 종료 후 다시 시도
```bash
pkill -f "Google Chrome"
```

### 5. Form 데이터 전송
**문제**: API에서 Form 데이터를 받지 못함

**해결**: FastAPI에서 `Form(...)` 사용
```python
from fastapi import Form

@router.post("/signup")
async def signup(
    email: str = Form(...),
    password: str = Form(...)
):
```

### 6. 쿠키 설정
**문제**: 로그인 후 쿠키가 설정되지 않음

**해결**: Response 객체에 쿠키 설정 후 반환
```python
response = RedirectResponse(url="/", status_code=303)
response.set_cookie(key="access_token", value=token, httponly=True)
return response
```

### 7. Supabase REST API 쿼리 파라미터
**문제**: eq 필터가 적용되지 않음

**해결**: PostgREST 형식으로 파라미터 전달
```python
params = {"column_name": "eq.value"}
```
