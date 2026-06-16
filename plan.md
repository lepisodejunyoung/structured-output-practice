# 2026-06-15 — Structured Output 실습 (plan.md)

## 오늘 하는 일

고객 리뷰 분석을 주제로, 자연어 리뷰에서 구조화된 분석 결과(감정·추정 별점·요약·장단점·카테고리·키워드)를
Pydantic 스키마로 추출한다. 동일 스키마로 **OpenAI 직접 호출 버전**과 **LangChain 버전**을 각각 만들어
같은 리뷰에 대한 Structured Output 결과를 비교한다. 결과물은 `.ipynb` 노트북, 패키지 관리는 uv(venv) 사용.

## 진행 로그

> 진행한 작업을 시각별로 간단히 기록한다.

- **[17:58]** 환경 점검(Python 3.14·.venv 확인), `.gitignore`에 env 파일 추가, 주제를
  "고객 리뷰 분석"으로 확정, `plan.md` 작성, uv를 사용자 PATH에 등록(IDE 재시작으로 적용 확인).
  다음: `uv add langchain langchain-openai ipykernel`로 의존성 추가 예정.
- **[18:08]** `uv add langchain langchain-openai ipykernel` 실행 → `pyproject.toml`·`uv.lock` 갱신,
  `.venv`에 설치 완료(Python 3.14 호환 OK). 다음: `review_analysis.ipynb` 노트북 작성.
- **[18:20]** `review_analysis.ipynb` 생성, 커널을 `.venv`로 연결.
- **[18:23]** Cell 1 — 환경 설정 & Provider 구성: `a.env`에서 키 로드, `PROVIDER`/`API_KEY`/`BASE_URL`/`MODEL`을
  한 곳에 모아 내일 Gemini 교체가 한 셀 수정으로 끝나게 설계.
- **[18:28]** Cell 2 — 출력 스키마 정의: `ReviewAnalysis`(Pydantic) 작성, `model_json_schema()`로 구조 확인.
- **[18:33]** Cell 3 — 샘플 리뷰 데이터: 감정·카테고리가 다양한 테스트 리뷰 4건 준비.
- **[18:38]** Cell 4 — OpenAI 버전: `chat.completions.parse(response_format=ReviewAnalysis)`로 구조화 출력 호출.
- **[18:43]** Cell 4 실행 시 OpenAI 계정 잔액 부족(`429 insufficient_quota`)으로 실제 실행 보류.
  코드는 인증·요청까지 도달 확인되어 정상. → 코드는 오늘 모두 완성하고, 실제 실행은 내일
  Gemini 키(무료 티어)로 수행하기로 결정.

## 학습 내용

> 진행하며 이해한 개념을 간단히 정리한다.

### uv 명령어 동작 방식

- `uv init`: 프로젝트 생성 → `pyproject.toml`, `README.md`, `main.py`, `.python-version`, `.gitignore`.
- `uv add <패키지>`: ① `pyproject.toml`의 `dependencies`에 선언 추가 ② `uv.lock` 갱신 ③ `.venv`에 실제 설치.
- `uv sync`: `uv.lock`을 읽어 `.venv`를 동일하게 재현(다른 PC 클론 시).
- `uv run <명령>`: `.venv` 환경에서 명령 실행.

### pyproject.toml vs uv.lock

- `pyproject.toml`: "이 패키지가 필요하다"는 **직접 의존성 선언**(사람이 읽고 적는 용, 대략적).
- `uv.lock`: 하위 의존성까지 포함한 **전체 트리를 정확한 버전·해시로 고정**(자동 생성, 정밀).
- 둘 다 깃에 올린다 → 어디서든 동일한 환경 재현 가능. `.venv`는 깃에 올리지 않음(.gitignore).

### Pydantic 스키마 & Structured Output

- 출력 구조를 Pydantic 모델(`ReviewAnalysis`)로 정의 → `.model_json_schema()`로 **JSON Schema**(dict)로 변환.
- JSON Schema의 핵심 두 축:
  - `properties`: 각 필드가 무엇인지(타입·설명·제약) 정의. 모든 필드가 여기 들어감.
  - `required`: 그 중 반드시 있어야 하는 필드 **이름만** 나열한 배열. (Pydantic은 기본값 없는 필드를 모두 required 처리)
  - 그 외 `type`, `title` 등 메타데이터. 필드에 다른 모델을 중첩하면 `$defs`가 추가됨.
- 이 JSON Schema가 OpenAI/LangChain에 그대로 전달되어 "이 틀에 맞춰 답하라"고 출력을 강제 → 이것이 Structured Output.
- 필드 옵션: `Literal[...]`(정해진 값만 선택), `Field(ge=, le=)`(범위 제약), `description`(모델에 주는 힌트, 정확도↑).

## 제약사항 & 조치 로그

> 진행 중 마주친 제약/이슈와 해결책을 시간순으로 기록한다.

### [17:58] API 키 평문 노출 & .gitignore 미커버

- **제약**: `a.env`에 실제 OpenAI API 키가 평문으로 있었고, `.gitignore`는 `.venv`만 무시해
  GitHub 푸시 시 키가 노출될 위험이 있었음.
- **조치**: `.gitignore`에 `.env`, `*.env`, `a.env` 추가 → `git check-ignore a.env`로 확인.
  기존 키는 OpenAI 대시보드에서 폐기 후 재발급 필요(사용자 직접 처리).

### [17:58] uv가 터미널 PATH에서 미인식

