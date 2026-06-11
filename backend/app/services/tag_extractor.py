import json
import requests
import os
from openai import OpenAI
from .tag_schema import OFFICIAL_TAGS, SOURCE_LLM, SOURCE_SUGGESTED, is_official, get_category
from ..database import SessionLocal
from ..models import ProductionTag

# OLLAMA_URL  = "http://localhost:11434/api/generate"
# OLLAMA_MODEL = "gemma3:4b"

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
OPENAI_MODEL = "gpt-4o-mini"


def extract_tags_from_review(review_text: str) -> dict:
    """
    후기 텍스트에서 태그를 추출.
    반환:
      {
        "official": [{"category": ..., "value": ...}],   # 정식 태그 중 해당되는 것
        "suggested": [{"category": ..., "value": ...}],  # LLM이 새로 제안
      }
    """
    tag_list_str = "\n".join(
        f"{cat}: {', '.join(values)}"
        for cat, values in OFFICIAL_TAGS.items()
    )

    prompt = f"""당신은 한국 뮤지컬/연극 후기를 분석하는 전문가입니다.
아래 후기를 읽고 작품의 특성을 나타내는 태그를 추출하세요.

[정식 태그 목록 - 카테고리별로 해당되는 것만 선택]
분위기: 깔깔극, 어두움, 따뜻함, 화려함, 새드, 힐링, 판타지
서사: 반전있음, 원작충실, 각색미, 드라마, 열린결말, 서사탄탄, 서사구멍, 호불호강함, 퀴어
관람조건: 예습필요, 초심자환영, 솔플환영, 친구끼리, 연인끼리, 부모님과, 이머시브
관람강도: 몰입도높음, 가볍게볼만, 감정소모큼, 여운길음, 회전문, 자첫자막
음악: 웅장한오케스트라, 현대음악, 락, 재즈, 현악기위주, 서정적, 주크박스

[태그 선택 기준 예시]
- 후기에 "슬프다", "눈물", "비극", "안타깝다" 등 → 분위기: 새드
- 후기에 "여운", "생각하게 만든다", "오래 남는다" 등 → 관람강도: 여운길음
- 후기에 "몰입", "빠져들다", "압도" 등 → 관람강도: 몰입도높음
- 후기에 "어둡다", "무겁다", "비극적" 등 → 분위기: 어두움
- 후기에 "오케스트라", "웅장한 음악" 등 → 음악: 웅장한오케스트라
- 후기에 "다시 보고싶다", "또 보러간다" 등 → 관람강도: 회전문
- 후기에 "예습 필요", "원작 알아야" 등 → 관람조건: 예습필요
- 후기에 "초심자", "처음 봐도 괜찮다" 등 → 관람조건: 초심자환영
- 후기에 "호불호", "취향 탄다" 등 → 서사: 호불호강함

[규칙]
1. 위 카테고리와 태그 목록을 정확히 따르세요. 태그를 다른 카테고리에 넣지 마세요.
2. 후기에서 근거가 명확한 태그만 선택하세요. 억지로 채우지 마세요.
3. 정식 태그에 없지만 작품을 잘 표현하는 특성이 있으면 "suggested"에 추가하세요.
4. 반드시 아래 JSON 형식으로만 답하세요. 설명 없이 JSON만 출력하세요.

[출력 형식]
{{
  "official": [
    {{"category": "분위기", "value": "새드"}},
    {{"category": "관람강도", "value": "여운길음"}}
  ],
  "suggested": [
    {{"category": "서사", "value": "철학적"}}
  ]
}}

[후기]
{review_text}"""
    
    try:
        response = client.chat.completions.create(
            model=OPENAI_MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=0,
            response_format={"type": "json_object"},
        )
        raw = response.choices[0].message.content.strip()
        result = json.loads(raw)
        return {
            "official": result.get("official", []),
            "suggested": result.get("suggested", []),
        }
    except Exception as e:
        print(f"[태그 추출 실패] {e}")
        return {"official": [], "suggested": [], "raw": str(e)}


def save_tags(production_id: int, tags: dict) -> dict:
    """
    추출된 태그를 production_tags 테이블에 저장.
    중복은 UNIQUE 제약으로 자동 스킵.
    """
    db = SessionLocal()
    saved = {"official": [], "suggested": [], "skipped": []}

    try:
        for tag in tags.get("official", []):
            # 정식 태그인지 한번 더 검증
            source = SOURCE_LLM if is_official(tag["value"]) else SOURCE_SUGGESTED
            category = tag.get("category") or get_category(tag["value"]) or "기타"

            existing = db.query(ProductionTag).filter_by(
                production_id=production_id,
                tag_category=category,
                tag_value=tag["value"],
            ).first()

            if existing:
                saved["skipped"].append(tag["value"])
                continue

            db.add(ProductionTag(
                production_id=production_id,
                tag_category=category,
                tag_value=tag["value"],
                source=source,
            ))
            saved["official"].append(tag["value"])

        for tag in tags.get("suggested", []):
            category = tag.get("category", "기타")

            existing = db.query(ProductionTag).filter_by(
                production_id=production_id,
                tag_category=category,
                tag_value=tag["value"],
            ).first()

            if existing:
                saved["skipped"].append(tag["value"])
                continue

            db.add(ProductionTag(
                production_id=production_id,
                tag_category=category,
                tag_value=tag["value"],
                source=SOURCE_SUGGESTED,
            ))
            saved["suggested"].append(tag["value"])

        db.commit()

    finally:
        db.close()

    return saved