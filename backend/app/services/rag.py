import json
import os
import re
import requests
from ..embedder import embed_texts
from ..vector_store import get_collection
from ..database import SessionLocal
from ..models import Production, Show, Casting, Actor

OLLAMA_URL = "http://localhost:11434/api/generate"
OLLAMA_MODEL = "gemma3:4b"

collection = get_collection("production_docs")


# ── ChromaDB 검색 ─────────────────────────────────────────
def search_productions(query: str, n_results: int = 3) -> list[dict]:
    query_embedding = embed_texts([query])[0]
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=n_results,
        include=["documents", "metadatas", "distances"]
    )
    hits = []
    for doc, meta, dist in zip(
        results["documents"][0],
        results["metadatas"][0],
        results["distances"][0]
    ):
        hits.append({
            "document": doc,
            "metadata": meta,
            "score": round(1 - dist, 4)
        })
    return hits


# ── SQLite: 특정 배우들이 함께 출연한 회차 검색 ───────────
def search_shows_by_actors(
    actor_names: list[str],
    exclude_actor_names: list[str] = None
) -> list[dict]:
    """
    actor_names: 모두 포함되어야 하는 배우 목록
    exclude_actor_names: 한 명이라도 포함되면 제외할 배우 목록
    """
    db = SessionLocal()
    try:
        # 포함 배우 ID 조회
        include_actors = []
        for name in actor_names:
            actor = db.query(Actor).filter(Actor.name.contains(name)).first()
            if not actor:
                return []
            include_actors.append(actor)

        # 포함 배우 전원이 출연한 show_id 교집합
        # 각 배우별 show_id 집합을 구해서 교집합
        show_id_sets = []
        for actor in include_actors:
            ids = set(
                row.show_id for row in
                db.query(Casting.show_id)
                .filter(Casting.actor_id == actor.id)
                .all()
            )
            show_id_sets.append(ids)

        common_show_ids = show_id_sets[0]
        for s in show_id_sets[1:]:
            common_show_ids = common_show_ids & s

        if not common_show_ids:
            return []

        # 제외 배우 처리
        if exclude_actor_names:
            exclude_actors = []
            for name in exclude_actor_names:
                actor = db.query(Actor).filter(Actor.name.contains(name)).first()
                if actor:
                    exclude_actors.append(actor)

            for actor in exclude_actors:
                exclude_ids = set(
                    row.show_id for row in
                    db.query(Casting.show_id)
                    .filter(Casting.actor_id == actor.id)
                    .all()
                )
                common_show_ids = common_show_ids - exclude_ids

        if not common_show_ids:
            return []

        # 회차 상세 조회
        result = []
        for show_id in sorted(common_show_ids):
            show = db.query(Show).filter(Show.id == show_id).first()
            if not show or show.is_cancelled:
                continue

            production = db.query(Production).filter(
                Production.id == show.production_id
            ).first()

            cast = (
                db.query(Casting, Actor)
                .join(Actor, Casting.actor_id == Actor.id)
                .filter(Casting.show_id == show_id)
                .all()
            )
            cast_str = ", ".join(f"{a.name}({c.role})" for c, a in cast)

            result.append({
                "date": str(show.show_date),
                "time": str(show.show_time)[:5],
                "production": production.title if production else "",
                "venue": production.venue if production else "",
                "cast": cast_str,
            })

        return result

    finally:
        db.close()


