"""게임 리뷰 분석기 — Streamlit 웹 UI.

한글 게임명을 입력하면 Steam 리뷰를 가져와 LLM이 구조화 분석한 결과를 보여준다.
실행(로컬): streamlit run app.py
"""

import os

import pandas as pd
import streamlit as st

from steam_analyzer import (
    korean_to_english_game,
    search_steam_app,
    fetch_reviews,
    analyze_review,
)

# ---- API 키 로드: 클라우드(Secrets) → 로컬(a.env) 순 ----
def _load_api_key():
    try:
        if "OPENAI_API_KEY" in st.secrets:          # Streamlit Cloud
            os.environ["OPENAI_API_KEY"] = st.secrets["OPENAI_API_KEY"]
            return
    except Exception:                                # 로컬: secrets 파일 없음
        pass
    from dotenv import load_dotenv                    # 로컬: a.env 사용
    load_dotenv("a.env")

_load_api_key()

# ---- 페이지 ----
st.set_page_config(page_title="게임 리뷰 분석기", page_icon="🎮")
st.title("게임 리뷰 분석기")
st.caption("한글 게임명을 입력하면 Steam 리뷰를 모아 AI가 구조화 분석합니다.")

game_name = st.text_input("게임 이름 (한글)", value="배틀그라운드")
count = st.slider("분석할 리뷰 수", min_value=5, max_value=20, value=10)

if st.button("분석하기", type="primary"):
    # 1) 한글 → 영문 → appid
    with st.spinner("게임 검색 중..."):
        q = korean_to_english_game(game_name)
        app = search_steam_app(q.english_query)

    if app is None:
        st.error(f"'{game_name}'(검색어: {q.english_query})에 해당하는 게임을 찾지 못했어요.")
        st.stop()

    st.success(f"매칭: **{app['name']}** (appid {app['appid']}) · 검색어 `{q.english_query}`")

    # 2) 리뷰 수집
    with st.spinner("Steam 리뷰 수집 중..."):
        reviews = fetch_reviews(app["appid"], "all", n=count)

    if not reviews:
        st.warning("수집된 리뷰가 없어요. 다른 게임으로 시도해보세요.")
        st.stop()

    # 3) 리뷰별 구조화 분석 (진행률 표시)
    rows = []
    progress = st.progress(0, text="리뷰 분석 중...")
    for i, text in enumerate(reviews):
        try:
            a = analyze_review(text)
            rows.append({
                "감정": a.sentiment,
                "별점": a.rating_estimate,
                "카테고리": a.category,
                "요약": a.summary,
                "원문": text[:60],
            })
        except Exception as e:  # noqa: BLE001
            rows.append({"감정": "분석실패", "별점": None, "카테고리": "-",
                         "요약": str(e)[:60], "원문": text[:60]})
        progress.progress((i + 1) / len(reviews), text=f"리뷰 분석 중... ({i+1}/{len(reviews)})")
    progress.empty()

    df = pd.DataFrame(rows)

    # 4) 결과 표 + 요약 차트
    st.subheader(f"분석 결과 ({len(df)}건)")
    st.dataframe(df, use_container_width=True)

    st.caption("감정 분포")
    st.bar_chart(df["감정"].value_counts(), horizontal=True)
