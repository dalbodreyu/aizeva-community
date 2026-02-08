# AIZEVA 프로젝트 진행 상황

## 현재 상태: Phase 1-9 완료 (관리자 + 검색 기능)

### 완료된 작업

#### Phase 1: 프로젝트 구조 및 Docker 설정 ✅
- 디렉토리 구조 생성 완료
- docker-compose.yml 작성 완료
- Dockerfile 작성 완료
- nginx.conf 작성 완료 (Rate Limiting 포함)

#### Phase 2: Supabase DB 스키마 생성 ✅
- profiles 테이블 생성 완료
- boards 테이블 생성 완료
- posts 테이블 생성 완료
- comments 테이블 생성 완료
- 초기 게시판 데이터 삽입 완료 (공지사항, 뉴스레터, 자유게시판)

#### Phase 3: FastAPI 기본 설정 ✅
- main.py - FastAPI 앱 초기화
- config.py - 환경변수 관리
- database.py - Supabase REST API 클라이언트 (httpx 기반)

#### Phase 4: 인증 API ✅
- POST /api/auth/signup (회원가입)
- POST /api/auth/login (로그인)
- POST /api/auth/logout (로그아웃)
- GET /api/auth/me (현재 사용자)

#### Phase 5: 페이지 템플릿 구현 ✅
- base.html (공통 레이아웃, Tailwind CSS shadcn 스타일)
- components/header.html
- components/footer.html
- pages/main.html (메인 페이지)
- pages/login.html
- pages/signup.html

#### Phase 6: 페이지 라우터 ✅
- GET / (메인 페이지)
- GET /login (로그인 페이지)
- GET /signup (회원가입 페이지)
- GET /health (헬스 체크)

#### Phase 7: 게시판 기능 ✅
- GET /board/{slug} (게시판 페이지)
- GET /post/{post_id} (게시글 상세)
- GET /write (글쓰기 페이지)
- GET /edit/{post_id} (글수정 페이지)
- POST /api/posts (게시글 작성)
- POST /api/posts/{post_id}/update (게시글 수정)
- POST /api/posts/{post_id}/delete (게시글 삭제)
- Quill.js 에디터 (Base64 이미지 지원)

#### Phase 8: 댓글 기능 ✅
- POST /api/comments (댓글 작성)
- POST /api/comments/{comment_id}/update (댓글 수정)
- POST /api/comments/{comment_id}/delete (댓글 삭제)
- 2단계 계층 대댓글 지원
- 댓글 UI (작성, 수정, 삭제, 답글)

#### Phase 9: 관리자 + 검색 기능 ✅
- GET /admin (관리자 대시보드)
- GET /admin/boards (게시판 관리)
- GET /admin/boards/new (게시판 생성 폼)
- GET /admin/boards/{id}/edit (게시판 수정 폼)
- POST /api/admin/boards (게시판 생성)
- POST /api/admin/boards/{id}/update (게시판 수정)
- POST /api/admin/boards/{id}/delete (게시판 비활성화)
- POST /api/admin/boards/{id}/restore (게시판 복원)
- 게시글 검색 기능 (제목/내용 ilike 검색)
- 검색 결과 표시 및 초기화

---

## 테스트 결과 (2026-02-08)

| 테스트 | 결과 |
|--------|------|
| 메인 페이지 로드 | ✅ PASS |
| 회원가입 페이지 로드 | ✅ PASS |
| 로그인 페이지 로드 | ✅ PASS |
| 회원가입 API | ✅ PASS |
| 로그인 API | ✅ PASS |
| 로그아웃 API | ✅ PASS |
| 게시판 목록 조회 | ✅ PASS |
| 게시글 작성 | ✅ PASS |
| 게시글 상세 조회 | ✅ PASS |
| 게시글 수정 | ✅ PASS |
| 게시글 삭제 | ✅ PASS |
| 댓글 작성 | ✅ PASS |
| 대댓글 작성 | ✅ PASS |
| 댓글 수정 | ✅ PASS |
| 댓글 삭제 | ✅ PASS |
| 관리자 대시보드 | ✅ PASS |
| 게시판 생성 | ✅ PASS |
| 게시판 수정 | ✅ PASS |
| 게시판 비활성화 | ✅ PASS |
| 게시판 복원 | ✅ PASS |
| 게시글 검색 | ✅ PASS |
| 검색 초기화 | ✅ PASS |

---

## 주요 파일 목록

| 파일 | 설명 |
|------|------|
| docker-compose.yml | Docker 구성 |
| app/Dockerfile | FastAPI 컨테이너 |
| nginx/nginx.conf | Nginx 설정 (Rate Limiting) |
| app/main.py | FastAPI 앱 |
| app/config.py | 환경변수 관리 |
| app/database.py | Supabase REST API 클라이언트 |
| app/routers/auth.py | 인증 API |
| app/routers/posts.py | 게시글 API |
| app/routers/comments.py | 댓글 API |
| app/routers/admin.py | 관리자 API |
| app/routers/pages.py | 페이지 라우터 |
| app/templates/base.html | 기본 레이아웃 |
| app/templates/components/*.html | 공통 컴포넌트 |
| app/templates/pages/*.html | 페이지 템플릿 |
| supabase/migrations/001_initial_schema.sql | DB 스키마 |

---

## 다음 작업 (Phase 10 이후)

### 추가 기능
- [ ] 사용자 관리 (권한 변경)
- [ ] 게시글 고정 (관리자)
- [ ] 프로필 페이지
- [ ] 이미지 업로드 (Supabase Storage)

---

## 기억해야 할 사항

1. **Supabase API 키**: 새로운 형식의 키(`sb_secret_...`)를 사용
2. **Email confirmation**: Supabase Dashboard에서 비활성화 필요
3. **database.py**: supabase-py 라이브러리 대신 httpx로 직접 REST API 호출
4. **쿠키 설정**: HttpOnly, SameSite=lax 적용

---

## 검증 방법
1. `docker-compose up --build` 실행
2. http://localhost 접속 확인
3. 회원가입 → 로그인 → 메인 페이지 확인
