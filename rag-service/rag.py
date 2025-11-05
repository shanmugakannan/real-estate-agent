# rag-service/rag.py
from typing import List
import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer
from langchain.docstore.document import Document
import os

# Chroma in-process (persist to disk)
CHROMA_DIR = os.getenv("CHROMA_DIR", "/data/chroma")

client = chromadb.Client(Settings(chroma_db_impl="duckdb+parquet", persist_directory=CHROMA_DIR))

# choose a local transformer model (small for CPU dev; swap to a GPU model in prod)
EMBED_MODEL = os.getenv("EMBED_MODEL", "all-MiniLM-L6-v2")
embedder = SentenceTransformer(EMBED_MODEL)

COLLECTION_NAME = "real_estate_listings"
if COLLECTION_NAME not in [c.name for c in client.list_collections()]:
    collection = client.create_collection(name=COLLECTION_NAME)
else:
    collection = client.get_collection(COLLECTION_NAME)

def embed_texts(texts: List[str]):
    # returns list of vectors
    vectors = embedder.encode(texts, show_progress_bar=False)
    return vectors

def upsert_documents(ids: List[str], texts: List[str], metadatas: List[dict]):
    vectors = embed_texts(texts)
    collection.upsert(ids=ids, embeddings=vectors.tolist(), metadatas=metadatas, documents=texts)

def retrieve(query: str, k: int = 4):
    qvec = embed_texts([query])[0]
    results = collection.query(query_embeddings=[qvec], n_results=k)
    # results contains 'documents', 'metadatas', 'ids', 'distances'
    docs = []
    for doc_text, meta in zip(results["documents"][0], results["metadatas"][0]):
        docs.append({"text": doc_text, "meta": meta})
    return docs


