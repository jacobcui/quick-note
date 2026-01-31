from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, field_validator


class NoteBase(BaseModel):
    title: str
    content: str


class NoteCreate(NoteBase):
    pass


class NoteUpdate(BaseModel):
    title: Optional[str] = None
    content: Optional[str] = None


class Note(NoteBase):
    id: int
    notebook_id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class NotebookBase(BaseModel):
    title: str


class NotebookCreate(NotebookBase):
    pass


class NoteSummary(BaseModel):
    id: int
    title: str
    content: Optional[str] = None  # Optional or truncated content
    notebook_id: int
    created_at: datetime
    updated_at: datetime

    @field_validator("content", mode="before")
    @classmethod
    def truncate_content(cls, v):
        if v and isinstance(v, str) and len(v) > 200:
            return v[:200]
        return v

    class Config:
        from_attributes = True


class Notebook(NotebookBase):
    id: int
    created_at: datetime
    notes: List[NoteSummary] = []

    class Config:
        from_attributes = True


class SearchResult(BaseModel):
    note: Note
    similarity: float


class ChatRequest(BaseModel):
    query: str


class ChatResponse(BaseModel):
    answer: str
    sources: List[Note]
