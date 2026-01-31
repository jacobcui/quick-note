# Quick Note - Local AI Notebook System

Quick Note is a powerful local notebook application designed for privacy and productivity. It combines the organizational structure of traditional note-taking apps (like Evernote) with advanced AI capabilities (Local RAG). You can write rich-text notes with images, organize them into notebooks, and use semantic search or a chat interface to retrieve information instantly.

## Features

*   **Notebooks & Notes**: Organize your thoughts hierarchically.
*   **Rich Text Editor**: A full-featured WYSIWYG editor (powered by Tiptap) supporting:
    *   **Formatting**: Bold, Italic, Underline, Colors, Alignment.
    *   **Media**: Paste images directly or upload them.
    *   **Structure**: Tables, Lists, Links.
*   **Local RAG (Chat with Notes)**: Ask questions to your notes in natural language. The system retrieves relevant context and generates answers using an LLM.
*   **Semantic Search**: Find notes by meaning, not just keywords (e.g., searching for "meals" can find notes about "food" or "dinner").
*   **Privacy Focused**: Your data and vector embeddings live locally on your machine (PostgreSQL). External LLM calls are optional and configurable.
*   **Data Safety**: Built-in backup and restore commands.

## Architecture & Design

*   **Frontend**:
    *   **Framework**: Vue 3 (Composition API) + TypeScript.
    *   **Styling**: TailwindCSS.
    *   **Editor**: Tiptap (Headless wrapper around ProseMirror).
*   **Backend**:
    *   **API**: FastAPI (Python).
    *   **Database**: PostgreSQL 16 with `pgvector` extension for storing vector embeddings.
    *   **ORM**: SQLAlchemy.
    *   **Dependency Management**: `uv`.
*   **AI / RAG Pipeline**:
    *   **Embeddings**: `sentence-transformers/all-MiniLM-L6-v2` (Runs locally within the container).
    *   **Vector Search**: `pgvector` using Cosine Distance.
    *   **Context Processing**: LangChain for text splitting and context management.
    *   **LLM**: Compatible with OpenAI API (GPT-4, etc.) or local alternatives (Ollama, vLLM).

## Prerequisites

*   **Docker** & **Docker Compose**
*   **Make** (Optional, for running convenience commands)
*   **OpenAI API Key** (Or a local LLM compatible with OpenAI API)

## Setup

1.  **Clone the repository**.
2.  **Configure Environment**:
    Create a `.env` file in the root directory and add your OpenAI API Key:
    ```bash
    OPENAI_API_KEY=sk-proj-....
    ```
    *Optional: To use a local LLM (e.g., Ollama):*
    ```bash
    OPENAI_BASE_URL=http://host.docker.internal:11434/v1
    LLM_MODEL=llama3
    ```

3.  **Start the System**:
    ```bash
    make up
    ```
    This will build and start the database, backend, and frontend containers.

4.  **Access the App**:
    *   **Frontend**: [http://localhost:3000](http://localhost:3000)
    *   **Backend Docs**: [http://localhost:8000/docs](http://localhost:8000/docs)

## Available Commands

The project includes a `Makefile` to simplify common development and operational tasks:

### General
| Command | Description |
| :--- | :--- |
| `make help` | Show list of available commands. |
| `make install` | Install dependencies locally for backend (`uv`) and frontend (`npm`). |
| `make build` | Build the Docker images. |
| `make up` | Start the entire system (DB, Backend, Frontend) in Docker (background mode). |
| `make down` | Stop and remove all running containers. |
| `make logs` | View and follow logs of all running containers. |

### Development
| Command | Description |
| :--- | :--- |
| `make dev_db` | Start **only** the Database container (useful for local coding). |
| `make dev_backend` | Run the Backend locally with auto-reload (requires `make dev_db` running). |
| `make dev_frontend` | Run the Frontend locally with hot-reload (available at `http://localhost:5173`). |

### Data Management
| Command | Description |
| :--- | :--- |
| `make backup-db` | Create a timestamped SQL backup of the database in `backups/` directory. |
| `make restore-db FILE=...` | Restore the database from a specific backup file. <br> Usage: `make restore-db FILE=backups/backup_2024...sql` |

## Development Workflow

To work on the code with live feedback (Hot Reload):

1.  **Start the Database**:
    ```bash
    make dev_db
    ```
2.  **Start Backend** (in a new terminal):
    ```bash
    make dev_backend
    ```
3.  **Start Frontend** (in a new terminal):
    ```bash
    make dev_frontend
    ```

The frontend will be available at [http://localhost:5173](http://localhost:5173) and will proxy API requests to `localhost:8000`.
