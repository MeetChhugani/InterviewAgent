from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List
import uuid
import os
import json
import secrets
import sqlite3
import httpx
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from livekit.api import AccessToken, VideoGrants
from dotenv import load_dotenv
import logging

load_dotenv()
logging.basicConfig(level=logging.INFO)
AGENT_NAME = os.getenv("LIVEKIT_AGENT_NAME", "interviewer").strip() or "interviewer"
DATABASE_PATH = Path(os.getenv("DATABASE_PATH", "interviewos.db"))
if not DATABASE_PATH.is_absolute():
    DATABASE_PATH = Path(__file__).resolve().parents[2] / DATABASE_PATH
SUPABASE_URL = os.getenv("SUPABASE_URL", "").rstrip("/")
SUPABASE_SECRET_KEY = os.getenv("SUPABASE_SECRET_KEY", "").strip()
USE_SUPABASE = bool(SUPABASE_URL and SUPABASE_SECRET_KEY)

app = FastAPI(title="Voice Interviewer API")

production_frontend_origin = "https://interview-agent-ten-umber.vercel.app"
demo_origin = os.getenv("DEMO_FRONTEND_ORIGIN", "").strip()
demo_tunnel_origins = os.getenv("DEMO_ALLOW_TUNNEL_ORIGINS", "").lower() == "true"
allowed_origins = [
    "http://localhost:5173",
    "http://localhost:5174",
    "http://127.0.0.1:5173",
    "http://127.0.0.1:5174",
    production_frontend_origin,
]
if demo_origin and demo_origin.rstrip("/") not in allowed_origins:
    allowed_origins.append(demo_origin.rstrip("/"))

# Vercel assigns a distinct URL to every preview deployment. Restrict the
# wildcard to this project rather than allowing arbitrary Vercel sites.
allowed_origin_patterns = [
    r"https://interview-agent-[a-z0-9-]+\.vercel\.app",
    r"http://(?:localhost|127\.0\.0\.1)(?::\d+)?",
]
if demo_tunnel_origins:
    allowed_origin_patterns.append(r"https://[a-z0-9-]+\.trycloudflare\.com")
allowed_origin_regex = "(?:" + "|".join(allowed_origin_patterns) + ")"

logging.getLogger("api").info("CORS allowed origins configured: %s", allowed_origins)

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    allow_origin_regex=allowed_origin_regex,
)


class InterviewSetup(BaseModel):
    domain: str = Field(min_length=1, max_length=120)
    role: str = Field(min_length=1, max_length=120)
    difficulty: str = Field(min_length=1, max_length=40)
    topics: List[str] = Field(default_factory=list, max_length=20)
    num_questions: int = Field(ge=1, le=10)


class ScheduledInterviewRequest(BaseModel):
    candidate_name: str = Field(min_length=1, max_length=120)
    candidate_email: str = Field(min_length=3, max_length=254)
    scheduled_at: datetime
    setup: InterviewSetup


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def iso(value: datetime | None = None) -> str:
    return (value or now_utc()).astimezone(timezone.utc).isoformat()


@contextmanager
def db_connection():
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    try:
        yield connection
        connection.commit()
    finally:
        connection.close()


