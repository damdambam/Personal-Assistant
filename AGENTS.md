# AGENTS.md — Personal Assistant Agent Harness

> 이 문서는 [CLAUDE.md](./CLAUDE.md)에서 `@AGENTS.md`로 참조하는 프로젝트 규칙 및 검증 하네스입니다.

---

## 1. 핵심 아키텍처 불변 규칙 (Frontend ↔ Backend ↔ Supabase)

모든 데이터 입력과 출력은 **반드시 백엔드(`backend/`)를 단일 게이트웨이로 거쳐** 처리합니다.

### 데이터 흐름
- **입력 흐름**: `Frontend (frontend/)` → `Backend (backend/main.py, :8080)` → `Supabase`
- **출력 흐름**: `Supabase` → `Backend (backend/main.py, :8080)` → `Frontend (frontend/)`

### 절대 금지 사항 (Hard Constraints)
1. **프론트엔드 → Supabase 직접 연결 금지**
   - `frontend/` 코드에서 `*.supabase.co`, `@supabase/supabase-js`, `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY`, `VITE_SUPABASE_*` 등 Supabase URL·키·SDK를 직접 사용하거나 노출하지 않습니다.
2. **프론트엔드 통신 단일화**
   - 프론트엔드의 모든 API 호출은 `frontend/api.ts`의 `api()`(`credentials: "include"`)를 통해서만 백엔드로 전송합니다.
   - 로그인 화면(`frontend/components/login-form.tsx`)과 채팅 화면(`frontend/Chat.tsx`) 등 모든 UI는 직접 `fetch`로 외부 서비스에 접근하지 않고 백엔드 엔드포인트(`/login`, `/me`, `/logout`, `/chat` 등)만 호출합니다.
3. **백엔드 전담 검증 및 세션 경계**
   - `backend/.env`의 Supabase 설정(`SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY` 등)은 `backend/main.py`에서만 로드합니다.
   - Supabase가 승인(`200 OK`)한 경우에만 `HttpOnly` 세션 쿠키(`sb_access_token`)를 발급하고, 실패·미인증·만료 요청에는 쿠키를 발급하지 않으며 `400`/`401`로 차단합니다.
   - 프론트엔드로 반환하는 모든 출력(사용자 정보, 에러 메시지, DB/API 결과)은 백엔드에서 검증·정제한 형태로만 전달합니다.

---

## 2. 카파시 코딩 규칙 (Karpathy Coding Guidelines)

### 1) Think Before Coding — 코딩 전 생각하기
- 추측하지 말고, 모호한 요구사항이나 불확실한 점을 숨기지 않습니다.
- 구현 전 전제와 트레이드오프를 명확히 드러내고, 여러 해석이 가능할 때는 임의로 선택하지 말고 사용자에게 확인합니다.

### 2) Simplicity First — 단순성 우선
- 현재 요청을 해결하는 데 필요한 최소한의 코드만 작성합니다.
- 요청하지 않은 추상화 계층, 일회성 래퍼, 불필요한 설정 옵션, 미래 시나리오를 대비한 과잉 설계를 추가하지 않습니다.
- "시니어 엔지니어가 보기에 과하게 복잡하지 않은가?"를 기준으로 더 단순한 구조를 유지합니다.

### 3) Surgical Changes — 외과적 변경
- 요청과 직접 관련된 파일과 줄만 수정합니다.
- 기존 코드 스타일(들여쓰기, 네이밍, 한국어/영문 메시지 톤, 컴포넌트 구조)을 그대로 따릅니다.
- 작업과 무관한 인접 코드·주석·포맷팅을 임의로 리팩터링하지 않으며, 자신의 수정으로 생긴 미사용 import/변수만 정리합니다.

### 4) Goal-Driven Execution — 목표 중심 실행 및 검증
- 모든 변경은 검증 가능한 완료 기준(빌드, 타입 검사, API 인증/차단 테스트)으로 전환한 뒤, 실제로 실행해 통과를 확인할 때까지 완료로 간주하지 않습니다.

---

## 3. 작업 완료 검증 하네스 (Verification Harness)

코드 수정 후 아래 3단계 검증을 모두 통과해야 작업을 완료할 수 있습니다.

### Step 1. 경계 위반 점검 (Boundary Check)
프론트엔드에 Supabase 직접 참조가 없는지 확인합니다.
```powershell
Get-ChildItem -Path frontend -Recurse -Include *.ts,*.tsx | Where-Object { $_.FullName -notmatch '\\(node_modules|dist)\\' } | Select-String -Pattern "supabase\.co|SUPABASE_|@supabase/supabase-js"
```
- **통과 기준**: 출력 없음 (0건).

### Step 2. 프론트엔드 타입 및 빌드 검증
```powershell
Set-Location "frontend"
npm run build
```
- **통과 기준**: `tsc --noEmit && vite build`가 종료 코드 `0`으로 통과.

### Step 3. 백엔드 인증 게이트웨이 및 입출력 흐름 검증
```powershell
Set-Location "backend"
C:\Users\AMY\anaconda3\envs\venv\python.exe -c "from fastapi.testclient import TestClient; import main; c = TestClient(main.app); assert c.get('/me').status_code == 401; assert c.post('/chat', json={'question': '한국 수도는 어디야?'}).status_code == 401; assert c.post('/login', json={'email': 'bad@example.com', 'password': 'wrong'}).status_code == 401; print('BACKEND_HARNESS_OK')"
```
- **통과 기준**: 미인증 `/me`, 미인증 `/chat`, 잘못된 Supabase 로그인 시도가 모두 `401`로 차단되고 `BACKEND_HARNESS_OK`가 출력됨.
- 새로운 Supabase 입출력 엔드포인트를 추가한 경우, **1) 미인증 차단(`401`)**, **2) 잘못된 입력/거부 처리(`400`/`401`)**, **3) 정상 백엔드 경유 입출력(`200`)** 케이스를 검증 스크립트에 추가해 확인합니다.
