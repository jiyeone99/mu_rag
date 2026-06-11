import sys, os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# DB 경로를 절대경로로 명시
from sqlalchemy import create_engine, text

DB_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "data", "musical.db"
)
engine = create_engine(f"sqlite:///{DB_PATH}", connect_args={"check_same_thread": False})
from sqlalchemy import text

with engine.connect() as conn:
    # status 컬럼 추가
    try:
        conn.execute(text("ALTER TABLE viewing_logs ADD COLUMN status TEXT DEFAULT 'watched'"))
        print("✅ status 컬럼 추가")
    except Exception as e:
        print(f"⚠️ status 컬럼: {e}")

    # production_id 컬럼 추가
    try:
        conn.execute(text("ALTER TABLE viewing_logs ADD COLUMN production_id INTEGER REFERENCES productions(id)"))
        print("✅ production_id 컬럼 추가")
    except Exception as e:
        print(f"⚠️ production_id 컬럼: {e}")

    # show_id nullable 처리 (SQLite는 ALTER COLUMN 미지원 → 데이터만 처리)
    # production_id 채우기 (show → production 역추적)
    conn.execute(text("""
        UPDATE viewing_logs
        SET production_id = (
            SELECT production_id FROM shows WHERE shows.id = viewing_logs.show_id
        )
        WHERE show_id IS NOT NULL AND production_id IS NULL
    """))
    print("✅ production_id 채우기 완료")

    # 기존 데이터 상태 설정
    conn.execute(text("""
        UPDATE viewing_logs
        SET status = 'reviewed'
        WHERE memo IS NOT NULL AND memo != ''
    """))
    conn.execute(text("""
        UPDATE viewing_logs
        SET status = 'watched'
        WHERE (memo IS NULL OR memo = '') AND status = 'watched'
    """))
    print("✅ 기존 데이터 status 마이그레이션 완료")

    conn.commit()

print("마이그레이션 완료")