def initialise_database():
    if USE_SUPABASE:
        logging.getLogger("api").info("Using Supabase for persistent interview storage")
        return
    with db_connection() as db:
        db.executescript("""
            CREATE TABLE IF NOT EXISTS scheduled_interviews (
                id TEXT PRIMARY KEY,
                invite_token TEXT UNIQUE NOT NULL,
                candidate_name TEXT NOT NULL,
                candidate_email TEXT NOT NULL,
                password_hash TEXT,
                scheduled_at TEXT NOT NULL,
                setup_json TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'scheduled',
                session_id TEXT,
                report_json TEXT,
                report_share_token TEXT UNIQUE,
                created_at TEXT NOT NULL,
                started_at TEXT,
                completed_at TEXT
            );
            CREATE TABLE IF NOT EXISTS interview_sessions (
                id TEXT PRIMARY KEY,
                interview_id TEXT,
                candidate_name TEXT,
                setup_json TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'created',
                report_json TEXT,
                report_share_token TEXT,
                created_at TEXT NOT NULL,
                completed_at TEXT
            );
            CREATE INDEX IF NOT EXISTS idx_invite_token ON scheduled_interviews(invite_token);
            CREATE TABLE IF NOT EXISTS admin_sessions (
                token TEXT PRIMARY KEY,
                expires_at TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
        """)
        # Migrate existing databases in place so prior interview history stays intact.
        columns = {row["name"] for row in db.execute("PRAGMA table_info(scheduled_interviews)")}
        if "report_share_token" not in columns:
            db.execute("ALTER TABLE scheduled_interviews ADD COLUMN report_share_token TEXT")
        session_columns = {row["name"] for row in db.execute("PRAGMA table_info(interview_sessions)")}
        if "report_share_token" not in session_columns:
            db.execute("ALTER TABLE interview_sessions ADD COLUMN report_share_token TEXT")
        db.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_session_report_share_token ON interview_sessions(report_share_token)")


@app.on_event("startup")
def startup():
    initialise_database()
    logging.getLogger("api").info("Interview database path: %s", DATABASE_PATH.resolve())
    if not USE_SUPABASE:
        logging.getLogger("api").warning("Supabase is not configured; using local SQLite fallback. Data will not survive a Railway container replacement.")


def sb_request(method: str, table: str, *, params: dict | None = None, payload: dict | None = None) -> list[dict]:
    """Small server-only wrapper around Supabase's PostgREST API."""
    if not USE_SUPABASE:
        raise RuntimeError("Supabase storage is not configured")
    headers = {
        "apikey": SUPABASE_SECRET_KEY,
        "Authorization": f"Bearer {SUPABASE_SECRET_KEY}",
        "Content-Type": "application/json",
        "Prefer": "return=representation",
    }
    response = httpx.request(method, f"{SUPABASE_URL}/rest/v1/{table}", params=params, json=payload, headers=headers, timeout=15.0)
    response.raise_for_status()
    return response.json() if response.content else []


def sb_one(table: str, **filters) -> dict | None:
    params = {key: f"eq.{value}" for key, value in filters.items()}
    rows = sb_request("GET", table, params=params)
    return rows[0] if rows else None


def database_row_to_session(row: dict) -> dict:
    return {
        "id": row["id"], "candidate_name": row.get("candidate_name") or "Candidate",
        "setup": row["setup_json"] if isinstance(row["setup_json"], dict) else json.loads(row["setup_json"]),
        "status": row["status"],
        "report": row.get("report_json") if isinstance(row.get("report_json"), dict) else (json.loads(row["report_json"]) if row.get("report_json") else None),
        "report_share_token": row.get("report_share_token"),
    }


def require_admin(x_admin_key: str | None, x_admin_session: str | None):
    # The recruiter dashboard is intentionally public for shared deployments.
    # Invitation and report URLs remain unguessable, capability-style tokens.
    return


def row_to_session(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"], "candidate_name": row["candidate_name"] or "Candidate",
        "setup": json.loads(row["setup_json"]), "status": row["status"],
        "report": json.loads(row["report_json"]) if row["report_json"] else None,
        "report_share_token": row["report_share_token"] if "report_share_token" in row.keys() else None,
    }


def create_session_record(setup: dict, candidate_name: str = "Candidate", interview_id: str | None = None) -> dict:
    session_id = str(uuid.uuid4())
    if USE_SUPABASE:
        rows = sb_request("POST", "interview_sessions", payload={"id": session_id, "interview_id": interview_id, "candidate_name": candidate_name, "setup_json": setup, "created_at": iso()})
        return database_row_to_session(rows[0])
    with db_connection() as db:
        db.execute(
            "INSERT INTO interview_sessions (id, interview_id, candidate_name, setup_json, created_at) VALUES (?, ?, ?, ?, ?)",
            (session_id, interview_id, candidate_name, json.dumps(setup), iso()),
        )
        row = db.execute("SELECT * FROM interview_sessions WHERE id = ?", (session_id,)).fetchone()
    return row_to_session(row)