- **제약**: `uv` 단독 명령이 PATH에 없어 인식되지 않음. uv는 전역 파이썬
  (`...\pythoncore-3.14-64`)에 설치돼 있으나(0.11.21) 해당 `Scripts` 폴더가 PATH에 미등록.
  작업 셸에선 `.venv` 활성화로 `py`가 venv 파이썬(uv 미설치)을 가리키는 문제도 있었음.
- **조치**: 전역 파이썬 `Scripts` 폴더를 사용자 PATH에 등록하여 `uv`를 직접 사용 가능하게 함.

---

# 2026-06-16 — Structured Output 실습 (2일차)

## 진행 로그

- **[10:18]** Gemini 대신 OpenAI 키를 계속 사용하기로 결정(결제/크레딧 충전됨). 오늘은 노트북을
  실제 실행해 OpenAI·LangChain 두 버전 결과를 확인할 예정.
- **[10:58]** Cell 4(OpenAI 버전) 실제 실행 성공 — 샘플 리뷰 4건이 모두 `ReviewAnalysis` 객체로
  정상 반환됨(`429` 해소). 다음: Cell 5(LangChain) 실행 확인 → Cell 6(비교) 작성.
- **[11:00]** Cell 5(LangChain 버전)·Cell 6(두 버전 비교)까지 실행 완료 → 노트북 6셀 골격 완성.
  `README.md` 작성(개요·스키마·두 버전 비교·실행법·Provider 전환). 다음: Git 커밋 + 개인 레포 푸시.
- **[11:30]** 기본 과제 완료 후 고도화 착수 — **Steam 리뷰 API 연동**으로 실데이터 분석.
  파이프라인: 한글 게임명 입력 → [SO] LLM 번역(영문 검색어) → SearchApps로 appid → appreviews
  API로 긍정 10·부정 10 수집 → [SO] 각 리뷰 분석 → pandas 집계(감정·카테고리 분포, Steam
  `voted_up` vs LLM 판정 일치율). 스키마 `category`를 게임용으로 교체하기로 결정.
- **[11:45]** 스키마 `category`를 게임용으로 교체(게임성/그래픽/최적화·성능/사운드/스토리/가격/운영(서버·핵)/기타).
  노트북 Cell 7(한글→영문 번역, LangChain SO)·Cell 8(SearchApps appid 조회) 작성·실행.
- **[12:10]** Cell 9(리뷰 수집)·Cell 10(일괄 분석) 작성. 분석 대상 게임을 PUBG로 결정.
- **[12:40]** 출력 방식 단순화: 긍정/부정 분리·`steam_label`·일치율 비교를 걷어내고 **리뷰 10건 단일 표**로 변경
  (Cell 8~10 + pandas 표). `pandas` 의존성 추가(`uv add pandas`).
- **[13:10]** 서비스화 착수 — **Streamlit + Streamlit Community Cloud** 방향 결정(무료 공개 URL, 도메인 불필요).
  핵심 로직을 `steam_analyzer.py` 모듈로 추출, `app.py`(웹 UI) 작성. `uv add streamlit`, `uv run streamlit run app.py`로 로컬 구동 확인.
- **[13:30]** `fetch_reviews`를 cursor 페이지네이션으로 개선(짧은 리뷰 필터로 8건만 잡히던 문제 → 10건 보장).
  UI: 카테고리 차트 제거, 감정 분포를 가로 막대(`horizontal=True`)로 변경.
- **[13:41]** plan.md 진행 로그를 현재까지 일괄 정리(이후로는 단계별 즉시 기록).

## 학습 내용

### OpenAI 직접 호출은 왜 파싱이 필요한가

- OpenAI 응답은 출력값만이 아니라 **메타데이터 봉투**(토큰 사용량 `usage`, 완료사유 `finish_reason`,
  `choices` 리스트 등)로 옴 → `choices[0].message`는 그 안에서 답을 찾아가는 **네비게이션**.
- LLM 출력은 본질적으로 **JSON 문자열** → 이를 `ReviewAnalysis` 객체로 바꾸는 게 **파싱**.
  `.parse()`가 자동으로 처리해 `.parsed`에 넣어줌(일반 `.create()`면 `model_validate_json()`로 직접 파싱해야 함).
- LangChain `with_structured_output`은 네비게이션+파싱을 모두 내부 처리하고 객체만 반환 → 간편하지만
  메타데이터는 기본 숨김(`include_raw=True`로 노출 가능).
- 요약: OpenAI 직접=저수준(제어·정보 많고 손이 감), LangChain=고수준(간편하나 추상화에 가려짐).

### Steam 리뷰 API는 키 불필요

- `store.steampowered.com/appreviews/<appid>`·`steamcommunity.com/actions/SearchApps/<q>`는 **인증 없는 공개 API**.
  상점·커뮤니티가 내부적으로 쓰는 공개 데이터라 키가 없음.
- 반면 계정 데이터를 다루는 공식 Web API(`api.steampowered.com`)는 발급 키(`?key=`)가 필요.
- 우리 프로젝트에 필요한 키는 OpenAI 하나뿐. 단, 공개라도 과도한 호출은 일시 차단될 수 있음.

### Streamlit은 import한 모듈을 핫리로드 안 함

- "Rerun"/자동 리로드는 `app.py`만 다시 실행. `import`한 모듈(`steam_analyzer.py`)은 캐시돼서 변경이 안 먹음.
- 모듈을 고치면 **서버 완전 재시작**(Ctrl+C → 재실행) 필요. (Jupyter 커널 재시작과 같은 개념)
- 호스팅과 도메인은 별개: Streamlit Cloud는 무료 호스팅+`*.streamlit.app` 무료 주소 제공 → 도메인 구매 불필요(브랜딩 시에만 선택).
