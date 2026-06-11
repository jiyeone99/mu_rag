import os
import json
from openai import OpenAI
from .web_search import search_musical_info
from datetime import date, time as time_type
from ..database import SessionLocal
from ..models import Production, Actor, Show, Casting

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
OPENAI_MODEL = "gpt-4o-mini"


def parse_production_from_web(query: str) -> dict:
    """
    웹 검색 결과를 구조화된 공연 정보 JSON으로 파싱.
    """
    results = search_musical_info(query, max_results=5)

    if not results:
        return {"error": "검색 결과가 없습니다."}

    combined_text = "\n\n".join(
        f"[{r['title']}]\n{r['content']}"
        for r in results
        if r["content"]
    )

    prompt = f"""아래 뮤지컬/연극 관련 웹 검색 결과를 읽고,
공연 정보를 구조화된 JSON으로 추출하세요.

[규칙]
1. 확실한 정보만 포함하세요. 불확실하면 null로 표시하세요.
2. 배우 이름과 역할이 명확할 때만 castings에 포함하세요.
3. 회차별 캐스팅 정보가 없으면 shows는 빈 배열로 두세요.
4. 날짜 형식은 YYYY-MM-DD, 시간은 HH:MM으로 통일하세요.
5. JSON만 출력하세요.

[출력 형식]
{{
  "title": "공연 제목",
  "category": "뮤지컬 또는 연극",
  "venue": "공연장명",
  "run_start": "YYYY-MM-DD 또는 null",
  "run_end": "YYYY-MM-DD 또는 null",
  "synopsis": "줄거리 요약 (2~3문장)",
  "actors": [
    {{"name": "배우 이름", "role": "역할명 또는 null"}}
  ],
  "shows": [
    {{
      "show_date": "YYYY-MM-DD",
      "show_time": "HH:MM",
      "castings": [
        {{"actor_name": "배우 이름", "role": "역할명"}}
      ]
    }}
  ],
  "sources": ["출처 URL 목록"]
}}

[검색 결과]
{combined_text}"""

    try:
        response = client.chat.completions.create(
            model=OPENAI_MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=0,
            response_format={"type": "json_object"},
        )
        parsed = json.loads(response.choices[0].message.content)
        parsed["_raw_sources"] = [r["url"] for r in results if r["url"]]
        return parsed

    except Exception as e:
        return {"error": f"파싱 실패: {e}"}
    
def save_parsed_production(data: dict) -> dict:
    """
    파싱된 공연 정보를 DB에 저장.
    신규/기존 작품 자동 구분.
    """
    db = SessionLocal()
    result = {"created": [], "updated": [], "skipped": [], "errors": []}

    try:
        # 1. Production 저장
        existing = db.query(Production).filter(
            Production.title == data["title"],
            Production.run_start == (
                date.fromisoformat(data["run_start"])
                if data.get("run_start") else None
            )
        ).first()

        if existing:
            # 기존 공연 업데이트
            if data.get("venue"):
                existing.venue = data["venue"]
            if data.get("run_end"):
                existing.run_end = date.fromisoformat(data["run_end"])
            if data.get("synopsis"):
                existing.synopsis = data["synopsis"]
            db.flush()
            production = existing
            result["updated"].append(f"공연: {data['title']}")
        else:
            # 신규 공연 생성
            production = Production(
                title=data["title"],
                category=data.get("category", "뮤지컬"),
                venue=data.get("venue"),
                run_start=date.fromisoformat(data["run_start"]) if data.get("run_start") else None,
                run_end=date.fromisoformat(data["run_end"]) if data.get("run_end") else None,
                synopsis=data.get("synopsis"),
            )
            db.add(production)
            db.flush()
            result["created"].append(f"공연: {data['title']}")

        # 2. Actor 저장 (신규만)
        actor_cache = {}
        for actor_data in data.get("actors", []):
            name = actor_data.get("name")
            if not name:
                continue
            actor = db.query(Actor).filter(Actor.name == name).first()
            if not actor:
                actor = Actor(name=name)
                db.add(actor)
                db.flush()
                result["created"].append(f"배우: {name}")
            actor_cache[name] = actor

        # 3. Shows + Castings 저장
        for show_data in data.get("shows", []):
            try:
                show_date = date.fromisoformat(show_data["show_date"])
                show_time = time_type.fromisoformat(show_data["show_time"])
            except (ValueError, KeyError):
                result["errors"].append(f"날짜 파싱 실패: {show_data}")
                continue

            existing_show = db.query(Show).filter(
                Show.production_id == production.id,
                Show.show_date == show_date,
                Show.show_time == show_time,
            ).first()

            if existing_show:
                result["skipped"].append(f"회차: {show_date} {show_time}")
                show = existing_show
            else:
                show = Show(
                    production_id=production.id,
                    show_date=show_date,
                    show_time=show_time,
                )
                db.add(show)
                db.flush()
                result["created"].append(f"회차: {show_date} {show_time}")

            # 캐스팅 저장
            for casting_data in show_data.get("castings", []):
                actor_name = casting_data.get("actor_name")
                role = casting_data.get("role", "")
                if not actor_name:
                    continue

                actor = actor_cache.get(actor_name)
                if not actor:
                    actor = db.query(Actor).filter(Actor.name == actor_name).first()
                if not actor:
                    result["skipped"].append(f"미등록 배우: {actor_name}")
                    continue

                existing_casting = db.query(Casting).filter(
                    Casting.show_id == show.id,
                    Casting.actor_id == actor.id,
                ).first()

                if not existing_casting:
                    db.add(Casting(
                        show_id=show.id,
                        actor_id=actor.id,
                        role=role,
                    ))

        db.commit()

    except Exception as e:
        db.rollback()
        result["errors"].append(str(e))
    finally:
        db.close()

    return result