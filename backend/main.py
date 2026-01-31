from typing import List

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

import crud
import database
import models
import rag
import schemas

# Create tables
# In production, use Alembic. Here we just create all.
# Ensure vector extension exists
# We can't easily run "CREATE EXTENSION" from sqlalchemy without raw sql connection first,
# but usually we do it in migration.
# For this setup, we assume the docker image handles it or we run it once.
# The pgvector/pgvector image has the extension available, but it must be enabled in the DB.
# We can try to enable it on startup.

app = FastAPI(title="Quick Note Local RAG")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, strict list
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Dependency
def get_db():
    db = database.SessionLocal()
    try:
        # Try to enable vector extension if not exists
        # This is a bit hacky for production but good for auto-setup
        try:
            db.execute(database.text("CREATE EXTENSION IF NOT EXISTS vector"))
            db.commit()
        except Exception:
            db.rollback()
            pass  # Might already exist or permissions issue
        yield db
    finally:
        db.close()


@app.on_event("startup")
def on_startup():
    # Create tables
    # This might fail if vector type is not recognized yet, but get_db tries to create extension.
    # However, create_all runs before get_db is called in dependencies.
    # We need a dedicated engine connection to create extension.
    try:
        with database.engine.connect() as conn:
            conn.execute(database.text("CREATE EXTENSION IF NOT EXISTS vector"))
            conn.commit()
    except Exception as e:
        print(f"Warning: Could not create vector extension: {e}")

    models.Base.metadata.create_all(bind=database.engine)


@app.post("/notebooks/", response_model=schemas.Notebook)
def create_notebook(
    notebook: schemas.NotebookCreate, db: Session = Depends(database.get_db)
):
    return crud.create_notebook(db=db, notebook=notebook)


@app.get("/notebooks/", response_model=List[schemas.Notebook])
def read_notebooks(
    skip: int = 0, limit: int = 100, db: Session = Depends(database.get_db)
):
    return crud.get_notebooks(db, skip=skip, limit=limit)


@app.get("/notebooks/{notebook_id}", response_model=schemas.Notebook)
def read_notebook(notebook_id: int, db: Session = Depends(database.get_db)):
    db_notebook = crud.get_notebook(db, notebook_id=notebook_id)
    if db_notebook is None:
        raise HTTPException(status_code=404, detail="Notebook not found")
    return db_notebook


@app.delete("/notebooks/{notebook_id}")
def delete_notebook(notebook_id: int, db: Session = Depends(database.get_db)):
    db_notebook = crud.delete_notebook(db, notebook_id=notebook_id)
    if db_notebook is None:
        raise HTTPException(status_code=404, detail="Notebook not found")
    return {"ok": True}


@app.post("/notebooks/{notebook_id}/notes/", response_model=schemas.Note)
def create_note(
    notebook_id: int, note: schemas.NoteCreate, db: Session = Depends(database.get_db)
):
    return crud.create_note(db=db, note=note, notebook_id=notebook_id)


@app.get("/notes/{note_id}", response_model=schemas.Note)
def read_note(note_id: int, db: Session = Depends(database.get_db)):
    db_note = crud.get_note(db, note_id=note_id)
    if db_note is None:
        raise HTTPException(status_code=404, detail="Note not found")
    return db_note


@app.put("/notes/{note_id}", response_model=schemas.Note)
def update_note(
    note_id: int, note: schemas.NoteUpdate, db: Session = Depends(database.get_db)
):
    db_note = crud.update_note(db, note_id=note_id, note=note)
    if db_note is None:
        raise HTTPException(status_code=404, detail="Note not found")
    return db_note


@app.delete("/notes/{note_id}")
def delete_note(note_id: int, db: Session = Depends(database.get_db)):
    db_note = crud.delete_note(db, note_id=note_id)
    if db_note is None:
        raise HTTPException(status_code=404, detail="Note not found")
    return {"ok": True}


@app.get("/search/", response_model=List[schemas.Note])
def search_notes(query: str, db: Session = Depends(database.get_db)):
    return crud.search_notes(db, query)


@app.post("/chat/", response_model=schemas.ChatResponse)
def chat(request: schemas.ChatRequest, db: Session = Depends(database.get_db)):
    # 1. Search for relevant notes
    # Use a threshold to filter out irrelevant notes (0.8 means similarity > 0.2)
    # Relaxed from 0.7 to 0.8 to allow more fuzzy matches while still filtering complete noise
    relevant_notes = crud.search_notes(db, request.query, limit=5, threshold=0.8)

    # 2. Generate answer using LLM
    answer = rag.generate_answer(request.query, relevant_notes)

    return schemas.ChatResponse(answer=answer, sources=relevant_notes)
