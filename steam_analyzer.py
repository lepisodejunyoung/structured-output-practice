"""Steam 게임 리뷰 분석 핵심 로직 (노트북·Streamlit 앱 공용 모듈).

파이프라인: 한글 게임명 → 영문 검색어(LLM) → appid(Steam) → 리뷰 수집 → 구조화 분석(LLM).
모든 LLM 호출은 LangChain의 with_structured_output(Structured Output)을 사용한다.
OPENAI_API_KEY는 환경변수에서 읽는다(호출 측에서 설정).
"""

from typing import Literal

import httpx
from pydantic import BaseModel, Field
from langchain_openai import ChatOpenAI

MODEL = "gpt-4o-mini"


# ---- 출력 스키마 ----
class ReviewAnalysis(BaseModel):
    """게임 리뷰 한 건을 분석한 구조화 결과."""
    sentiment: Literal["positive", "neutral", "negative"] = Field(description="리뷰 전체 감정")
    rating_estimate: int = Field(ge=1, le=5, description="리뷰로 추정한 1~5 별점")
    summary: str = Field(description="리뷰를 한 문장으로 요약")
    pros: list[str] = Field(description="장점 키워드")
    cons: list[str] = Field(description="단점 키워드")
    category: Literal[
        "게임성", "그래픽", "최적화/성능", "사운드",
        "스토리", "가격", "운영(서버·핵)", "기타",
    ] = Field(description="리뷰가 주로 다루는 주제 (게임 관점)")
    keywords: list[str] = Field(description="핵심 키워드 3~5개")


class GameNameQuery(BaseModel):
    """한글 게임명을 Steam 검색용 영문명으로 변환한 결과."""
    english_query: str = Field(description="Steam 검색에 쓸 영문 게임명 (정식 표기)")
    confidence: Literal["high", "medium", "low"] = Field(description="게임 식별 확신도")


def _llm():
    """temperature=0인 ChatOpenAI 인스턴스. OPENAI_API_KEY는 환경변수에서 자동 로드."""
    return ChatOpenAI(model=MODEL, temperature=0)


# ---- 파이프라인 단계 ----
def korean_to_english_game(korean_name: str) -> GameNameQuery:
    """한글 게임명 → Steam 검색용 영문명 (Structured Output)."""
    llm = _llm().with_structured_output(GameNameQuery)
    return llm.invoke([
        ("system",
         "너는 게임 이름 전문가야. 한국어로 입력된 게임 이름을 Steam에서 검색할 수 있는 "
         "영문 정식 명칭으로 변환해. 예: '배틀그라운드' -> 'PUBG', '엘든링' -> 'Elden Ring'."),
        ("human", korean_name),
    ])


def search_steam_app(query: str) -> dict | None:
    """Steam에서 게임명을 검색해 첫 결과의 appid·정식명 반환 (없으면 None)."""
    url = f"https://steamcommunity.com/actions/SearchApps/{query}"
    hits = httpx.get(url, timeout=30).json()
    if not hits:
        return None
    top = hits[0]
    return {"appid": int(top["appid"]), "name": top["name"]}


def fetch_reviews(appid: int, review_type: str = "all", n: int = 10,
                  min_len: int = 40, max_pages: int = 5) -> list[str]:
    """Steam에서 리뷰를 수집 (키 불필요한 공개 API). 짧은 리뷰는 제외.

    cursor로 페이지를 넘기며 길이 필터 통과분이 n개 모일 때까지 수집(최대 max_pages).
    """
    url = f"https://store.steampowered.com/appreviews/{appid}"
    collected: list[str] = []
    cursor = "*"
    for _ in range(max_pages):
        params = {
            "json": 1, "language": "koreana", "num_per_page": 100,
            "review_type": review_type, "purchase_type": "all",
            "filter": "recent", "cursor": cursor,
        }
        data = httpx.get(url, params=params, timeout=30).json()
        batch = data.get("reviews", [])
        if not batch:
            break
        for rv in batch:
            text = rv["review"].strip()
            if len(text) >= min_len:
                collected.append(text)
                if len(collected) >= n:
                    return collected[:n]
        cursor = data.get("cursor", "")
        if not cursor:
            break
    return collected[:n]


def analyze_review(text: str) -> ReviewAnalysis:
    """리뷰 한 건을 구조화 분석 (Structured Output)."""
    llm = _llm().with_structured_output(ReviewAnalysis)
    return llm.invoke([
        ("system", "너는 고객 리뷰를 분석하는 전문가야. 주어진 게임 리뷰를 구조에 맞게 분석해."),
        ("human", text),
    ])
