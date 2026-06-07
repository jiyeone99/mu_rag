from collections import Counter
from ..database import SessionLocal
from ..models import Production, ProductionTag, ViewingLog, Show
import requests

OLLAMA_URL = "http://localhost:11434/api/generate"
OLLAMA_MODEL = "gemma3:4b"


def get_user_tag_profile() -> dict[str, float]:
    """
    관람 이력 기반 태그 선호 프로파일 생성.
    본 작품이 많을수록, 같은 태그가 여러 작품에 있을수록 가중치 높아짐.
    반환: {태그값: 가중치}
    """
    db = SessionLocal()
    try:
        # 내가 본 production_id 목록
        viewed = (
            db.query(Show.production_id)
            .join(ViewingLog, ViewingLog.show_id == Show.id)
            .distinct()
            .all()
        )
        viewed_ids = [row.production_id for row in viewed]

        if not viewed_ids:
            return {}

        # 본 작품들의 태그 수집
        tags = (
            db.query(ProductionTag)
            .filter(ProductionTag.production_id.in_(viewed_ids))
            .all()
        )

        # 태그 빈도 카운트 → 가중치
        counter = Counter(t.tag_value for t in tags)
        total = sum(counter.values())

        return {tag: count / total for tag, count in counter.items()}

    finally:
        db.close()


def get_unviewed_productions() -> list[dict]:
    """
    아직 안 본 작품 목록과 태그를 반환.
    같은 제목의 작품(시즌 다른 것)은 가장 최근 시즌만 대표로 사용.
    """
    db = SessionLocal()
    try:
        viewed = (
            db.query(Show.production_id)
            .join(ViewingLog, ViewingLog.show_id == Show.id)
            .distinct()
            .all()
        )
        viewed_ids = set(row.production_id for row in viewed)

        all_productions = db.query(Production).all()

        # 제목별로 최신 시즌만 유지
        latest: dict[str, Production] = {}
        for p in all_productions:
            if p.id in viewed_ids:
                continue
            if p.title not in latest:
                latest[p.title] = p
            else:
                if (p.run_start or "") > (latest[p.title].run_start or ""):
                    latest[p.title] = p

        result = []
        for p in latest.values():
            tags = (
                db.query(ProductionTag)
                .filter(ProductionTag.production_id == p.id)
                .all()
            )
            tag_values = [t.tag_value for t in tags]
            result.append({
                "production_id": p.id,
                "title": p.title,
                "venue": p.venue,
                "run_start": str(p.run_start) if p.run_start else "",
                "run_end": str(p.run_end) if p.run_end else "",
                "tags": tag_values,
            })

        return result

    finally:
        db.close()


def cosine_similarity(profile: dict[str, float], tag_list: list[str]) -> float:
    """
    사용자 태그 프로파일과 작품 태그 목록의 코사인 유사도.
    tag_list는 등장 여부(0/1)로 벡터화.
    """
    if not profile or not tag_list:
        return 0.0

    tag_set = set(tag_list)
    dot = sum(weight for tag, weight in profile.items() if tag in tag_set)

    profile_norm = sum(w ** 2 for w in profile.values()) ** 0.5
    tag_norm = len(tag_set) ** 0.5

    if profile_norm == 0 or tag_norm == 0:
        return 0.0

    return dot / (profile_norm * tag_norm)


def recommend(top_n: int = 3) -> dict:
    """
    태그 기반 추천 + LLM 추천 이유 생성.
    """
    profile = get_user_tag_profile()
    if not profile:
        return {"error": "관람 이력이 없습니다. 먼저 관람 기록을 추가해주세요."}

    candidates = get_unviewed_productions()
    if not candidates:
        return {"error": "추천할 미관람 작품이 없습니다."}

    # 유사도 계산 및 정렬
    scored = []
    for p in candidates:
        score = cosine_similarity(profile, p["tags"])
        scored.append({**p, "score": round(score, 4)})

    scored.sort(key=lambda x: x["score"], reverse=True)
    top = scored[:top_n]

    # 상위 태그 (추천 이유 설명용)
    top_profile_tags = sorted(profile.items(), key=lambda x: x[1], reverse=True)[:5]
    profile_summary = ", ".join(f"{tag}({round(w*100)}%)" for tag, w in top_profile_tags)

    # LLM 추천 이유 생성
    candidates_text = "\n".join(
        f"- {p['title']}: {', '.join(p['tags']) if p['tags'] else '태그 없음'} (유사도: {p['score']})"
        for p in top
    )

    prompt = f"""당신은 뮤지컬/연극 추천 어시스턴트입니다.
사용자의 관람 취향과 추천 작품 목록을 바탕으로 추천 이유를 설명하세요.

[사용자 취향 태그]
{profile_summary}

[추천 작품 목록]
{candidates_text}

[규칙]
- 각 작품마다 1~2문장으로 추천 이유를 설명하세요.
- 취향 태그와 작품 태그의 공통점을 중심으로 설명하세요.
- 친근하고 자연스러운 한국어로 작성하세요.

[답변]"""

    response = requests.post(
        OLLAMA_URL,
        json={"model": OLLAMA_MODEL, "prompt": prompt, "stream": False},
        timeout=180,
    )
    response.raise_for_status()
    reason = response.json()["response"].strip()

    return {
        "user_profile": dict(top_profile_tags),
        "recommendations": top,
        "reason": reason,
    }