# api-gateway/app.py
from fastapi import FastAPI, UploadFile, File, HTTPException
from pydantic import BaseModel
import httpx
import os
import uuid
import logging
from typing import Optional

RAG_URL = os.getenv("RAG_URL", "http://rag-service:8001")
LLM_URL = os.getenv("LLM_URL", "http://llm-service:8002")
STT_ENABLED = os.getenv("STT_ENABLED", "false").lower() == "true"
TTS_ENABLED = os.getenv("TTS_ENABLED", "false").lower() == "true"
TEMP_DIR = os.getenv("TEMP_DIR", "/tmp")

app = FastAPI(title="API Gateway")

class TextQuery(BaseModel):
    user_id: Optional[str] = None
    query: str
    k: int = 4
    response_as_audio: bool = False

@app.post("/v1/query/text")
async def text_query(q: TextQuery):
    # 1. call RAG
    async with httpx.AsyncClient(timeout=30) as client:
        r = await client.post(f"{RAG_URL}/v1/query", json={"query": q.query, "k": q.k})
        if r.status_code != 200:
            raise HTTPException(status_code=502, detail="RAG service failed")
        rag_result = r.json()

        # 2. build prompt for Gemini
        context_texts = [d["text"] for d in rag_result["results"]]
        combined_context = "\n\n".join(context_texts)
        prompt = f"""
You are a real estate assistant. Use the context below and answer the question concisely.
Context:
{combined_context}

Question:
{q.query}

Answer in a friendly, short way and include relevant properties as bullets where applicable.
"""

        # 3. call LLM
        gen_resp = await client.post(f"{LLM_URL}/v1/generate", json={"prompt": prompt, "max_tokens": 400})
        if gen_resp.status_code != 200:
            raise HTTPException(status_code=502, detail="LLM service failed")
        gen_text = gen_resp.json().get("text", "")

    # 4. optionally create TTS (if enabled)
    if q.response_as_audio and TTS_ENABLED:
        # call local tts service - placeholder: /v1/tts
        async with httpx.AsyncClient(timeout=60) as client:
            tts_resp = await client.post(f"http://tts-service:8004/v1/tts", json={"text": gen_text})
            if tts_resp.status_code == 200:
                audio_url = tts_resp.json().get("audio_url")
                return {"text": gen_text, "audio_url": audio_url}
            else:
                # fallback: return text
                return {"text": gen_text, "warning": "tts failed, returning text"}
    return {"text": gen_text}

@app.post("/v1/query/voice")
async def voice_query(file: UploadFile = File(...), user_id: Optional[str] = None, k: int = 4):
    # save temporary
    fn = f"{TEMP_DIR}/{uuid.uuid4().hex}_{file.filename}"
    with open(fn, "wb") as f:
        f.write(await file.read())

    # 1. STT: local whisper (or external). Example using whisper python (if installed)
    if STT_ENABLED:
        import whisper
        model = whisper.load_model("small")
        result = model.transcribe(fn)
        text_query = result["text"]
    else:
        # if STT not available, return error
        raise HTTPException(status_code=400, detail="STT not enabled")

    # 2. reuse text query endpoint
    return await text_query_endpoint := await text_query_endpoint_handling(text_query=text_query, user_id=user_id, k=k)

# helper used by the endpoint to unify behavior (keeps code brief)
async def text_query_endpoint_handling(text_query: str, user_id: Optional[str], k: int):
    # Reuse the logic from /v1/query/text - simplified here for brevity
    async with httpx.AsyncClient(timeout=30) as client:
        r = await client.post(f"{RAG_URL}/v1/query", json={"query": text_query, "k": k})
        r.raise_for_status()
        rag_result = r.json()
        context_texts = [d["text"] for d in rag_result["results"]]
        combined_context = "\n\n".join(context_texts)
        prompt = f"""You are a real estate assistant. Context: {combined_context}\nQuestion: {text_query}"""
        gen_resp = await client.post(f"{LLM_URL}/v1/generate", json={"prompt": prompt, "max_tokens": 400})
        gen_resp.raise_for_status()
        gen_text = gen_resp.json().get("text", "")

    return {"text": gen_text}