# ── 질의에서 배우 이름 추출 ───────────────────────────────
def extract_actor_names(query: str) -> dict:
    """
    LLM으로 질의에서 포함/제외 배우 이름을 추출.
    DB에 없는 이름도 인식 가능.
    """
    db = SessionLocal()
    try:
        all_actors = db.query(Actor).all()
        actor_name_set = {a.name for a in all_actors}
        actor_list_str = ", ".join(sorted(actor_name_set))
    finally:
        db.close()

    prompt = f"""당신은 뮤지컬/연극 공연 정보 시스템의 질의 분석기입니다.
아래 질의에서 배우 이름을 추출하고, 각각 "포함"할 배우와 "제외"할 배우로 분류하세요.

[분류 기준]
- 포함: 질의에서 찾고자 하는 배우 (예: "A와 B가 같이 한 공연" → A, B 모두 포함)
- 제외: "빼고", "제외", "말고", "없이" 앞에 등장하는 배우 (예: "A 공연 중 B 빼고" → A 포함, B 제외)

[등록된 배우 목록]
{actor_list_str}

[규칙]
1. 위 목록에 없는 이름이라도 사람 이름이라면 추출하세요.
2. 공연 제목(프랑켄슈타인, 벤허, 하데스타운 등)은 배우가 아닙니다.
3. 배우 이름이 전혀 없으면 include와 exclude 모두 빈 배열로 반환하세요.
4. 반드시 아래 JSON 형식으로만 답하세요. 설명 없이 JSON만 출력하세요.

[출력 형식]
{{"include": ["이름1", "이름2"], "exclude": ["이름3"]}}

[질의]
{query}

[JSON]"""

    try:
        response = requests.post(
            OLLAMA_URL,
            json={"model": OLLAMA_MODEL, "prompt": prompt, "stream": False},
            timeout=60,
        )
        response.raise_for_status()
        raw = response.json()["response"].strip()
        raw = raw.replace("```json", "").replace("```", "").strip()
        result = json.loads(raw)

        include_raw = result.get("include", [])
        exclude_raw = result.get("exclude", [])

        # DB에 있는 이름은 정확한 DB 이름으로 매핑
        # DB에 없는 이름은 그대로 유지 (나중에 not_in_db로 처리)
        def map_to_db(names):
            mapped = []
            for name in names:
                # DB에서 부분 일치 검색
                db2 = SessionLocal()
                try:
                    actor = db2.query(Actor).filter(
                        Actor.name.contains(name)
                    ).first()
                    if actor:
                        mapped.append(actor.name)
                    else:
                        mapped.append(name)  # DB에 없는 이름 그대로 유지
                finally:
                    db2.close()
            return mapped

        include_mapped = map_to_db(include_raw)
        exclude_mapped = map_to_db(exclude_raw)

        # DB에 없는 이름 분리
        db3 = SessionLocal()
        try:
            all_actors2 = db3.query(Actor).all()
            actor_name_set2 = {a.name for a in all_actors2}
        finally:
            db3.close()

        not_in_db_include = [n for n in include_mapped if n not in actor_name_set2]
        not_in_db_exclude = [n for n in exclude_mapped if n not in actor_name_set2]

        return {
            "include": [n for n in include_mapped if n in actor_name_set2],
            "exclude": [n for n in exclude_mapped if n in actor_name_set2],
            "not_in_db": not_in_db_include + not_in_db_exclude,
        }

    except Exception as e:
        print(f"[DEBUG] extract_actor_names 실패: {e}")
        print(f"[DEBUG] raw 응답: {raw if 'raw' in locals() else 'raw 없음'}")
        return {"include": [], "exclude": [], "not_in_db": []}

# ── 컨텍스트 조립 (일반용) ────────────────────────────────
def get_upcoming_shows(production_id: int) -> list[dict]:
    db = SessionLocal()
    try:
        shows = (
            db.query(Show)
            .filter(Show.production_id == production_id, Show.is_cancelled == False)
            .order_by(Show.show_date, Show.show_time)
            .limit(5)
            .all()
        )
        result = []
        for show in shows:
            cast = (
                db.query(Casting, Actor)
                .join(Actor, Casting.actor_id == Actor.id)
                .filter(Casting.show_id == show.id)
                .all()
            )
            cast_str = ", ".join(f"{a.name}({c.role})" for c, a in cast)
            result.append({
                "date": str(show.show_date),
                "time": str(show.show_time)[:5],
                "cast": cast_str,
            })
        return result
    finally:
        db.close()


def build_context(hits: list[dict]) -> str:
    context_parts = []
    for hit in hits:
        meta = hit["metadata"]
        production_id = meta.get("production_id")
        shows = get_upcoming_shows(production_id) if production_id else []

        part = hit["document"]
        if meta.get("run_start"):
            part += f"\n공연 기간: {meta['run_start']} ~ {meta['run_end']}"
        if shows:
            shows_text = "\n".join(
                f"  - {s['date']} {s['time']} | {s['cast']}" for s in shows
            )
            part += f"\n회차 정보:\n{shows_text}"

        context_parts.append(part)
    return "\n\n---\n\n".join(context_parts)


# ── LLM 호출 ─────────────────────────────────────────────
def call_llm(prompt: str) -> str:
    response = requests.post(
        OLLAMA_URL,
        json={"model": OLLAMA_MODEL, "prompt": prompt, "stream": False},
        timeout=180,
    )
    response.raise_for_status()
    return response.json()["response"].strip()


