import axios from 'axios';

const API_URL = 'http://localhost:8000';

export interface Note {
  id: number;
  title: string;
  content: string;
  notebook_id: number;
  created_at: string;
  updated_at: string;
}

export interface NoteSummary {
  id: number;
  title: string;
  content?: string;
  notebook_id: number;
  created_at: string;
  updated_at: string;
}

export interface Notebook {
  id: number;
  title: string;
  created_at: string;
  notes?: NoteSummary[];
}

export interface ChatResponse {
  answer: string;
  sources: Note[];
}

const api = axios.create({
  baseURL: API_URL,
});

export default {
  getNotebooks() {
    return api.get<Notebook[]>('/notebooks/');
  },
  createNotebook(title: string) {
    return api.post<Notebook>('/notebooks/', { title });
  },
  getNotebook(id: number) {
    return api.get<Notebook>(`/notebooks/${id}`);
  },
  getNote(id: number) {
    return api.get<Note>(`/notes/${id}`);
  },
  deleteNotebook(id: number) {
    return api.delete(`/notebooks/${id}`);
  },
  createNote(notebookId: number, note: { title: string; content: string }) {
    return api.post<Note>(`/notebooks/${notebookId}/notes/`, note);
  },
  updateNote(noteId: number, note: { title?: string; content?: string }) {
    return api.put<Note>(`/notes/${noteId}`, note);
  },
  deleteNote(noteId: number) {
    return api.delete(`/notes/${noteId}`);
  },
  search(query: string) {
    return api.get<Note[]>('/search/', { params: { query } });
  },
  chat(query: string) {
    return api.post<ChatResponse>('/chat/', { query });
  },
};
