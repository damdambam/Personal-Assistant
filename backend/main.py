# main python file

from datetime import datetime
import os
from pathlib import Path
import re

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
import httpx
from pydantic import BaseModel

load_dotenv(Path(__file__).resolve().parent / ".env")

SUPABASE_URL = os.getenv("SUPABASE_URL", "").strip().rstrip("/")
SUPABASE_PUBLISHABLE_KEY = os.getenv("SUPABASE_PUBLISHABLE_KEY", "").strip()
COOKIE_NAME = "sb_access_token"

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5173", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)

CAPITALS = {
    "한국": "서울",
    "대한민국": "서울",
    "미국": "워싱턴 D.C.",
    "일본": "도쿄",
    "중국": "베이징",
    "탄자니아": "도도마",
    "프랑스": "파리",
    "영국": "런던",
    "독일": "베를린",
    "이탈리아": "로마",
    "스페인": "마드리드",
    "캐나다": "오타와",
    "호주": "캔버라",
    "브라질": "브라질리아",
    "이집트": "카이로",
}

PLANETS = {
    "수성": "첫 번째",
    "금성": "두 번째",
    "지구": "세 번째",
    "화성": "네 번째",
    "목성": "다섯 번째",
    "토성": "여섯 번째",
    "천왕성": "일곱 번째",
    "해왕성": "여덟 번째",
}

CURRENCIES = {
    "한국": "원",
    "미국": "달러",
    "일본": "엔",
    "중국": "위안",
    "영국": "파운드",
}


# '한국 수도는 어디야?'와 같은 짧은 질문 형식만 받습니다.
CAPITAL_QUESTION = re.compile(
    r"(대한민국|한국|미국|일본|중국|탄자니아|프랑스|영국|독일|이탈리아|스페인|캐나다|호주|브라질|이집트)(?:\s*의)?\s*수도"
    r"(?:\s*[는가])?\s*(?:어디(?:야|예요|인가요|입니까|인지\s*알려\s*줘)?|"
    r"뭐(?:야|예요|죠)?|알려\s*줘)?\s*[?!.]*"
)

# '지구는 몇번째 행성이야'
PLANET_QUESTION = re.compile(
    r"(수성|금성|지구|화성|목성|토성|천왕성|해왕성)\s*(?:는|은\s*)?몇\s*번째\s*행성"
    r"(?:이야|이에요|인가요)?\s*[?!.]*"
)

# '한국의 통화는 뭐야'
CURRENCY_QUESTION = re.compile(
    r"(한국|미국|중국|일본|영국)(?:\s*의)?\s*통화"
    r"(?:\s*[는가])?\s*(?:어디(?:야|예요|인가요|입니까|인지\s*알려\s*줘)?|"
    r"뭐(?:야|예요|죠)?|알려\s*줘)?\s*[?!.]*"
)

AUTH_ERROR_MESSAGES = {
    "invalid_credentials": "이메일 또는 비밀번호가 올바르지 않습니다.",
    "email_not_confirmed": "이메일 인증이 완료되지 않았습니다.",
    "user_banned": "접근이 제한된 계정입니다.",
    "over_request_rate_limit": "로그인 시도가 너무 많습니다. 잠시 후 다시 시도해 주세요.",
}


class LoginRequest(BaseModel):
    email: str
    password: str


class Question(BaseModel):
    question: str


def _require_supabase_config() -> None:
    if not SUPABASE_URL or not SUPABASE_PUBLISHABLE_KEY:
        raise HTTPException(status_code=500, detail="Supabase 설정이 누락되었습니다.")


def _supabase_headers(access_token: str | None = None) -> dict[str, str]:
    headers = {"apikey": SUPABASE_PUBLISHABLE_KEY}
    if access_token:
        headers["Authorization"] = f"Bearer {access_token}"
    return headers


def _verify_supabase_user(request: Request) -> dict:
    _require_supabase_config()
    access_token = request.cookies.get(COOKIE_NAME)
    if not access_token:
        raise HTTPException(status_code=401, detail="로그인이 필요합니다.")

    try:
        res = httpx.get(
            f"{SUPABASE_URL}/auth/v1/user",
            headers=_supabase_headers(access_token),
            timeout=10.0,
        )
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail="Supabase 인증 서버에 연결할 수 없습니다.") from exc

    if res.status_code != 200:
        raise HTTPException(status_code=401, detail="로그인 세션이 유효하지 않습니다.")

    user = res.json()
    if not isinstance(user, dict) or not user.get("id"):
        raise HTTPException(status_code=401, detail="로그인 세션이 유효하지 않습니다.")
    return user


@app.post("/login")
def login(data: LoginRequest, response: Response):
    _require_supabase_config()
    email = data.email.strip()
    if not email or not data.password:
        raise HTTPException(status_code=400, detail="이메일과 비밀번호를 입력해 주세요.")

    # 프론트에서 넘어온 이메일과 진입시간을 작성하는 로그
    print(f"[LOGIN] email={email}, time={datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", flush=True)

    try:
        res = httpx.post(
            f"{SUPABASE_URL}/auth/v1/token?grant_type=password",
            headers=_supabase_headers(),
            json={"email": email, "password": data.password},
            timeout=10.0,
        )
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail="Supabase 인증 서버에 연결할 수 없습니다.") from exc

    if res.status_code != 200:
        err = res.json() if res.headers.get("content-type", "").startswith("application/json") else {}
        error_code = err.get("error_code", "")
        detail = AUTH_ERROR_MESSAGES.get(
            error_code,
            err.get("msg") or err.get("error_description") or "Supabase 인증 승인을 받지 못했습니다.",
        )
        raise HTTPException(status_code=401, detail=detail)

    payload = res.json()
    access_token = payload.get("access_token")
    user = payload.get("user")
    if not access_token or not isinstance(user, dict):
        raise HTTPException(status_code=401, detail="Supabase 인증 승인을 받지 못했습니다.")

    response.set_cookie(
        key=COOKIE_NAME,
        value=access_token,
        httponly=True,
        samesite="lax",
        path="/",
        max_age=int(payload.get("expires_in", 3600)),
    )
    return {"email": user.get("email") or email}


@app.get("/me")
def me(user: dict = Depends(_verify_supabase_user)):
    return {"email": user.get("email", "")}


@app.post("/logout")
def logout(request: Request, response: Response):
    access_token = request.cookies.get(COOKIE_NAME)
    if access_token and SUPABASE_URL and SUPABASE_PUBLISHABLE_KEY:
        try:
            httpx.post(
                f"{SUPABASE_URL}/auth/v1/logout",
                headers=_supabase_headers(access_token),
                timeout=5.0,
            )
        except httpx.HTTPError:
            pass
    response.delete_cookie(key=COOKIE_NAME, path="/")
    return {"ok": True}


@app.post("/chat")
def chat(data: Question, user: dict = Depends(_verify_supabase_user)):

    match = CAPITAL_QUESTION.fullmatch(data.question.strip())
    if match:
        country = match.group(1)
        return {"answer": f"{CAPITALS[country]}입니다."}

    match = PLANET_QUESTION.fullmatch(data.question.strip())
    if match:
        planet = match.group(1)
        return {"answer": f" 태양계에서 {PLANETS[planet]} 행성이에요."}

    match = CURRENCY_QUESTION.fullmatch(data.question.strip())
    if match:
        currency = match.group(1)
        return {"answer": f"{CURRENCIES[currency]}입니다."}

    return {"answer": "해당 정보가 없습니다."}
