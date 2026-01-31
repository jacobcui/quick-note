from sqlalchemy.orm import Session

import models
import rag
import schemas


def get_notebooks(db: Session, skip: int = 0, limit: int = 100):
    return db.query(models.Notebook).offset(skip).limit(limit).all()


def create_notebook(db: Session, notebook: schemas.NotebookCreate):
    db_notebook = models.Notebook(title=notebook.title)
    db.add(db_notebook)
    db.commit()
    db.refresh(db_notebook)
    return db_notebook


def get_notebook(db: Session, notebook_id: int):
    return db.query(models.Notebook).filter(models.Notebook.id == notebook_id).first()


def delete_notebook(db: Session, notebook_id: int):
    db_notebook = (
        db.query(models.Notebook).filter(models.Notebook.id == notebook_id).first()
    )
    if db_notebook:
        db.delete(db_notebook)
        db.commit()
    return db_notebook


def get_notes(db: Session, notebook_id: int, skip: int = 0, limit: int = 100):
    return (
        db.query(models.Note)
        .filter(models.Note.notebook_id == notebook_id)
        .order_by(models.Note.title)
        .offset(skip)
        .limit(limit)
        .all()
    )


def get_note(db: Session, note_id: int):
    return db.query(models.Note).filter(models.Note.id == note_id).first()


def create_note(db: Session, note: schemas.NoteCreate, notebook_id: int):
    # Generate embedding
    embedding = rag.get_embedding(f"{note.title}\n{note.content}")

    db_note = models.Note(
        **note.model_dump(), notebook_id=notebook_id, embedding=embedding
    )
    db.add(db_note)
    db.commit()
    db.refresh(db_note)
    return db_note


def update_note(db: Session, note_id: int, note: schemas.NoteUpdate):
    db_note = db.query(models.Note).filter(models.Note.id == note_id).first()
    if not db_note:
        return None

    update_data = note.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_note, key, value)

    # Update embedding if content or title changed
    if "title" in update_data or "content" in update_data:
        text_to_embed = f"{db_note.title}\n{db_note.content}"
        db_note.embedding = rag.get_embedding(text_to_embed)

    db.commit()
    db.refresh(db_note)
    return db_note


def delete_note(db: Session, note_id: int):
    db_note = db.query(models.Note).filter(models.Note.id == note_id).first()
    if db_note:
        db.delete(db_note)
        db.commit()
    return db_note


def search_notes(db: Session, query: str, limit: int = 5, threshold: float = None):
    query_embedding = rag.get_embedding(query)
    # Using cosine distance operator <=>
    # We want the smallest distance
    query_obj = db.query(models.Note)

    distance_expr = models.Note.embedding.cosine_distance(query_embedding)

    if threshold is not None:
        query_obj = query_obj.filter(distance_expr < threshold)

    items = query_obj.order_by(distance_expr).limit(limit).all()

    # We can calculate similarity if needed, but for now just return the notes
    # Distance is 0 to 2. Similarity is 1 - distance/2 (approx) or just 1-distance.
    # Actually pgvector cosine distance is 1 - cosine_similarity.
    return items
