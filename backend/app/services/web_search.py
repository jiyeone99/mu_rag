import os
from tavily import TavilyClient
from datetime import datetime

client = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))

MUSICAL_SITES = [
    "interpark.com",
    "yes24.com",
    "playdb.co.kr",
]

def search_musical_info(query: str, max_results: int = 3) -> list[dict]:
    """
    뮤지컬/연극 관련 최신 웹 정보 검색.
    공연 예매처 위주로 검색하되 결과 없으면 일반 검색으로 fallback.
    """
    current_year = datetime.now().year
    
    # 기간 관련 키워드 감지
    period_keywords = ["하반기", "상반기", "올해", "내년", "최신", "새로운"]
    has_period = any(kw in query for kw in period_keywords)

    if "하반기" in query:
        search_query = f"{query} 7월 8월 9월 10월 11월 12월 {current_year}"
    elif "상반기" in query:
        search_query = f"{query} 1월 2월 3월 4월 5월 6월 {current_year}"
    elif has_period:
        search_query = f"{query} {current_year} {current_year+1}"
    else:
        search_query = f"{query} 공연 일정 캐스팅 {current_year}"

    try:
        # 도메인 제한 없이, 쿼리만 구체화
        result = client.search(
            query=search_query,
            max_results=max_results,
            search_depth="advanced",  # basic → advanced
            include_answer=True,      # Tavily 자체 요약 포함
        )

        # Tavily 자체 요약이 있으면 먼저 활용
        tavily_answer = result.get("answer", "")
        hits = result.get("results", [])

        print(f"[web_search] tavily_answer: {tavily_answer[:200] if tavily_answer else 'None'}")
        for h in hits:
            print(f"[web_search] title: {h.get('title')}")
            print(f"[web_search] content length: {len(h.get('content', ''))}")
            print(f"[web_search] content preview: {h.get('content', '')[:200]}")

        formatted = []
        if tavily_answer:
            formatted.append({
                "title": "Tavily 요약",
                "url": "",
                "content": tavily_answer,
            })

        formatted += [
            {
                "title": h.get("title", ""),
                "url": h.get("url", ""),
                "content": h.get("content", "")[:800],  # 500 → 800
            }
            for h in hits
            if len(h.get("content", "")) > 100  # 너무 짧은 결과 필터링
        ]

        return formatted

    except Exception as e:
        print(f"[web_search 실패] {e}")
        return []



def format_search_results(results: list[dict]) -> str:
    """검색 결과를 LLM 컨텍스트용 텍스트로 변환"""
    if not results:
        return ""
    parts = []
    for r in results:
        parts.append(f"[출처: {r['title']}]\n{r['content']}")
    return "\n\n".join(parts)