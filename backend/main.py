# main python file

import re

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5173", "http://localhost:5173"],
    allow_methods=["POST"],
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

class Question(BaseModel):
    question: str


@app.post("/chat")
def chat(data: Question):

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
