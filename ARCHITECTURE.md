# AIZEVA 아키텍처 문서

## 시스템 구조
```
브라우저 → Nginx (80) → FastAPI (8000) → Supabase REST API
                ↓
           정적 파일 (/static)
```

## 파일 구조
```
08_CC_BASE_FULLSTACK/
├── docker-compose.yml       # Docker 구성
├── .env                     # 환경변수 (Supabase 키)
├── app/
│   ├── Dockerfile          # FastAPI 컨테이너
│   ├── requirements.txt    # Python 의존성
│   ├── main.py             # FastAPI 앱 엔트리포인트
│   ├── config.py           # 환경변수 관리
│   ├── database.py         # Supabase REST API 클라이언트
│   ├── routers/
│   │   ├── __init__.py
│   │   ├── auth.py         # 인증 API
│   │   ├── posts.py        # 게시글 API
│   │   ├── comments.py     # 댓글 API
│   │   ├── admin.py        # 관리자 API
│   │   └── pages.py        # 페이지 라우터
│   ├── templates/
│   │   ├── base.html       # 기본 레이아웃
│   │   ├── components/
│   │   │   ├── header.html
│   │   │   └── footer.html
│   │   └── pages/
│   │       ├── main.html
│   │       ├── login.html
│   │       ├── signup.html
│   │       ├── board.html
│   │       ├── post_detail.html
│   │       ├── write.html
│   │       ├── admin.html
│   │       ├── admin_boards.html
│   │       └── admin_board_form.html
│   ├── static/
│   │   ├── css/
│   │   └── js/
│   └── tests/
│       ├── __init__.py
│       ├── conftest.py
│       └── test_auth.py
├── nginx/
│   └── nginx.conf          # Nginx 설정 (Rate Limiting)
├── supabase/
│   └── migrations/
│       └── 001_initial_schema.sql
└── wireframes/             # UI 와이어프레임
    ├── header.xml
    ├── footer.xml
    ├── main.xml
    ├── login.xml
    └── signup.xml
```

## DB 스키마

### profiles (사용자 프로필)
| 컬럼 | 타입 | 설명 |
|------|------|------|
| id | UUID | PK, auth.users.id 참조 |
| email | TEXT | 이메일 (UNIQUE) |
| username | TEXT | 사용자명 |
| is_admin | BOOLEAN | 관리자 여부 |
| created_at | TIMESTAMPTZ | 생성일 |
| updated_at | TIMESTAMPTZ | 수정일 |

### boards (게시판)
| 컬럼 | 타입 | 설명 |
|------|------|------|
| id | UUID | PK |
| name | TEXT | 게시판 이름 |
| slug | TEXT | URL 슬러그 (UNIQUE) |
| description | TEXT | 설명 |
| write_permission | TEXT | 글쓰기 권한 (all/member/admin) |
| display_order | INTEGER | 표시 순서 |
| is_active | BOOLEAN | 활성화 여부 |
| created_at | TIMESTAMPTZ | 생성일 |
| updated_at | TIMESTAMPTZ | 수정일 |

### posts (게시글)
| 컬럼 | 타입 | 설명 |
|------|------|------|
| id | UUID | PK |
| board_id | UUID | 게시판 ID (FK) |
| author_id | UUID | 작성자 ID (FK) |
| title | TEXT | 제목 |
| content | TEXT | 내용 |
| view_count | INTEGER | 조회수 |
| is_pinned | BOOLEAN | 고정 여부 |
| is_active | BOOLEAN | 활성화 여부 |
| created_at | TIMESTAMPTZ | 생성일 |
| updated_at | TIMESTAMPTZ | 수정일 |

### comments (댓글)
| 컬럼 | 타입 | 설명 |
|------|------|------|
| id | UUID | PK |
| post_id | UUID | 게시글 ID (FK) |
| author_id | UUID | 작성자 ID (FK) |
| parent_id | UUID | 부모 댓글 ID (FK, 대댓글용) |
| content | TEXT | 내용 |
| is_active | BOOLEAN | 활성화 여부 |
| created_at | TIMESTAMPTZ | 생성일 |
| updated_at | TIMESTAMPTZ | 수정일 |

## 주요 API

### 인증 API (/api/auth)
| 메서드 | 경로 | 설명 |
|--------|------|------|
| POST | /signup | 회원가입 |
| POST | /login | 로그인 |
| POST | /logout | 로그아웃 |
| GET | /me | 현재 사용자 정보 |

### 게시글 API (/api/posts)
| 메서드 | 경로 | 설명 |
|--------|------|------|
| GET | / | 게시글 목록 조회 |
| GET | /{post_id} | 게시글 상세 조회 |
| POST | / | 게시글 작성 |
| POST | /{post_id}/update | 게시글 수정 |
| POST | /{post_id}/delete | 게시글 삭제 |

### 댓글 API (/api/comments)
| 메서드 | 경로 | 설명 |
|--------|------|------|
| GET | / | 댓글 목록 조회 (post_id 필수) |
| POST | / | 댓글 작성 |
| POST | /{comment_id}/update | 댓글 수정 |
| POST | /{comment_id}/delete | 댓글 삭제 |

### 관리자 API (/api/admin)
| 메서드 | 경로 | 설명 |
|--------|------|------|
| GET | /stats | 통계 조회 (사용자, 게시판, 게시글, 댓글 수) |
| GET | /boards | 게시판 목록 조회 (관리자용) |
| POST | /boards | 게시판 생성 |
| POST | /boards/{id}/update | 게시판 수정 |
| POST | /boards/{id}/delete | 게시판 비활성화 |
| POST | /boards/{id}/restore | 게시판 복원 |

### 페이지 라우터
| 메서드 | 경로 | 설명 |
|--------|------|------|
| GET | / | 메인 페이지 |
| GET | /login | 로그인 페이지 |
| GET | /signup | 회원가입 페이지 |
| GET | /board/{slug} | 게시판 페이지 |
| GET | /post/{post_id} | 게시글 상세 페이지 |
| GET | /write | 글쓰기 페이지 |
| GET | /edit/{post_id} | 글수정 페이지 |
| GET | /admin | 관리자 대시보드 |
| GET | /admin/boards | 게시판 관리 |
| GET | /admin/boards/new | 게시판 생성 폼 |
| GET | /admin/boards/{id}/edit | 게시판 수정 폼 |
| GET | /health | 헬스 체크 |

## UI 디자인 (wireframes/)
- **공통**: header.xml, footer.xml
- **인증**: login.xml, signup.xml
- **메인**: main.xml

## 보안 구현
- XSS 방어: bleach 라이브러리로 입력값 정화
- CSRF 보호: Double Submit Cookie 패턴
- Rate Limiting: Nginx에서 처리
- HttpOnly 쿠키: access_token, refresh_token
- SameSite=lax: CSRF 추가 보호