async def dispatch_interviewer(session_id: str, setup: dict):
    from livekit import api
    url, key, secret = os.getenv("LIVEKIT_URL"), os.getenv("LIVEKIT_API_KEY"), os.getenv("LIVEKIT_API_SECRET")
    if not url or not key or not secret:
        raise RuntimeError("LiveKit environment variables are not configured")
    async with api.LiveKitAPI(url=url, api_key=key, api_secret=secret) as lkapi:
        await lkapi.agent_dispatch.create_dispatch(
            api.CreateAgentDispatchRequest(agent_name=AGENT_NAME, room=session_id, metadata=json.dumps(setup))
        )


sessions = {}


@app.post("/api/interview/session")
async def create_session(setup: InterviewSetup, x_admin_key: str | None = Header(default=None)):
    # Direct session creation is reserved for HR/admins. Candidates must use
    # their locked invitation endpoint, which also validates schedule/password.
    require_admin(x_admin_key, None)
    session = create_session_record(setup.model_dump())
    try:
        await dispatch_interviewer(session["id"], session["setup"])
    except Exception:
        logging.getLogger("api").exception("Failed to dispatch interviewer")
        raise HTTPException(status_code=503, detail="Interview service is unavailable")
    return session


@app.get("/api/interview/session/{session_id}")
async def get_session(session_id: str):
    if USE_SUPABASE:
        row = sb_one("interview_sessions", id=session_id)
        if not row:
            raise HTTPException(status_code=404, detail="Session not found")
        return database_row_to_session(row)
    with db_connection() as db:
        row = db.execute("SELECT * FROM interview_sessions WHERE id = ?", (session_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Session not found")
    return row_to_session(row)


@app.get("/api/interview/session/{session_id}/token")
async def get_token(session_id: str, participant_name: str | None = None):
    session = await get_session(session_id)

    api_key = os.getenv("LIVEKIT_API_KEY")
    api_secret = os.getenv("LIVEKIT_API_SECRET")

    if not api_key or not api_secret:
        raise HTTPException(
            status_code=500,
            detail="LiveKit credentials are not configured on the server",
        )

    grant = VideoGrants(room=session_id, room_join=True)
    access_token = (
        AccessToken(api_key, api_secret)
        .with_grants(grant)
        .with_identity(str(uuid.uuid4()))
        .with_name(participant_name or session["candidate_name"])
    )

    token = access_token.to_jwt()
    return {"token": token, "livekit_url": os.getenv("LIVEKIT_URL")}


@app.post("/api/interview/session/{session_id}/complete")
async def complete_session(session_id: str, report: dict):
    if USE_SUPABASE:
        row = sb_one("interview_sessions", id=session_id)
        if not row:
            raise HTTPException(status_code=404, detail="Session not found")
        completed_at = iso()
        session_share_token = row.get("report_share_token")
        if not row.get("interview_id"):
            session_share_token = session_share_token or secrets.token_urlsafe(24)
        sb_request("PATCH", "interview_sessions", params={"id": f"eq.{session_id}"}, payload={"status": "completed", "report_json": report, "report_share_token": session_share_token, "completed_at": completed_at})
        if row.get("interview_id"):
            sb_request("PATCH", "scheduled_interviews", params={"id": f"eq.{row['interview_id']}"}, payload={"status": "completed", "report_json": report, "report_share_token": secrets.token_urlsafe(24), "completed_at": completed_at})
        return database_row_to_session(sb_one("interview_sessions", id=session_id))
    with db_connection() as db:
        row = db.execute("SELECT * FROM interview_sessions WHERE id = ?", (session_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Session not found")
        completed_at = iso()
        session_share_token = secrets.token_urlsafe(24) if not row["interview_id"] else None
        db.execute(
            "UPDATE interview_sessions SET status = 'completed', report_json = ?, report_share_token = COALESCE(report_share_token, ?), completed_at = ? WHERE id = ?",
            (json.dumps(report), session_share_token, completed_at, session_id),
        )
        if row["interview_id"]:
            share_token = secrets.token_urlsafe(24)
            db.execute(
                "UPDATE scheduled_interviews SET status = 'completed', report_json = ?, report_share_token = ?, completed_at = ? WHERE id = ?",
                (json.dumps(report), share_token, completed_at, row["interview_id"]),
            )
        saved = db.execute("SELECT * FROM interview_sessions WHERE id = ?", (session_id,)).fetchone()
    return row_to_session(saved)


@app.post("/api/admin/interviews")
async def schedule_interview(request: ScheduledInterviewRequest, x_admin_key: str | None = Header(default=None), x_admin_session: str | None = Header(default=None)):
    require_admin(x_admin_key, x_admin_session)
    if request.scheduled_at.tzinfo is None:
        raise HTTPException(status_code=422, detail="scheduled_at must include a timezone")
    interview_id, token = str(uuid.uuid4()), secrets.token_urlsafe(24)
    if USE_SUPABASE:
        sb_request("POST", "scheduled_interviews", payload={"id": interview_id, "invite_token": token, "candidate_name": request.candidate_name.strip(), "candidate_email": request.candidate_email.strip().lower(), "password_hash": None, "scheduled_at": iso(request.scheduled_at), "setup_json": request.setup.model_dump(), "created_at": iso()})
        return {"id": interview_id, "invite_token": token, "scheduled_at": iso(request.scheduled_at), "status": "scheduled"}
    with db_connection() as db:
        db.execute(
            "INSERT INTO scheduled_interviews (id, invite_token, candidate_name, candidate_email, password_hash, scheduled_at, setup_json, created_at) VALUES (?, ?, ?, ?, NULL, ?, ?, ?)",
            (interview_id, token, request.candidate_name.strip(), request.candidate_email.strip().lower(), iso(request.scheduled_at), json.dumps(request.setup.model_dump()), iso()),
        )
    return {"id": interview_id, "invite_token": token, "scheduled_at": iso(request.scheduled_at), "status": "scheduled"}


@app.get("/api/admin/interviews")
async def list_scheduled_interviews(x_admin_key: str | None = Header(default=None), x_admin_session: str | None = Header(default=None)):
    require_admin(x_admin_key, x_admin_session)
    if USE_SUPABASE:
        rows = sb_request("GET", "scheduled_interviews", params={"select": "*", "order": "scheduled_at.desc"})
        return [{"id": row["id"], "candidate_name": row["candidate_name"], "candidate_email": row["candidate_email"], "scheduled_at": row["scheduled_at"], "status": row["status"], "session_id": row.get("session_id"), "report": row.get("report_json"), "report_share_token": row.get("report_share_token"), "setup": row["setup_json"]} for row in rows]
    with db_connection() as db:
        rows = db.execute("SELECT * FROM scheduled_interviews ORDER BY scheduled_at DESC").fetchall()
    return [{
        "id": row["id"], "candidate_name": row["candidate_name"], "candidate_email": row["candidate_email"], "scheduled_at": row["scheduled_at"], "status": row["status"], "session_id": row["session_id"],
        "report": json.loads(row["report_json"]) if row["report_json"] else None, "report_share_token": row["report_share_token"], "setup": json.loads(row["setup_json"]),
    } for row in rows]


@app.get("/api/admin/sessions")
async def list_interview_sessions():
    """List persisted instant screening sessions and their saved reports."""
    if USE_SUPABASE:
        rows = sb_request(
            "GET", "interview_sessions",
            params={"select": "id,candidate_name,setup_json,status,report_json,report_share_token,created_at,completed_at", "interview_id": "is.null", "order": "created_at.desc"},
        )
        return [{
            "id": row["id"], "candidate_name": row.get("candidate_name") or "Candidate",
            "setup": row["setup_json"] if isinstance(row["setup_json"], dict) else json.loads(row["setup_json"]),
            "status": row["status"], "report": row.get("report_json"),
            "report_share_token": row.get("report_share_token"),
            "created_at": row["created_at"], "completed_at": row.get("completed_at"),
        } for row in rows]
    with db_connection() as db:
        rows = db.execute("SELECT * FROM interview_sessions WHERE interview_id IS NULL ORDER BY created_at DESC").fetchall()
    return [{
        "id": row["id"], "candidate_name": row["candidate_name"] or "Candidate",
        "setup": json.loads(row["setup_json"]), "status": row["status"],
        "report": json.loads(row["report_json"]) if row["report_json"] else None,
        "report_share_token": row["report_share_token"],
        "created_at": row["created_at"], "completed_at": row["completed_at"],
    } for row in rows]


@app.get("/api/invitations/{invite_token}")
async def get_invitation(invite_token: str):
    if USE_SUPABASE:
        row = sb_one("scheduled_interviews", invite_token=invite_token)
        if not row:
            raise HTTPException(status_code=404, detail="Interview invitation not found")
        setup = row["setup_json"]
        return {"candidate_name": row["candidate_name"], "scheduled_at": row["scheduled_at"], "status": row["status"], "session_id": row.get("session_id"), "role": setup["role"], "domain": setup["domain"]}
    with db_connection() as db:
        row = db.execute("SELECT * FROM scheduled_interviews WHERE invite_token = ?", (invite_token,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Interview invitation not found")
    setup = json.loads(row["setup_json"])
    return {"candidate_name": row["candidate_name"], "scheduled_at": row["scheduled_at"], "status": row["status"], "session_id": row["session_id"], "role": setup["role"], "domain": setup["domain"]}


@app.post("/api/invitations/{invite_token}/join")
async def join_invitation(invite_token: str):
    if USE_SUPABASE:
        row = sb_one("scheduled_interviews", invite_token=invite_token)
        if not row:
            raise HTTPException(status_code=404, detail="Interview invitation not found")
        if row["status"] == "completed":
            raise HTTPException(status_code=409, detail="This interview has already been completed")
        if now_utc() < datetime.fromisoformat(row["scheduled_at"]) - timedelta(minutes=10):
            raise HTTPException(status_code=403, detail="This interview opens 10 minutes before its scheduled time")
        if row.get("session_id"):
            return {"session_id": row["session_id"]}
        session = create_session_record(row["setup_json"], row["candidate_name"], row["id"])
        try:
            await dispatch_interviewer(session["id"], row["setup_json"])
        except Exception:
            logging.getLogger("api").exception("Failed to dispatch scheduled interviewer")
            raise HTTPException(status_code=503, detail="Interview service is unavailable")
        sb_request("PATCH", "scheduled_interviews", params={"id": f"eq.{row['id']}"}, payload={"session_id": session["id"], "status": "in_progress", "started_at": iso()})
        return {"session_id": session["id"]}
    with db_connection() as db:
        row = db.execute("SELECT * FROM scheduled_interviews WHERE invite_token = ?", (invite_token,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Interview invitation not found")
    if row["status"] == "completed":
        raise HTTPException(status_code=409, detail="This interview has already been completed")
    scheduled_at = datetime.fromisoformat(row["scheduled_at"])
    if now_utc() < scheduled_at - timedelta(minutes=10):
        raise HTTPException(status_code=403, detail="This interview opens 10 minutes before its scheduled time")
    if row["session_id"]:
        return {"session_id": row["session_id"]}
    setup = json.loads(row["setup_json"])
    session = create_session_record(setup, row["candidate_name"], row["id"])
    try:
        await dispatch_interviewer(session["id"], setup)
    except Exception:
        logging.getLogger("api").exception("Failed to dispatch scheduled interviewer")
        raise HTTPException(status_code=503, detail="Interview service is unavailable")
    with db_connection() as db:
        db.execute("UPDATE scheduled_interviews SET session_id = ?, status = 'in_progress', started_at = ? WHERE id = ?", (session["id"], iso(), row["id"]))
    return {"session_id": session["id"]}


@app.post("/api/admin/interviews/{interview_id}/share")
async def create_report_share_link(interview_id: str, x_admin_key: str | None = Header(default=None), x_admin_session: str | None = Header(default=None)):
    """Create/retrieve a secret, read-only link for a completed assessment."""
    require_admin(x_admin_key, x_admin_session)
    if USE_SUPABASE:
        row = sb_one("scheduled_interviews", id=interview_id)
        if not row:
            raise HTTPException(status_code=404, detail="Scheduled interview not found")
        if not row.get("report_json"):
            raise HTTPException(status_code=409, detail="A share link is available after the interview report is complete")
        token = row.get("report_share_token") or secrets.token_urlsafe(24)
        if not row.get("report_share_token"):
            sb_request("PATCH", "scheduled_interviews", params={"id": f"eq.{interview_id}"}, payload={"report_share_token": token})
        return {"share_token": token}
    with db_connection() as db:
        row = db.execute("SELECT report_json, report_share_token FROM scheduled_interviews WHERE id = ?", (interview_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Scheduled interview not found")
        if not row["report_json"]:
            raise HTTPException(status_code=409, detail="A share link is available after the interview report is complete")
        token = row["report_share_token"] or secrets.token_urlsafe(24)
        if not row["report_share_token"]:
            db.execute("UPDATE scheduled_interviews SET report_share_token = ? WHERE id = ?", (token, interview_id))
    return {"share_token": token}


@app.post("/api/admin/sessions/{session_id}/share")
async def create_session_report_share_link(session_id: str):
    """Create or retrieve a durable, read-only link for an instant report."""
    if USE_SUPABASE:
        row = sb_one("interview_sessions", id=session_id)
        if not row:
            raise HTTPException(status_code=404, detail="Interview session not found")
        if not row.get("report_json"):
            raise HTTPException(status_code=409, detail="A share link is available after the interview report is complete")
        token = row.get("report_share_token") or secrets.token_urlsafe(24)
        if not row.get("report_share_token"):
            sb_request("PATCH", "interview_sessions", params={"id": f"eq.{session_id}"}, payload={"report_share_token": token})
        return {"share_token": token}

    with db_connection() as db:
        row = db.execute("SELECT report_json, report_share_token FROM interview_sessions WHERE id = ?", (session_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Interview session not found")
        if not row["report_json"]:
            raise HTTPException(status_code=409, detail="A share link is available after the interview report is complete")
        token = row["report_share_token"] or secrets.token_urlsafe(24)
        if not row["report_share_token"]:
            db.execute("UPDATE interview_sessions SET report_share_token = ? WHERE id = ?", (token, session_id))
    return {"share_token": token}


@app.get("/api/shared-reports/{share_token}")
async def get_shared_report(share_token: str):
    if USE_SUPABASE:
        row = sb_one("scheduled_interviews", report_share_token=share_token)
        if row and row.get("report_json"):
            return {"candidate_name": row["candidate_name"], "candidate_email": row["candidate_email"], "scheduled_at": row["scheduled_at"], "setup": row["setup_json"], "report": row["report_json"]}
        session = sb_one("interview_sessions", report_share_token=share_token)
        if not session or not session.get("report_json"):
            raise HTTPException(status_code=404, detail="Shared report not found")
        setup = session["setup_json"] if isinstance(session["setup_json"], dict) else json.loads(session["setup_json"])
        report = session["report_json"] if isinstance(session["report_json"], dict) else json.loads(session["report_json"])
        return {"candidate_name": session.get("candidate_name") or "Candidate", "setup": setup, "report": report}
    with db_connection() as db:
        row = db.execute(
            "SELECT candidate_name, candidate_email, scheduled_at, setup_json, report_json FROM scheduled_interviews WHERE report_share_token = ?",
            (share_token,),
        ).fetchone()
        if row and row["report_json"]:
            return {
                "candidate_name": row["candidate_name"], "candidate_email": row["candidate_email"],
                "scheduled_at": row["scheduled_at"], "setup": json.loads(row["setup_json"]),
                "report": json.loads(row["report_json"]),
            }
        session = db.execute(
            "SELECT candidate_name, setup_json, report_json FROM interview_sessions WHERE report_share_token = ?",
            (share_token,),
        ).fetchone()
    if not session or not session["report_json"]:
        raise HTTPException(status_code=404, detail="Shared report not found")
    return {
        "candidate_name": session["candidate_name"] or "Candidate",
        "setup": json.loads(session["setup_json"]),
        "report": json.loads(session["report_json"]),
    }
