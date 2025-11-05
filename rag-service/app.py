# rag-service/app.py
from fastapi import FastAPI, HTTPException, UploadFile, File
from pydantic import BaseModel
from typing import List
import uuid
from rag import upsert_documents, retrieve
import json
import os

app = FastAPI(title="RAG Service", version="1.0")

class IngestItem(BaseModel):
    id: str = None
    text: str
    metadata: dict = {}

class QueryRequest(BaseModel):
    query: str
    k: int = 4

@app.post("/v1/ingest/bulk")
async def ingest_bulk(items: List[IngestItem]):
    ids, texts, metas = [], [], []
    for it in items:
        ids.append(it.id or str(uuid.uuid4()))
        texts.append(it.text)
        metas.append(it.metadata or {})
    upsert_documents(ids, texts, metas)
    return {"ingested": len(items)}

@app.post("/v1/query")
async def query(req: QueryRequest):
    results = retrieve(req.query, k=req.k)
    return {"results": results}

@app.get("/health")
async def health():
    return {"status": "ok"}


