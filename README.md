# InterviewOS

InterviewOS is an AI-powered technical candidate-screening platform. A recruiter configures a role-specific voice assessment, the candidate completes it with an AI interviewer, and the application produces a structured screening report with scores, feedback, strengths, and areas for review.

> This project is designed for first-round screening support. Its report is decision-support information for a recruiter; it does not make an automatic hiring or rejection decision.

## Key capabilities

- Role, domain, difficulty, focus-area, and question-count configuration.
- Real-time voice interview using LiveKit.
- One question is generated at a time, so the system does not pre-generate unused questions.
- English/Hindi bilingual interview mode. A 10-question session randomly interleaves exactly 5 English and 5 Hindi (Devanagari) questions.
- Push-to-talk candidate responses and a **Repeat question** action.
- Gnani TTS/STT support for Indian-language speech and Hinglish recognition.
- Per-question evaluation plus a final candidate screening report.
- Responsive React UI with live interview states and report visualizations.

## Tech stack

| Area | Technology |
| --- | --- |
| Frontend | React, Vite, Tailwind CSS, LiveKit Components |
| Backend API | FastAPI, Uvicorn |
| Voice transport | LiveKit |
| Agent orchestration | LiveKit Agents |
| LLM / evaluation | Groq |
| Indian-language speech | Gnani Vachana (`timbre-v2.5`) |

## Prerequisites

Install these before running the project:

