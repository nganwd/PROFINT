"""
PROFINT Backend — FastAPI Application
Provides API endpoints for OSINT individual profiling.
"""

import asyncio
import json
import os
import uuid
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, FileResponse
from pydantic import BaseModel

from collectors.base_collector import TargetInput
from pipeline import run_pipeline

load_dotenv()

app = FastAPI(
    title="PROFINT API",
    description="OSINT Individual Profiling Platform",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── In-memory job store ──────────────────────────────────
jobs: dict[str, dict] = {}
DATA_DIR = Path(__file__).parent / "data"


# ─── Models ───────────────────────────────────────────────
class SearchRequest(BaseModel):
    full_name: str = ""
    aliases: list[str] = []
    emails: list[str] = []
    phones: list[str] = []
    usernames: list[str] = []
    workplace: str = ""
    job_title: str = ""
    school: str = ""
    location: str = ""
    age: Optional[int] = None
    keywords: list[str] = []
    friends: list[str] = []
    gemini_api_key: str = ""


# ─── Endpoints ────────────────────────────────────────────
@app.get("/api/health")
async def health():
    return {"status": "ok", "service": "PROFINT"}


@app.post("/api/search")
async def start_search(req: SearchRequest):
    """Start a new OSINT profiling search. Returns job_id immediately."""
    api_key = req.gemini_api_key or os.getenv("GEMINI_API_KEY", "")
    if not api_key:
        raise HTTPException(400, "Gemini API key is required")
    if not req.full_name and not req.emails and not req.usernames:
        raise HTTPException(400, "At least a name, email, or username is required")

    job_id = str(uuid.uuid4())[:8]
    jobs[job_id] = {
        "status": "starting",
        "progress": 0,
        "message": "Initializing search...",
        "stage": "init",
        "results": None,
        "error": None,
        "log": [],
    }

    target = TargetInput(
        full_name=req.full_name,
        aliases=req.aliases,
        emails=req.emails,
        phones=req.phones,
        usernames=req.usernames,
        workplace=req.workplace,
        job_title=req.job_title,
        school=req.school,
        location=req.location,
        age=req.age,
        keywords=req.keywords,
        friends=req.friends,
    )

    task = asyncio.create_task(_run_job(job_id, target, api_key))
    jobs[job_id]["task"] = task

    return {"job_id": job_id}


async def _run_job(job_id: str, target: TargetInput, api_key: str):
    """Background task that runs the full pipeline."""
    def on_progress(stage: str, msg: str, pct: int):
        jobs[job_id]["stage"] = stage
        jobs[job_id]["message"] = msg
        jobs[job_id]["progress"] = pct
        jobs[job_id]["log"].append({"stage": stage, "msg": msg, "pct": pct})

    try:
        jobs[job_id]["status"] = "running"
        results = await run_pipeline(
            target=target,
            gemini_api_key=api_key,
            on_progress=on_progress,
        )
        jobs[job_id]["status"] = "complete"
        jobs[job_id]["progress"] = 100
        jobs[job_id]["message"] = "Search complete!"
        jobs[job_id]["results"] = results
    except asyncio.CancelledError:
        jobs[job_id]["status"] = "cancelled"
        jobs[job_id]["message"] = "Search cancelled by user."
        jobs[job_id]["progress"] = 0
    except Exception as e:
        jobs[job_id]["status"] = "error"
        jobs[job_id]["error"] = str(e)
        jobs[job_id]["message"] = f"Error: {e}"


@app.delete("/api/search/{job_id}")
async def cancel_search(job_id: str):
    """Cancel a running search."""
    if job_id not in jobs:
        raise HTTPException(404, "Job not found")

    job = jobs[job_id]
    if job["status"] in ("running", "starting"):
        task = job.get("task")
        if task and not task.done():
            task.cancel()
        job["status"] = "cancelled"
        job["message"] = "Search cancelled."
        return {"status": "cancelled", "job_id": job_id}

    return {"status": job["status"], "job_id": job_id}


@app.get("/api/search/{job_id}/status")
async def get_job_status(job_id: str):
    """Get current status of a search job."""
    if job_id not in jobs:
        raise HTTPException(404, "Job not found")

    job = jobs[job_id]
    return {
        "job_id": job_id,
        "status": job["status"],
        "stage": job["stage"],
        "progress": job["progress"],
        "message": job["message"],
        "has_results": job["results"] is not None,
        "error": job["error"],
        "log": job.get("log", []),
    }


@app.get("/api/search/{job_id}/stream")
async def stream_job_status(job_id: str):
    """SSE stream for real-time progress updates."""
    if job_id not in jobs:
        raise HTTPException(404, "Job not found")

    async def event_generator():
        last_log_len = 0
        while True:
            if job_id not in jobs:
                break

            job = jobs[job_id]
            current_log = job.get("log", [])

            # Send new log entries
            if len(current_log) > last_log_len:
                for entry in current_log[last_log_len:]:
                    data = json.dumps({
                        "status": job["status"],
                        "stage": entry["stage"],
                        "progress": entry["pct"],
                        "message": entry["msg"],
                    })
                    yield f"data: {data}\n\n"
                last_log_len = len(current_log)

            if job["status"] in ("complete", "error", "cancelled"):
                final = json.dumps({
                    "status": job["status"],
                    "progress": job["progress"],
                    "message": job["message"],
                })
                yield f"data: {final}\n\n"
                break

            await asyncio.sleep(0.5)

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@app.get("/api/search/{job_id}/results")
async def get_job_results(job_id: str):
    """Get full results of a completed search."""
    if job_id not in jobs:
        raise HTTPException(404, "Job not found")

    job = jobs[job_id]
    if job["status"] == "error":
        raise HTTPException(500, job["error"])
    if job["results"] is None:
        raise HTTPException(202, "Search still running")

    return job["results"]


@app.post("/api/search/{job_id}/upload")
async def upload_file(
    job_id: str,
    file: UploadFile = File(...),
    file_type: str = Form("image"),  # "image" or "document"
):
    """Upload additional images or documents to a job."""
    job_dir = DATA_DIR / job_id
    if not job_dir.exists():
        raise HTTPException(404, "Job not found")

    subdir = "images" if file_type == "image" else "documents"
    target_dir = job_dir / subdir
    target_dir.mkdir(parents=True, exist_ok=True)

    filename = file.filename or f"upload_{uuid.uuid4().hex[:8]}"
    filepath = target_dir / filename

    content = await file.read()
    filepath.write_bytes(content)

    return {
        "status": "ok",
        "filename": filename,
        "path": str(filepath),
        "type": file_type,
    }


@app.get("/api/search/{job_id}/files/{file_type}/{filename}")
async def serve_file(job_id: str, file_type: str, filename: str):
    """Serve a scraped/uploaded image or document."""
    filepath = DATA_DIR / job_id / file_type / filename
    if not filepath.exists():
        raise HTTPException(404, "File not found")
    return FileResponse(filepath)


@app.get("/api/searches")
async def list_searches():
    """List all saved searches."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    searches = []

    for job_dir in sorted(DATA_DIR.iterdir(), reverse=True):
        if not job_dir.is_dir():
            continue
        results_file = job_dir / "results.json"
        if results_file.exists():
            try:
                with open(results_file, "r") as f:
                    data = json.load(f)
                meta = data.get("metadata", {})
                profile = data.get("profile", {})
                searches.append({
                    "job_id": data.get("job_id", job_dir.name),
                    "target_name": meta.get("target_input", {}).get("full_name", "Unknown"),
                    "collected_at": meta.get("collected_at", ""),
                    "total_results": meta.get("total_results", 0),
                    "platforms_searched": meta.get("platforms_searched", []),
                    "confidence": profile.get("confidence_score", 0),
                })
            except Exception:
                pass

    return {"searches": searches[:20]}


# ─── Run ──────────────────────────────────────────────────
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
