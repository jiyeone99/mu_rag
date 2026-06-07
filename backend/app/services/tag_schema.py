# 정식 태그 체계
# 나중에 여기에 추가하면 자동으로 추천 태그 목록에 반영됨

OFFICIAL_TAGS: dict[str, list[str]] = {
    "분위기": ["깔깔극", "어두움", "따뜻함", "화려함", "새드", "힐링", "판타지", "신화"],
    "서사":   ["반전있음", "원작충실", "각색미", "드라마", "열린결말",
               "서사탄탄", "서사구멍", "호불호강함", "퀴어"],
    "관람조건": ["예습필요", "초심자환영", "솔플환영", "친구끼리",
                "연인끼리", "부모님과", "이머시브"],
    "관람강도": ["몰입도높음", "가볍게볼만", "감정소모큼", "여운길음",
                "회전문", "자첫자막", "철학적"],
    "음악":   ["웅장한오케스트라", "현대음악", "락", "재즈",
               "현악기위주", "서정적", "주크박스"],
}

# 태그 소스 상수
SOURCE_OFFICIAL  = "official"   # 정식 태그 (사용자 클릭 선택)
SOURCE_USER      = "user"       # 사용자가 직접 입력한 자유 태그
SOURCE_LLM       = "llm"        # LLM이 정식 태그 중 자동 선택
SOURCE_SUGGESTED = "suggested"  # LLM이 새로 제안한 비정식 태그

def is_official(tag_value: str) -> bool:
    """태그 값이 정식 태그 목록에 있는지 확인"""
    for values in OFFICIAL_TAGS.values():
        if tag_value in values:
            return True
    return False

def get_category(tag_value: str) -> str | None:
    """태그 값으로 카테고리 찾기"""
    for category, values in OFFICIAL_TAGS.items():
        if tag_value in values:
            return category
    return None