# Deploying InterviewOS

InterviewOS has three deployable processes. Deploying only the frontend or
only the API is not enough for a working voice interview. This guide describes
the current source configuration; verify all provider and storage values in the
target services before exposing a deployment.

| Service | Platform | Repository root | Start command |
| --- | --- | --- | --- |
| Frontend | Vercel | `frontend` | Vercel runs `npm run build` |
| API | Railway | `backend` | Dockerfile default command |
| LiveKit agent worker | Railway | `backend` | `python -m app.interview.agent start` |

## Production release gate

Do not use this build with real candidate data on a public deployment yet.
The current `/admin` dashboard and sensitive session/history APIs do not
authenticate recruiters. The `require_admin` API helper is intentionally a
no-op, and session reads/token issuance and instant-session history are also
unauthenticated. Anyone who can reach the API can list recruiter records and
reports. Report share URLs are bearer links without expiry or revocation, and
scheduled shared-report responses include candidate email.

Before production use, add identity-based protection to the dashboard and all
candidate-data API routes. A passwordless identity provider (for example,
organization SSO or an email one-time link) can protect recruiter access
without distributing a shared password; candidate invitation links can remain
passwordless. CORS and an unguessable URL are not substitutes for API
authorization.

## Before deployment

1. Push this repository to a private GitHub repository.
2. Do **not** commit `.env`. It contains private API keys.
3. Keep `.env.example` in the repository as the list of required variables.

## 1. Deploy the FastAPI API on Railway

1. In Railway, select **New Project** -> **Deploy from GitHub repo**.
2. Select this repository.
3. Open the service settings and set **Root Directory** to `backend`.
4. Railway detects `backend/Dockerfile`. Do not add a custom build command.
5. The default start command is already defined by the Dockerfile:

   ```text
   uvicorn app.main:app --host 0.0.0.0 --port $PORT
   ```

6. Add a public Railway domain and copy its HTTPS URL. It is the API URL used
   by the frontend.

For the **API service**, add the following Railway variables using their real
values only in Railway, never in Git:

```text
LIVEKIT_URL
LIVEKIT_API_KEY
LIVEKIT_API_SECRET
LIVEKIT_AGENT_NAME
DATABASE_PATH=/data/interviewos.db
```

Attach a Railway Volume to the API service at `/data`, or configure Supabase
with both `SUPABASE_URL` and `SUPABASE_SECRET_KEY`. Without persistent storage,
SQLite data can disappear when Railway replaces the container. Do not deploy
the tracked local `interviewos.db`; it contains local interview records.

After the frontend is deployed, also add:

```text
DEMO_FRONTEND_ORIGIN=https://YOUR-VERCEL-DOMAIN
```

## 2. Deploy the LiveKit worker on Railway

Create a **second Railway service** from the same GitHub repository.

1. Set **Root Directory** to `backend`.
2. Railway uses the same Dockerfile and dependencies.
3. Override the service **Start Command** with:

   ```text
   python -m app.interview.agent start
   ```

4. Add the worker's LiveKit credentials and worker-specific variables below.
   The worker must use the same `LIVEKIT_AGENT_NAME` value as the API service.

   ```text
   LIVEKIT_URL=...
   LIVEKIT_API_KEY=...
   LIVEKIT_API_SECRET=...
   LIVEKIT_AGENT_NAME=...
   INTERVIEW_API_URL=https://YOUR-RAILWAY-API-DOMAIN
   GROQ_API_KEY=...
   INTERVIEW_TTS_PROVIDER=cartesia
   CARTESIA_API_KEY=...
   CARTESIA_VOICE_ID=...
   CARTESIA_TTS_MODEL=sonic-3
   CARTESIA_TTS_LANGUAGE=en
   ```

   The worker uses this URL to save the final report. `localhost` only works
   when both the API and worker run on the same machine.
5. Do not create a public domain for this worker. It connects outward to
   LiveKit and must remain running.

The worker log must show registration under the configured agent name and, when
its first interview job starts, Cartesia selection:

```text
registered worker
[VOICE] Using Cartesia TTS (model=sonic-3, cloned voice configured)
```

## 3. Deploy the frontend on Vercel

1. In Vercel, import the same GitHub repository.
2. Set **Root Directory** to `frontend`.
3. Framework preset: **Vite**.
4. Add this environment variable before deploying:

   ```text
   VITE_API_URL=https://YOUR-RAILWAY-API-DOMAIN
   ```

5. Deploy and copy the Vercel domain.
6. Return to the Railway API service and set `DEMO_FRONTEND_ORIGIN` to that
   exact Vercel domain, then redeploy the API.

`VITE_API_URL` is compiled into the frontend build. If the API URL changes,
update that value and redeploy the Vercel frontend.

## Validation

1. Open the Vercel domain.
2. Create an interview screening.
3. Railway API logs should show a successful request to
   `POST /api/interview/session`.
4. Railway worker logs should show `received job request` and then
   `registered worker` on startup.
5. Complete one short interview and open its report.

## Storage behavior

The current API persists scheduled interviews, instant screening sessions, and
reports to SQLite by default. Set `DATABASE_PATH` to a mounted persistent
volume such as `/data/interviewos.db`, or configure Supabase by setting both
`SUPABASE_URL` and `SUPABASE_SECRET_KEY`. The worker saves reports through the
API's `INTERVIEW_API_URL`; the API and worker do not use separate databases.

## Release validation

Before deploying, confirm that local candidate data is excluded from the Git
commit, the frontend build succeeds, the API and worker share the same
`LIVEKIT_AGENT_NAME`, and the Cartesia credentials are set on the worker only.
After recruiter authentication is implemented, verify public candidate invite
links still work, recruiter history requires sign-in, and share links expose
only the intended report fields.
