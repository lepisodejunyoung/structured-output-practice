# 고객 리뷰 분석 — Structured Output 실습

자연어 고객 리뷰에서 **구조화된 분석 결과**(감정·추정 별점·요약·장단점·카테고리·키워드)를
LLM으로 추출하는 실습 프로젝트. 동일한 출력 스키마를 **OpenAI 직접 호출**과 **LangChain** 두 가지
방식으로 구현하여 Structured Output 사용법과 두 접근의 차이를 비교한다.

## 핵심 개념: Structured Output

LLM은 기본적으로 자유 텍스트를 출력하지만, **Pydantic 모델로 정의한 스키마**를 전달하면
모델이 그 구조(JSON Schema)에 맞춰 답하도록 강제할 수 있다. 결과를 문자열 파싱 없이 바로
검증된 객체로 받을 수 있어, 후속 처리가 안정적이다.

### 출력 스키마 (`ReviewAnalysis`)

| 필드 | 타입 | 설명 |
|---|---|---|
| `sentiment` | `Literal["positive","neutral","negative"]` | 리뷰 전체 감정 |
| `rating_estimate` | `int` (1~5) | 추정 별점 |
| `summary` | `str` | 한 문장 요약 |
| `pros` | `list[str]` | 장점 키워드 |
| `cons` | `list[str]` | 단점 키워드 |
| `category` | `Literal["배송","품질","가격","서비스","기타"]` | 주제 분류 |
| `keywords` | `list[str]` | 핵심 키워드 |

## 두 가지 구현 방식 비교

| | OpenAI 직접 | LangChain |
|---|---|---|
| 모델 생성 | `OpenAI(...)` | `ChatOpenAI(...)` |
| 스키마 연결 | 호출 시 `response_format=ReviewAnalysis` | `with_structured_output(ReviewAnalysis)`로 사전 결합 |
| 호출 | `chat.completions.parse(...)` | `.invoke([...])` |
| 반환 | `completion.choices[0].message.parsed` | `invoke` 결과가 곧 객체 |
| 메타데이터(토큰 등) | 응답 봉투에서 바로 접근 | 기본 숨김(`include_raw=True`로 노출) |

- **OpenAI 직접**: 저수준 — 제어·정보(토큰 사용량, 완료 사유 등)가 많은 대신 봉투 네비게이션과 파싱을 직접 다룸.
- **LangChain**: 고수준 — 봉투 네비게이션과 파싱을 내부 처리해 간편하나, 추상화에 가려짐.

## 프로젝트 구조

```
structured-output-practice/
├── review_analysis.ipynb   # 메인 결과물 (OpenAI·LangChain 버전 + 비교)
├── plan.md                 # 개발 계획·진행 로그·학습 내용
├── pyproject.toml          # 의존성 선언
├── uv.lock                 # 의존성 버전 고정
├── a.env                   # API 키 (git 미추적)
└── README.md
```

## 실행 방법

> 패키지 관리는 [uv](https://docs.astral.sh/uv/) 사용. Python 3.14 기준.

```bash
# 1) 의존성 설치 (uv.lock 기반으로 .venv 재현)
uv sync

# 2) API 키 설정: a.env 파일에 키 입력
#    OPENAI_API_KEY=sk-...
#    (Gemini 사용 시 GEMINI_API_KEY=... 추가)

# 3) 노트북 실행 — .venv 커널 선택 후 Cell 1~6 순서대로 실행
```

### Provider 전환 (OpenAI ↔ Gemini)

노트북 **Cell 1**의 `PROVIDER` 변수만 바꾸면 된다. Gemini는 OpenAI 호환 엔드포인트를 제공하므로
`base_url`과 모델명만 교체되고 나머지 코드는 동일하게 동작한다.

```python
PROVIDER = "openai"   # 또는 "gemini"
```

## 사용 기술

- **Python 3.14**, **uv** (패키지/가상환경)
- **OpenAI SDK** — `chat.completions.parse`
- **LangChain** (`langchain`, `langchain-openai`) — `with_structured_output`
- **Pydantic** — 출력 스키마 정의
- **Jupyter Notebook**, **rich** (결과 출력)
