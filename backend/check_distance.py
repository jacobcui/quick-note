import os

from sentence_transformers import SentenceTransformer
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

import models

# Setup DB connection
DATABASE_URL = "postgresql://user:password@localhost/quicknote"
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
db = SessionLocal()

# Setup Embedder
embedding_model_name = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
embedder = SentenceTransformer(embedding_model_name)


def check_distance(query):
    print(f"Query: {query}")
    query_embedding = embedder.encode(query).tolist()

    # Query with distance
    stmt = (
        select(
            models.Note,
            models.Note.embedding.cosine_distance(query_embedding).label("distance"),
        )
        .order_by(models.Note.embedding.cosine_distance(query_embedding))
        .limit(5)
    )

    results = db.execute(stmt).all()

    for note, distance in results:
        print(f"Distance: {distance:.4f} - Title: {note.title}")


if __name__ == "__main__":
    check_distance("3**3=?")
    print("-" * 20)
    check_distance("test")  # Assuming there's a note with 'test'
