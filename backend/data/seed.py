import sys, os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from datetime import date, time, timedelta
from app.database import SessionLocal, engine, Base
from app.models import Production, Actor, Show, Casting

Base.metadata.create_all(bind=engine)
db = SessionLocal()

# ── 1. 작품 ──────────────────────────────────────────────
productions_data = [
    {
        "title": "프랑켄슈타인",
        "category": "뮤지컬",
        "venue": "블루스퀘어 신한카드홀",
        "synopsis": "19세기 과학자 빅터 프랑켄슈타인과 그가 창조한 괴물의 이야기. 창조와 책임, 인간의 본질을 탐구하는 대형 뮤지컬.",
        "seasons": [
            {"run_start": date(2014,3,11),  "run_end": date(2014,5,18)},
            {"run_start": date(2015,11,26), "run_end": date(2016,3,20)},
            {"run_start": date(2018,6,20),  "run_end": date(2018,8,26)},
            {"run_start": date(2021,11,24), "run_end": date(2022,2,18)},
            {"run_start": date(2024,6,5),   "run_end": date(2024,8,25)},
        ],
        "seasons_cast": [
            # 빅터/자크, 앙리/괴물, 줄리아/까뜨린느, 엘렌/에바
            [["유준상","빅터/자크"],["박은태","앙리/괴물"],["리사","줄리아/까뜨린느"],["서지영","엘렌/에바"]],
            [["유준상","빅터/자크"],["박은태","앙리/괴물"],["안시하","줄리아/까뜨린느"],["서지영","엘렌/에바"]],
            [["류정한","빅터/자크"],["박은태","앙리/괴물"],["안시하","줄리아/까뜨린느"],["서지영","엘렌/에바"]],
            [["민우혁","빅터/자크"],["박은태","앙리/괴물"],["해나","줄리아/까뜨린느"],["서지영","엘렌/에바"]],
            [["유준상","빅터/자크"],["박은태","앙리/괴물"],["선민","줄리아/까뜨린느"],["전수미","엘렌/에바"]],
        ]
    },
    {
        "title": "벤허",
        "category": "뮤지컬",
        "venue": "세종문화회관 대극장",
        "synopsis": "로마 시대를 배경으로 유다 벤허와 메셀라의 우정과 배신, 복수와 용서의 서사를 담은 대형 뮤지컬.",
        "seasons": [
            {"run_start": date(2017,8,24),  "run_end": date(2017,10,29)},
            {"run_start": date(2019,7,30),  "run_end": date(2019,10,13)},
            {"run_start": date(2023,9,2),   "run_end": date(2023,11,19)},
        ],
        "seasons_cast": [
            [["유준상","유다 벤허"],["박민성","메셀라"],["아이비","에스더"],["서지영","미리암"]],
            [["박은태","유다 벤허"],["박민성","메셀라"],["김지우","에스더"],["서지영","미리암"]],
            [["박은태","유다 벤허"],["이지훈","메셀라"],["윤공주","에스더"],["한지연","미리암"]],
        ]
    },
    {
        "title": "하데스타운",
        "category": "뮤지컬",
        "venue": "충무아트센터 대극장",
        "synopsis": "그리스 신화 오르페우스와 에우리디케를 배경으로, 하데스의 지하 세계와 사랑의 힘을 재해석한 뮤지컬.",
        "seasons": [
            {"run_start": date(2021,9,7),  "run_end": date(2022,2,27)},
            {"run_start": date(2024,7,12), "run_end": date(2024,10,6)},
        ],
        "seasons_cast": [
            [["조형균","오르페우스"],["최재림","헤르메스"],["김선영","페르세포네"],["김환희","에우리디케"],["지현준","하데스"]],
            [["조형균","오르페우스"],["최정원","헤르메스"],["김선영","페르세포네"],["김환희","에우리디케"],["지현준","하데스"]],
        ]
    },
]

# ── 2. DB 삽입 ────────────────────────────────────────────
actor_cache = {}  # name → Actor 객체 (중복 방지)

def get_or_create_actor(name: str) -> Actor:
    if name not in actor_cache:
        actor = db.query(Actor).filter(Actor.name == name).first()
        if not actor:
            actor = Actor(name=name)
            db.add(actor)
            db.flush()
        actor_cache[name] = actor
    return actor_cache[name]

for p_data in productions_data:
    for season_idx, season in enumerate(p_data["seasons"]):
        # 작품은 시즌마다 별도 레코드 (run_start/run_end가 다르므로)
        prod = Production(
            title=p_data["title"],
            category=p_data["category"],
            venue=p_data["venue"],
            run_start=season["run_start"],
            run_end=season["run_end"],
            synopsis=p_data["synopsis"],
        )
        db.add(prod)
        db.flush()

        # 해당 시즌 캐스트
        season_cast = p_data["seasons_cast"][season_idx]

        # 공연 시작일로부터 화/목/토 기준 2주치 회차 생성
        show_days = []
        current = season["run_start"]
        while len(show_days) < 6:
            if current.weekday() in (1, 3, 5):  # 화=1, 목=3, 토=5
                show_days.append(current)
            current += timedelta(days=1)

        show_times = [time(14, 0), time(19, 30)]

        for i, show_day in enumerate(show_days):
            show_time = show_times[i % 2]
            show = Show(
                production_id=prod.id,
                show_date=show_day,
                show_time=show_time,
            )
            db.add(show)
            db.flush()

            for actor_name, role in season_cast:
                actor = get_or_create_actor(actor_name)
                casting = Casting(
                    show_id=show.id,
                    actor_id=actor.id,
                    role=role,
                )
                db.add(casting)

db.commit()
print("✅ 샘플 데이터 삽입 완료")
db.close()