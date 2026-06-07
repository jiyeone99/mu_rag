import os
import chromadb
from chromadb.config import Settings

# 벡터 DB 파일도 외장하드 프로젝트 폴더 안에 저장
CHROMA_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "data", "chroma"
)

client = chromadb.PersistentClient(path=CHROMA_PATH)

# 컬렉션 가져오기 or 없으면 생성
def get_collection(name: str):
    return client.get_or_create_collection(
        name=name,
        metadata={"hnsw:space": "cosine"}  # 코사인 유사도 사용
    )