- Windows 10/11
- [Python 3.11](https://www.python.org/downloads/release/python-3119/)
- Node.js 20+ and npm
- A LiveKit project with a URL, API key, and API secret
- A Groq API key
- A Gnani API key for Hindi/Hinglish speech. Without it, the fallback voice is English only.

## 1. Clone and prepare the project

```powershell
git clone <YOUR_PRIVATE_REPOSITORY_URL>
cd "Agent Interview"
```

Create a Python virtual environment:

```powershell
& "C:\Users\<YOUR_WINDOWS_USER>\AppData\Local\Programs\Python\Python311\python.exe" -m venv venv
.\venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, run this once in the current terminal and try again:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

Install backend dependencies:

```powershell
.\venv\Scripts\python.exe -m pip install --upgrade pip
.\venv\Scripts\python.exe -m pip install -r .\backend\requirements.txt
```

Install frontend dependencies:

```powershell
cd frontend
npm install
cd ..
```

## 2. Configure environment variables

Copy the template file:

```powershell
Copy-Item .env.example .env
```

Open `.env` and provide real values. **Never commit this file.**

```env
LIVEKIT_URL=wss://your-project.livekit.cloud
LIVEKIT_API_KEY=your_livekit_api_key
LIVEKIT_API_SECRET=your_livekit_api_secret

GROQ_API_KEY=your_groq_api_key

# Required for clear Hindi/Hinglish speech and recognition.
GNANI_API_KEY=your_gnani_api_key

# Use your cloned Cartesia voice for interviewer speech.
INTERVIEW_TTS_PROVIDER=cartesia
CARTESIA_API_KEY=your_cartesia_api_key
CARTESIA_VOICE_ID=your_cloned_voice_id
CARTESIA_TTS_MODEL=sonic-3
CARTESIA_TTS_LANGUAGE=en

# Supported male Gnani Timbre voice.
GNANI_TTS_VOICE=Vikrant
GNANI_TTS_LANGUAGE=en-IN
# Optional JSON speaker_embedding object from Gnani's voice-clone embedding API.
GNANI_TTS_SPEAKER_EMBEDDING=

# `bilingual` mixes English and Hindi (Devanagari) questions.
INTERVIEW_LANGUAGE_MODE=bilingual
```

### Language modes

| Value | Behavior |
| --- | --- |
| `bilingual` | Random English/Hindi question order. For 10 questions: exactly 5 English + 5 Hindi. |
| `english` | English questions only. |
| `hindi` | Hindi (Devanagari) questions only. |
| `hinglish` | Roman Hindi + English questions. |

For Hindi audio, choose a supported Gnani voice and restart the agent after changing `.env`.

To use a cloned voice, generate its `speaker_embedding` from the clean voice sample with Gnani's [Voice Clone Embeddings API](https://docs.gnani.ai/api/VC/voice-clone-embeddings), then pass that JSON object as `GNANI_TTS_SPEAKER_EMBEDDING` to the LiveKit agent service. Gnani's [cloned TTS endpoint](https://docs.gnani.ai/api/VC/vc-inference) requires this embedding; the display name in the Voice Cloning dashboard alone is not enough. When the setting is present, the agent sends questions through Gnani's `vachana-vc-v1` synthesis endpoint using the clone. Keep the embedding private, like an API credential.

The LiveKit agent uses the configured Cartesia clone for spoken interview questions when `INTERVIEW_TTS_PROVIDER=cartesia`, `CARTESIA_API_KEY`, and `CARTESIA_VOICE_ID` are set in the agent worker environment. This project is configured locally for the Cartesia voice ID supplied by the project owner. Cartesia provides speech output; Groq STT remains selected unless Gnani STT is configured. The worker uses Cartesia's `sonic-3` model and English output by default. If Cartesia is unavailable or its credentials are missing, the worker logs the reason and falls back to LiveKit Inference. Keep the API key private.

## 3. Run the application

Open **three PowerShell terminals**. Keep all three running while testing.

### Terminal 1 — FastAPI backend

```powershell
cd "C:\path\to\Agent Interview"
.\venv\Scripts\Activate.ps1
cd backend
python -m uvicorn app.main:app --reload
```

FastAPI starts at `http://localhost:8000`.

### Terminal 2 — LiveKit AI interviewer agent

```powershell
cd "C:\path\to\Agent Interview"
.\venv\Scripts\Activate.ps1
cd backend
python -m app.interview.agent start
```

Confirm this log appears before beginning an interview:

```text
[VOICE] Using Cartesia TTS (model=sonic-3, cloned voice configured)
```

If it logs that Cartesia is not configured or falls back to LiveKit Inference, check that `CARTESIA_API_KEY` and `CARTESIA_VOICE_ID` are present in the root `.env` file and restart the agent worker. Start a new interview after restarting; provider configuration is selected when the worker starts.

### Terminal 3 — React frontend

```powershell
cd "C:\path\to\Agent Interview\frontend"
npm run dev
```

Open the URL printed by Vite (normally `http://localhost:5173` or `http://localhost:5174`).

## 4. Use the application

1. Open the frontend URL.
2. Configure the screening domain, target role, difficulty, focus areas, and question count.
3. Select **Create AI screening**.
4. Allow microphone access in the browser.
5. Listen to each question and select **Start Answering**.
6. Select **Stop Answering** after speaking. The agent transcribes, evaluates, and asks the next question.
7. Select **Repeat question** if the candidate needs to hear the current question again.
8. When all questions are complete, generate and review the **Candidate Screening Report**.

## Share a temporary team demo (free)

For a review/demo before production hosting, use two Cloudflare Quick Tunnels. The application continues to run on the host laptop, while reviewers receive public browser URLs. Keep all processes open for the duration of the demo.

1. Install [cloudflared](https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/downloads/) on the host laptop.
2. Start the FastAPI API with temporary demo-origin support enabled:

```powershell
$env:DEMO_ALLOW_TUNNEL_ORIGINS="true"
python -m uvicorn app.main:app --reload
```

3. Start the LiveKit agent as described above.
4. In a fourth terminal, expose the API:

```powershell
cloudflared tunnel --url http://localhost:8000
```

Copy the generated `https://...trycloudflare.com` API URL. Add it to the frontend launch command below as `VITE_API_URL`.

5. In a fifth terminal, start the frontend with the public API URL:

```powershell
$env:VITE_API_URL="https://YOUR-API-URL.trycloudflare.com"
npm run dev -- --host 0.0.0.0
```

6. Expose Vite from a sixth terminal:

```powershell
cloudflared tunnel --url http://localhost:5173
```

Share the generated frontend `https://...trycloudflare.com` URL with the team.

Quick Tunnel links are temporary and change when the tunnel closes. This is suitable for demos only, not persistent production hosting.

## Validation commands

## Admin dashboard and scheduled candidate links

The recruiter dashboard is available at `/admin` and does not require an
account. Anyone who can reach the site can schedule interviews and view
candidate records and reports. Candidate invitations use unique links without
an additional password. Instant screenings and their saved reports also appear
in the dashboard. Admins can expand complete reports and create read-only share
links for both scheduled interviews and instant screenings.

The API stores local data in `interviewos.db` at the project root by default,
independent of the directory used to launch the API. Interview history,
completed reports, and report-share tokens remain in this database across local
API restarts. Set `DATABASE_PATH` to change the location. For production, use
Supabase or a persistent SQLite volume; a container's local filesystem may be
replaced during redeployment.

Candidate URLs open ten minutes before the scheduled time. A candidate can
reuse their link while the interview is in progress, but cannot start a second
interview after their report is complete.

For Railway, add a persistent Volume to the **API service** and set
`DATABASE_PATH=/data/interviewos.db`. Without a volume, SQLite data is removed
when Railway replaces the API container.

### Supabase database (recommended for production)

Create a Supabase project, then run [schema.sql](backend/supabase/schema.sql)
in **SQL Editor**. Re-run it after updates so existing databases receive new
columns such as instant-report share tokens. Add `SUPABASE_URL` and `SUPABASE_SECRET_KEY` only to the
Railway **InterviewAgent** API service. Do not put the secret key in Vercel or
the frontend. The secret key is a server credential that bypasses Row Level
Security; it must remain on a server you control. Once these values are set,
the API automatically uses Supabase instead of SQLite.

Keep the API and database access restricted to the services that need them.

Run these before sharing changes:

```powershell
# From the project root
.\venv\Scripts\python.exe -m py_compile .\backend\app\main.py .\backend\app\interview\agent.py

# From the frontend folder
cd frontend
npm run build
```

## Troubleshooting

### `Unable to create process` / broken virtual environment

Delete only the `venv` folder, then recreate it using Python 3.11:

```powershell
cd "C:\path\to\Agent Interview"
Remove-Item -Recurse -Force .\venv
& "C:\Users\<YOUR_WINDOWS_USER>\AppData\Local\Programs\Python\Python311\python.exe" -m venv venv
.\venv\Scripts\python.exe -m pip install -r .\backend\requirements.txt
```

### Interviewer voice is unclear or no voice plays

- Ensure the agent terminal shows `[VOICE] Using Cartesia TTS (model=sonic-3, cloned voice configured)`.
- Verify `INTERVIEW_TTS_PROVIDER=cartesia`, `CARTESIA_API_KEY`, and `CARTESIA_VOICE_ID` are set in the LiveKit worker environment. Never print or commit the API key.
- Stop the agent with `Ctrl + C`, then start it again after changing `.env`.
- Start a **new** screening session after restarting the agent.

### The UI stays on “Connecting to secure screening”

- Confirm Terminal 1 is running and `http://localhost:8000/docs` opens.
- Confirm Terminal 2 is running and has connected to LiveKit.
- Create a new session after restarting either the API or agent.

### A screening is missing from the dashboard

The recruiter dashboard lists scheduled invitations and instant screenings
separately. Check that the API is using the same project-root `interviewos.db`
or Supabase configuration that was used to create the screening.

## Safe GitHub sharing

Before pushing, verify no keys are staged:

```powershell
git status
git add .
git status
```

The included `.gitignore` excludes `.env`, `venv`, Node dependencies, build output, and logs. Commit only `.env.example`, never `.env`.

To create a private GitHub repository:

1. On GitHub, select **New repository**.
2. Choose a repository name, for example `interviewos`.
3. Select **Private**.
4. Do not add GitHub’s generated README because this project already has one.
5. Add your company reviewer as a collaborator with the least access they need.
6. Initialize and push from the project root:

```powershell
git init
git add .
git commit -m "Initial InterviewOS project"
git branch -M main
git remote add origin <YOUR_PRIVATE_REPOSITORY_URL>
git push -u origin main
```

## Important project constraints

- Do not commit API keys, `.env`, access tokens, audio recordings, or candidate data.
- Do not expose the LiveKit API secret to the frontend.
- The frontend uses the existing FastAPI API contracts and LiveKit token flow.
- The agent creates questions one at a time and uses the configured actual question count.