# ── 메인 RAG 파이프라인 ───────────────────────────────────
def ask(query: str) -> dict:
    actor_info = extract_actor_names(query)
    # print(f"[DEBUG] actor_info: {actor_info}")  # 추가
    include_actors = actor_info["include"]
    exclude_actors = actor_info["exclude"]
    not_in_db = actor_info.get("not_in_db", [])
    # print(f"[DEBUG] include: {include_actors}, exclude: {exclude_actors}, not_in_db: {not_in_db}")  # 추가

    if include_actors or not_in_db:
        # DB에 없는 배우가 있으면 먼저 안내
        if not_in_db and not include_actors:
            # DB에 있는 배우가 아무도 없는 경우
            answer = f"'{', '.join(not_in_db)}'은(는) 데이터베이스에 등록되지 않은 배우입니다. 현재 등록된 배우 정보로만 검색이 가능합니다."
            return {
                "query": query,
                "answer": answer,
                "mode": "actor_search",
                "include_actors": [],
                "exclude_actors": [],
                "not_in_db": not_in_db,
                "matched_shows": 0,
                "sources": [],
            }

        shows = search_shows_by_actors(include_actors, exclude_actors)
        # print(f"[DEBUG] shows count: {len(shows)}")  # 추가
        if shows:
            print(f"[DEBUG] shows[0]: {shows[0]}")   # 추가

        if not shows:
            if exclude_actors:
                context = (
                    f"{', '.join(include_actors)}가 함께 출연하면서 "
                    f"{', '.join(exclude_actors)}가 없는 회차가 데이터에 존재하지 않습니다."
                )
            else:
                context = (
                    f"{', '.join(include_actors)}가 함께 출연한 회차가 "
                    f"데이터에 존재하지 않습니다."
                )
        else:
            # 상위 10개만 LLM에 전달
            display_shows = shows[:10]
            shows_text = "\n".join(
                f"  - {s['date']} {s['time']} | {s['production']} | {s['venue']}\n    캐스트: {s['cast']}"
                for s in display_shows
            )
            actor_label = " + ".join(include_actors)
            if exclude_actors:
                actor_label += f" (제외: {', '.join(exclude_actors)})"

            total = len(shows)
            more = f"\n  (외 {total - 10}개 회차 더 있음)" if total > 10 else ""

            context = f"[{actor_label} 출연 회차 - 총 {total}개]\n{shows_text}{more}"

        # DB에 없는 배우 안내 추가
        not_in_db_notice = ""
        if not_in_db:
            not_in_db_notice = (
                f"\n\n[중요] '{', '.join(not_in_db)}'은(는) 데이터베이스에 없는 배우입니다.  단, '{', '.join(include_actors)}'의 출연 회차는 위 데이터에 있으니 해당 정보는 구체적인 스케줄과 함께 정상적으로 안내하고, 미등록 배우에 대해서는 별도로 언급하세요."
            )

        prompt = f"""당신은 뮤지컬/연극 정보를 안내하는 어시스턴트입니다.
아래 데이터를 바탕으로 질문에 답하세요.

[데이터]
{context}{not_in_db_notice}

[질문]
{query}

[답변]"""

        answer = call_llm(prompt)
        return {
            "query": query,
            "answer": answer,
            "mode": "actor_search",
            "include_actors": include_actors,
            "exclude_actors": exclude_actors,
            "not_in_db": not_in_db,
            "matched_shows": len(shows) if include_actors else 0,
            "sources": list({s["production"] for s in shows}) if include_actors and shows else [],
        }


    # 3. 일반 질의 → ChromaDB RAG
    hits = search_productions(query)
    context = build_context(hits)

    prompt = f"""당신은 뮤지컬/연극 정보를 안내하는 어시스턴트입니다.
아래 제공된 공연 정보만을 바탕으로 질문에 답하세요.
정보에 없는 내용은 "해당 정보가 없습니다"라고 답하세요.

[공연 정보]
{context}

[질문]
{query}

[답변]"""

    answer = call_llm(prompt)
    return {
        "query": query,
        "answer": answer,
        "mode": "rag_search",
        "sources": [h["metadata"]["title"] for h in hits],
        "scores": [h["score"] for h in hits],
    }