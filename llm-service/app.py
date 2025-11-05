# llm-service/app.py
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from gemini_wrapper import generate_from_gemini
import logging

app = FastAPI(title="LLM Service")

class GenerateRequest(BaseModel):
    prompt: str
    max_tokens: int = 512
    temperature: float = 0.0
    model: str = "gemini-1.5-flash"

@app.post("/v1/generate")
def generate(req: GenerateRequest):
    try:
        res = generate_from_gemini(req.prompt, max_tokens=req.max_tokens, temperature=req.temperature, model=req.model)
        return {"text": res["text"]}
    except Exception as e:
        logging.exception("LLM generate failed")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/health")
def health():
    return {"status":"ok"}

