import logging
import os
import re
import time
from typing import List

from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from openai import OpenAI
from sentence_transformers import SentenceTransformer

import schemas

# Configure logging
logging.basicConfig(
    filename="rag_debug.log", level=logging.INFO, format="%(asctime)s %(message)s"
)


# Load embedding model
# This might take a moment on first run to download
embedding_model_name = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
embedder = SentenceTransformer(embedding_model_name)

# LLM Client
client = OpenAI(
    api_key=os.getenv("OPENAI_API_KEY", "sk-placeholder"),
    base_url=os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1"),
)
llm_model = os.getenv("LLM_MODEL", "gpt-4.1")


def strip_html(text: str) -> str:
    start_time = time.time()
    clean = re.compile("<.*?>", re.DOTALL)
    cleaned = re.sub(clean, " ", text)
    duration = time.time() - start_time
    logging.info(
        f"strip_html: original_len={len(text)}, cleaned_len={len(cleaned)}, duration={duration:.4f}s"
    )
    if len(cleaned) > 10000:
        logging.info(f"clean_text_preview: {cleaned[:200]}...")
    return cleaned.strip()


def get_embedding(text: str) -> List[float]:
    logging.info(f"get_embedding: starting for text length {len(text)}")
    # Strip HTML tags before embedding to get cleaner semantic representation
    clean_text = strip_html(text)

    start_time = time.time()
    embedding = embedder.encode(clean_text).tolist()
    duration = time.time() - start_time
    logging.info(f"get_embedding: encoding duration={duration:.4f}s")

    return embedding


class LocalEmbeddings(Embeddings):
    def __init__(self, model):
        self.model = model

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        # Strip HTML for embedding
        clean_texts = [strip_html(t) for t in texts]
        return self.model.encode(clean_texts).tolist()

    def embed_query(self, text: str) -> List[float]:
        clean_text = strip_html(text)
        return self.model.encode(clean_text).tolist()


def generate_answer(query: str, context_notes: List[schemas.Note]) -> str:
    # 1. Convert notes to LangChain Documents
    # We strip HTML first to avoid splitting base64 strings into chunks
    docs = []
    if context_notes:
        for n in context_notes:
            clean_content = strip_html(n.content or "")
            if clean_content.strip():
                docs.append(
                    Document(page_content=clean_content, metadata={"title": n.title})
                )

    if not docs:
        # Proceed with empty context, let LLM answer from general knowledge
        context_str = "No relevant notes found."
    else:
        # 2. Split documents into chunks
        # This helps break down large notes (like images or long texts)
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200,
            length_function=len,
        )
        splits = text_splitter.split_documents(docs)

        if not splits:
            context_str = "No relevant notes found."
        else:
            # 3. Create a temporary vector store for these chunks
            # We use our local embedder wrapper
            try:
                vectorstore = FAISS.from_documents(splits, LocalEmbeddings(embedder))

                # 4. Retrieve the most relevant chunks
                # Get top 5-10 chunks depending on context size
                # Assuming ~1000 chars per chunk, 10 chunks is ~10k chars ~= 2-3k tokens
                relevant_splits = vectorstore.similarity_search(query, k=8)

                context_str = "\n\n".join(
                    [
                        f"Note '{d.metadata['title']}':\n{d.page_content}"
                        for d in relevant_splits
                    ]
                )
            except Exception as e:
                # Fallback if FAISS fails (e.g. empty content after splitting)
                print(f"Vector store error: {e}")
                # Just take the first few splits
                context_str = "\n\n".join(
                    [
                        f"Note '{d.metadata['title']}':\n{d.page_content}"
                        for d in splits[:5]
                    ]
                )

    system_prompt = (
        "You are a helpful assistant for a personal notebook system. "
        "Answer the user's question based on the provided context notes. "
        "If the answer is not in the context, you may answer using your general knowledge."
    )

    user_prompt = f"Context:\n{context_str}\n\nQuestion: {query}"

    try:
        response = client.chat.completions.create(
            model=llm_model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.7,
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"Error generating answer: {str(e)}"
