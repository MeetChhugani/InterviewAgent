# InterviewOS

**INTELLIGENT INTERVIEW & CANDIDATE SCREENING**  
**FUNCTIONAL REQUIREMENTS SPECIFICATION**

**Purpose**  
Company-ready requirements for the implemented candidate screening and interview platform.

![InterviewOS workflow overview](frs_render/cover-workflow.png)

**Workflow:** Instant setup or recruiter invitation → candidate joins a LiveKit room → the interviewer asks questions sequentially → the candidate answers by voice and may repeat a question → each answer is transcribed and evaluated → a saved report is reviewed or shared by the recruiter.

**Scope:** Role configuration, instant and scheduled interviews, voice interaction, assessment reports, recruiter history, and read-only report sharing.

**Version 1.0 · 2 December 2026 · Prepared by [name] · Draft for company review**

**Implementation boundaries:** The report is decision support; the recruiter makes the final hiring decision. The current recruiter dashboard has no login, and candidate invitation/report-sharing links are token based.

**Document at a glance**

| 6 functional modules | 21 functional requirements | 7 UI screens | 5 use cases |
| --- | --- | --- | --- |

**Platform capabilities**

| Configure | Candidate experience | Recruiter review |
| --- | --- | --- |
| Role, domain, difficulty, focus areas, and question count. | Live voice room, sequential questions, push-to-talk answers, and question replay. | Saved scores and feedback, history, and optional read-only report links. |

---

## Contents

| Section | What it covers |
| --- | --- |
| 1. DOCUMENT CONTROL | Version, ownership, status, and evidence basis. |
| 2. INTRODUCTION | Purpose, scope, audience, and terminology. |
| 3. OVERALL SYSTEM DESCRIPTION | Users, operating context, capabilities, dependencies, and constraints. |
| 4. SYSTEM ARCHITECTURE OVERVIEW | Frontend, API, agent, integrations, storage, and data flow. |
| 5. FUNCTIONAL REQUIREMENTS | Detailed modules and uniquely identified, testable requirements. |
| 6. USER INTERFACE SPECIFICATIONS | Screens, routes, controls, states, and expected outcomes. |
| 7. USE CASE SPECIFICATIONS | Primary and alternate user/system flows. |
| 8. NON-FUNCTIONAL REQUIREMENTS | Performance, security, reliability, usability, and quality limits. |
| 9. DATA REQUIREMENTS | Inputs, outputs, entities, validation, and retention. |
| 10. EXTERNAL INTERFACE REQUIREMENTS | API, realtime, provider, and storage boundaries. |
| 11. BUSINESS RULES AND VALIDATION | Scheduling, question, scoring, sharing, and input rules. |
| 12. ERROR HANDLING AND EXCEPTION MANAGEMENT | Observed failures and supported recovery behavior. |
| 13. REQUIREMENTS TRACEABILITY MATRIX | Links requirements to screens, use cases, and status. |
| 14. TESTING AND ACCEPTANCE CRITERIA | Functional, UI, integration, security, and end-to-end checks. |
| 15. SYSTEM LIMITATIONS AND FUTURE ENHANCEMENTS | Current gaps and clearly marked future proposals. |
| 16. APPENDICES | Glossary, APIs, database notes, and evidence boundaries. |

---

## 1. DOCUMENT CONTROL
| Field | Value |
| --- | --- |
| Document Title | InterviewOS Functional Requirements Specification |
| Project Name | InterviewOS |
| Document Type | Functional Requirements Specification (FRS) |
| Document Version | 1.0 |
| Prepared By | [name] |
| Date | 2 December 2026 |
| Document Status | Company review edition; source behavior verified |
| Evidence Basis | Current frontend and backend source, UI routes/components, README.md, DEPLOYMENT.md, and database schema. Source code is authoritative where prose differs; unknowns are not assumed. |



---

## 2. INTRODUCTION

### 2.1 Purpose of the Document

This FRS defines the verified behavior, interfaces, data, rules, and acceptance conditions for the current InterviewOS implementation. It supports company implementation review, QA planning, and stakeholder assessment.

### 2.2 Project Overview

InterviewOS is a voice-based candidate screening application. A recruiter can create a scheduled candidate invitation, or a user can start an instant screening. A LiveKit-connected AI interviewer asks role-specific questions, evaluates spoken answers, and stores a structured report for review and optional read-only sharing.

### 2.3 Project Objectives

The implemented product objectives are to configure role and focus-area screening, conduct a sequential voice interview, record per-question assessment results, generate a final screening report, retain interview history, and provide invitation and report links. The report supports recruiter review and does not itself make a final employment decision.

### 2.4 Scope of the System

In scope: setup, scheduling, invitation access, live voice interview, speech transcription and synthesis, question evaluation, report generation, persistence to SQLite or Supabase, recruiter history, report detail, and bearer-link report sharing. Out of scope: applicant tracking, résumé ingestion, calendar/email delivery, identity verification, organization tenancy, authenticated admin accounts, candidate ranking across a population, and a final hiring decision. These out-of-scope items are not represented as implemented features.

### 2.5 Intended Audience

Recruiters and hiring teams using the browser interface; candidates completing an interview; developers maintaining frontend, API, agent, and persistence services; QA engineers deriving tests; and project evaluators reviewing system behavior and constraints.

### 2.6 Definitions, Acronyms, and Abbreviations

FRS: Functional Requirements Specification. API: Application Programming Interface. RTC: Real-Time Communication. STT: Speech-to-Text. TTS: Text-to-Speech. LLM: Large Language Model. JWT: JSON Web Token. Bearer link: a URL whose unguessable token grants access to its associated resource. RLS: Row-Level Security.

---

## 3. OVERALL SYSTEM DESCRIPTION

### 3.1 Product Perspective

InterviewOS is a browser application backed by a FastAPI service and a LiveKit Agents worker. The browser handles setup, recruiter administration, interview controls, and report screens. LiveKit provides the real-time room; the agent generates questions, handles speech, evaluates answers, and submits reports to the API. Data is stored in SQLite by default or Supabase when both required server settings are configured.

### 3.2 Product Functions

The system accepts role, domain, difficulty, focus areas, and question count; supports instant session creation and scheduled invitations; validates invitation timing; joins the candidate to a real-time interview; creates questions one at a time; accepts push-to-talk spoken responses; supports question replay; evaluates responses; derives scores and a recommendation; persists reports; and exposes recruiter history and token-based report sharing.

### 3.3 User Classes and Characteristics

Recruiter/admin: uses the public recruiter dashboard to schedule candidates and inspect records. Candidate: uses a direct session or unique invitation URL, browser microphone, and interview controls. Shared-report recipient: views a read-only assessment through a bearer URL. Operator/developer: configures API keys, database, frontend/API origins, LiveKit, and speech services; this is an operational role rather than an in-product account.

### 3.4 User Roles and Permissions

There are no authenticated application roles or login checks in the current implementation. The `/admin` dashboard and its main API listing/scheduling endpoints are unauthenticated. Candidates access invitation data and join through a unique invitation token; direct instant-screening creation is also accessible from the public home screen. Anyone holding a report share token can view that report. Treat these as access patterns, not identity-based permissions.

### 3.5 Operating Environment

Browser-based React application (Vite development server or static Vercel deployment); Python FastAPI/Uvicorn API; separate LiveKit Agents worker process; LiveKit Cloud room and credentials; and SQLite local database or configured Supabase Postgres. Local development is documented for Windows 10/11, Python 3.11, and Node.js 20+; browser microphone permission and network connectivity are required for voice interviews.

### 3.6 Technology Stack

Verified from package and source configuration: React, Vite, Tailwind CSS, React Router, LiveKit Components and client SDK; FastAPI, Pydantic, Uvicorn, Python; LiveKit Agents; Groq LLM and transcription integrations; configurable speech synthesis providers; SQLite; optional Supabase Postgres over PostgREST. Deployment notes describe Vercel frontend and Railway API/agent, but the active deployment state is not verifiable from repository files.

### 3.7 System Dependencies

The API needs LiveKit URL/API key/API secret to create participant tokens and dispatch an agent. The worker needs GROQ_API_KEY for question generation, answer evaluation, and narrative reporting. Speech synthesis depends on the configured provider and credentials; each optional provider requires its corresponding server-side settings. Supabase is selected only when both SUPABASE_URL and SUPABASE_SECRET_KEY are set; otherwise SQLite is used. Browser microphone permission and the external RTC/API network are required for voice sessions.

### 3.8 Assumptions and Constraints

Question count is constrained by API validation to 1–10; the home UI offers 3, 5, 7, or 10 and defaults to 5. Interview questions are English-only in the current agent source despite older README language-mode instructions. The home page allows direct screening, while recruiter scheduling generates invitation links. A candidate link opens 10 minutes before schedule and completed interviews cannot be started again. SQLite persists across API restarts on a stable filesystem; ephemeral host replacement may erase it. No admin authentication, invitation revocation, share expiry, or account-level data boundary is implemented.

---

## 4. SYSTEM ARCHITECTURE OVERVIEW

![InterviewOS runtime architecture](frs_render/architecture-final.png)

**Figure 1. Runtime architecture.**

The browser uses FastAPI for session and report operations and LiveKit for realtime media and agent messages. The worker uses Groq; completed data is stored in SQLite or optional Supabase.

### 4.1 High-Level Architecture

The application uses a browser-to-API control plane and a browser-to-LiveKit media/data plane. The API creates session records, issues room JWTs, dispatches the named agent, and stores reports. The worker joins the LiveKit room, communicates with the candidate through room media and reliable data messages, and writes the completed report back through the API.

### 4.2 Frontend Architecture

The React Router application maps `/` to InterviewSetup, `/admin` to AdminDashboard, `/invite/:token` to CandidateInvite, `/room` to InterviewRoom, `/report` to InterviewReport, `/shared-report/:token` to SharedReport, and `/private` to PrivateAccess. A shared API client sends requests to the configured API base URL. The interview room uses LiveKit React components and a UI state machine for speaking, answer readiness, recording, processing, and report generation.

### 4.3 Backend Architecture

FastAPI defines Pydantic request models, session lifecycle routes, invitation routes, recruiter history and scheduling routes, share-link routes, and report retrieval. `backend/app/interview/agent.py` runs a separate LiveKit Agents worker. It requests structured JSON from Groq, handles speech through configured plugins, evaluates each response, calculates report scores and recommendation locally, then calls the completion API. The API also creates participant JWTs and dispatches the agent to the room.

### 4.4 Database Architecture

Two primary entities are persisted: scheduled_interviews and interview_sessions. A scheduled interview may reference one interview session; the session optionally references its scheduled parent. Both records hold serialized setup and report JSON; scheduled rows also hold candidate name/email and invitation token. A legacy `password_hash` column and `admin_sessions` table remain in schema but current routes do not use them for access control. SQLite initialization performs an in-place migration to add report-share-token columns. Supabase schema uses UUIDs, JSONB, foreign key, indexes, and enabled RLS; server access uses the secret key.

### 4.5 External Integrations

LiveKit Cloud supplies realtime media transport, room access tokens, and agent dispatch. Groq supplies LLM-based question generation, per-answer evaluation, report narrative, and the configured transcription path. The worker includes selectable speech synthesis integrations; the selected provider and credentials determine the active TTS path. Supabase is optional persistent storage through PostgREST. Provider availability and account configuration are external dependencies. The FRS does not assume a provider is active solely because its integration code exists.

### 4.6 Data Flow Overview

The diagram in Section 7 shows the user-facing workflow. The architecture diagram below summarizes the service boundaries and verified data paths.

Recruiter or candidate submits configuration to FastAPI; FastAPI persists an interview session and dispatches an agent. For a scheduled invitation, the candidate link is checked against the invitation token and schedule before a session is created or reused. The browser requests a LiveKit JWT and connects to the room. Candidate readiness and interview state use reliable LiveKit data messages; audio travels through the room. The worker generates each question, transcribes/evaluates spoken answers, builds the report, and POSTs it to the completion endpoint. The API persists report JSON and returns history/share-link data on later requests.

---

## 5. FUNCTIONAL REQUIREMENTS

### 5.1 Screening Configuration and Instant Session

Module Description: Configure an on-demand screening and create the session that starts the interview.

Module Objective: Let a user tailor a voice screening to a role without recruiter scheduling.

Actors/User Roles: User/candidate; recruiter may also launch.

Preconditions: Home route is available and API is reachable.

Trigger: Submit screening configuration.

Input Requirements: See listed fields and the related requirements below.

Processing Logic: Validate required role/domain and API ranges; save a session; dispatch the agent; return session ID; navigate to room.

Output Requirements: Session record and interview room.

UI Components and Interactions: Domain and role text fields; difficulty chips; topic pills/input; question-count chips; live summary; Create AI screening button; recruiter portal link.

Validation Rules: Domain/role required in UI; API domain/role 1-120 chars, difficulty 1-40 chars, topics at most 20, questions 1-10.

Exception and Error Handling: Display generic service failure; API returns 503 when LiveKit dispatch fails; persisted session may exist after dispatch failure.

Postconditions: Session exists and browser navigates to room when creation succeeds.

#### Functional Requirement Specifications
| Field | Description |
| --- | --- |
| Requirement ID | FR-001 |
| Requirement Name | Configure instant screening |
| Description | The setup screen SHALL collect domain, role, difficulty, optional focus areas, and question count and submit a session request. |
| Actor | User |
| Input | Domain, role, difficulty, topics, question count |
| Processing | Validate and POST `/api/interview/session`; API stores session and dispatches interviewer. |
| Output | Session ID; navigate to `/room?session_id=...`. |
| Priority | High |
| Acceptance Criteria | Given valid fields and available services, a session is created and the room route opens. |


| Field | Description |
| --- | --- |
| Requirement ID | FR-002 |
| Requirement Name | Validate setup limits |
| Description | The API SHALL enforce configured string and list limits for screening input. |
| Actor | API |
| Input | InterviewSetup JSON |
| Processing | Pydantic validates domain/role 1-120, difficulty 1-40, topics <=20, question count 1-10. |
| Output | Valid request proceeds; invalid request returns 422. |
| Priority | High |
| Acceptance Criteria | Boundary-valid inputs pass and out-of-range inputs are rejected with 422. |


| Field | Description |
| --- | --- |
| Requirement ID | FR-003 |
| Requirement Name | Add and remove focus areas |
| Description | The setup UI SHALL add a non-empty topic on Enter, avoid duplicates, and allow a topic pill to be removed. |
| Actor | User |
| Input | Topic text or remove action |
| Processing | Update local topic array. |
| Output | Selected topics appear in payload and summary count. |
| Priority | Medium |
| Acceptance Criteria | Added topic appears once; removed topic is absent on submit. |



### 5.2 Recruiter Scheduling and Candidate Invitation

Module Description: Collect candidate details and configuration, create a scheduled record, and present a unique URL.

Module Objective: Enable invitation-only scheduled participation through an individual link.

Actors/User Roles: Recruiter/admin; candidate.

Preconditions: Recruiter opens `/admin`; no login is requested.

Trigger: Submit required candidate and interview form.

Input Requirements: See listed fields and the related requirements below.

Processing Logic: Normalize candidate name/email; require timezone-aware schedule; store scheduled row and random invitation token; return token to client. Candidate URL resolves invitation details.

Output Requirements: Copyable `/invite/:token` URL and scheduled history entry.

UI Components and Interactions: Candidate name/email/date-time/role/domain/focus topics/difficulty/question count; Create invitation link; copy control; candidate invitation landing page.

Validation Rules: Required browser fields; server name 1-120, email 3-254, valid timezone-aware schedule, and nested InterviewSetup validation. Link opens 10 minutes before schedule.

Exception and Error Handling: Unavailable token returns 404; too-early join 403; completed join 409; agent dispatch failure 503.

Postconditions: Scheduled interview is stored; invite remains joinable according to schedule/status.

#### Functional Requirement Specifications
| Field | Description |
| --- | --- |
| Requirement ID | FR-004 |
| Requirement Name | Create scheduled interview |
| Description | The API SHALL persist candidate, schedule, setup, and a unique invitation token. |
| Actor | Recruiter/admin |
| Input | Name, email, timezone-aware date/time, setup |
| Processing | Validate nested fields; create scheduled row with random URL-safe token. |
| Output | Scheduled record and invitation token. |
| Priority | High |
| Acceptance Criteria | Valid request creates one scheduled entry and token; invalid schedule is rejected. |


| Field | Description |
| --- | --- |
| Requirement ID | FR-005 |
| Requirement Name | Copy invitation link |
| Description | The recruiter UI SHALL display and copy the generated candidate invitation URL. |
| Actor | Recruiter/admin |
| Input | Returned invite token |
| Processing | Construct same-origin `/invite/:token` URL and write it to clipboard. |
| Output | Candidate invitation URL; copied status or manual-copy error. |
| Priority | High |
| Acceptance Criteria | Displayed URL resolves to the invitation and copy action writes that URL. |


| Field | Description |
| --- | --- |
| Requirement ID | FR-006 |
| Requirement Name | View invitation |
| Description | The API/UI SHALL resolve a token to candidate display name, scheduled time, role, domain, and status. |
| Actor | Candidate |
| Input | Invitation token in route |
| Processing | Look up scheduled record and expose invitation summary. |
| Output | Candidate invitation page. |
| Priority | High |
| Acceptance Criteria | Known token renders fields; unknown token shows unavailable state. |


| Field | Description |
| --- | --- |
| Requirement ID | FR-007 |
| Requirement Name | Enforce invitation join window |
| Description | The API SHALL reject joins earlier than 10 minutes before scheduled time and reject completed interviews. |
| Actor | Candidate |
| Input | Invitation token and current server time |
| Processing | Check status and scheduled time; reuse existing active session or create and dispatch one. |
| Output | Session ID or 403/409/503 response. |
| Priority | High |
| Acceptance Criteria | Join is permitted at/after opening threshold; early and completed cases are rejected. |



### 5.3 Live Voice Interview and Answer Capture

Module Description: Run a sequential voice interview through LiveKit with clear interview-state controls.

Module Objective: Ask configured role-specific questions and capture spoken answers for evaluation.

Actors/User Roles: Candidate; AI interviewer worker; LiveKit.

Preconditions: A valid session and LiveKit token are loaded; candidate grants microphone permission.

Trigger: Candidate joins room and acknowledges readiness; worker begins question generation.

Input Requirements: See listed fields and the related requirements below.

Processing Logic: Generate one question at a time; synthesize speech; broadcast state; enable microphone only while recording; accept start/stop, repeat and complete messages; transcribe and evaluate answer; move to next question or completion.

Output Requirements: Question text, spoken audio, state updates, per-question result, and final completion state.

UI Components and Interactions: AI interviewer visual, state copy, question counter/text, Start Answering, Stop Answering, Repeat question, Complete Interview; room audio renderer.

Validation Rules: Only recording state enables microphone; question count follows saved setup; repeat is available while ready; controls disabled in processing/speaking states.

Exception and Error Handling: Connection/setup failure displays initialization error; provider timeout/failure may trigger fallback or explicit failed report state; empty transcript is recorded without substantive assessment.

Postconditions: Answer evaluation is appended; after the configured final question, candidate may complete and generate report.

#### Functional Requirement Specifications
| Field | Description |
| --- | --- |
| Requirement ID | FR-008 |
| Requirement Name | Issue LiveKit participant token |
| Description | The API SHALL return a room JWT and configured LiveKit URL for an existing session. |
| Actor | Candidate browser |
| Input | Session ID and optional participant name |
| Processing | Load session; validate server credentials; sign room-join grant. |
| Output | Token and LiveKit URL. |
| Priority | High |
| Acceptance Criteria | Valid session returns scoped room token; missing credentials produce a clear server error. |


| Field | Description |
| --- | --- |
| Requirement ID | FR-009 |
| Requirement Name | Generate sequential questions |
| Description | The agent SHALL generate and deliver one role/domain/difficulty/focus-area question at a time until configured count. |
| Actor | AI interviewer |
| Input | Setup and interview state |
| Processing | Request structured question from Groq; validate answer; retry once and use role fallback when invalid. |
| Output | Question text and question number/count state. |
| Priority | High |
| Acceptance Criteria | Question index advances once after evaluation and total matches setup. |


| Field | Description |
| --- | --- |
| Requirement ID | FR-010 |
| Requirement Name | Record spoken answer |
| Description | The room SHALL enable candidate microphone only in RECORDING and transmit start/stop actions reliably. |
| Actor | Candidate |
| Input | Microphone audio and control actions |
| Processing | Toggle room microphone based on state; send reliable data messages; transcribe final response. |
| Output | Transcript and processing state. |
| Priority | High |
| Acceptance Criteria | Mic is disabled outside recording; start/stop transitions appear in room state. |


| Field | Description |
| --- | --- |
| Requirement ID | FR-011 |
| Requirement Name | Repeat current question |
| Description | The candidate SHALL be able to replay the current question while ready to answer. |
| Actor | Candidate |
| Input | Repeat question action |
| Processing | Send repeat message; agent speaks same question without advancing index. |
| Output | Repeated audio/question state. |
| Priority | Medium |
| Acceptance Criteria | Repeat does not increment question number or replace current question. |


| Field | Description |
| --- | --- |
| Requirement ID | FR-012 |
| Requirement Name | Evaluate answer |
| Description | The agent SHALL evaluate each captured answer for role-relevant quality and store score, feedback, and competency data. |
| Actor | AI interviewer |
| Input | Question and transcript |
| Processing | Request structured evaluation; normalize score and store question result. |
| Output | Per-question score and feedback. |
| Priority | High |
| Acceptance Criteria | Each processed question is represented in final results; empty transcript is not misrepresented as a substantive answer. |


| Field | Description |
| --- | --- |
| Requirement ID | FR-020 |
| Requirement Name | Display current state and question progress |
| Description | The room SHALL show interview state, question count, AI visual state, and contextual controls. |
| Actor | Candidate |
| Input | LiveKit reliable data messages |
| Processing | Map worker states to visual text and available controls. |
| Output | Accessible live state and interview progress UI. |
| Priority | Medium |
| Acceptance Criteria | State changes update UI and disable controls outside valid state. |



### 5.4 Assessment and Report Generation

Module Description: Calculate per-question and summary assessment, save it, and show the candidate report.

Module Objective: Provide explainable screening information for recruiter review.

Actors/User Roles: AI interviewer worker; candidate; recruiter/admin.

Preconditions: Interview questions have been processed and worker receives Complete Interview.

Trigger: Candidate selects Complete Interview after final question.

Input Requirements: See listed fields and the related requirements below.

Processing Logic: Derive scores from substantive answer evaluations; request narrative strengths/weaknesses/feedback; use fallback narrative if LLM synthesis fails; apply deterministic recommendation rules; persist report via API.

Output Requirements: Report JSON with overall, role skills/technical and communication scores, recommendation, feedback, strengths, weaknesses, and question results.

UI Components and Interactions: Report progress state; report loading/long-wait/error states; score cards; recommendation; strengths/areas; expandable question answer and feedback.

Validation Rules: Scores bounded 0-100; no substantive answer yields zero scores, empty strengths, specific weakness/feedback, and NO HIRE. Final recommendation is system-generated screening aid.

Exception and Error Handling: Report view polls session for up to 90 seconds; API save retries are bounded; failure is surfaced as report unavailable.

Postconditions: Completed report is saved to session and scheduled parent where applicable.

#### Functional Requirement Specifications
| Field | Description |
| --- | --- |
| Requirement ID | FR-013 |
| Requirement Name | Generate final report |
| Description | The agent SHALL produce a report with calculated summary scores, recommendation, narrative, and question details. |
| Actor | AI interviewer |
| Input | Question evaluation records |
| Processing | Calculate averages from substantive answers; synthesize narrative; use deterministic fallback/rules. |
| Output | Report object and completion state. |
| Priority | High |
| Acceptance Criteria | Report schema contains summary fields and question results; all-empty case follows specified zero/NO HIRE behavior. |


| Field | Description |
| --- | --- |
| Requirement ID | FR-014 |
| Requirement Name | Persist completed report |
| Description | The API SHALL persist completed report JSON and completion status to session and linked scheduled record. |
| Actor | Agent/API |
| Input | Session ID and report JSON |
| Processing | Update SQLite or Supabase rows and completion timestamps. |
| Output | Retrievable completed session/history entry. |
| Priority | High |
| Acceptance Criteria | Refresh and API restart with same persistent database retain the report. |


| Field | Description |
| --- | --- |
| Requirement ID | FR-015 |
| Requirement Name | View candidate report |
| Description | The report route SHALL retrieve and display saved report data for its session ID. |
| Actor | Candidate |
| Input | Session ID query parameter |
| Processing | Poll session endpoint while report is pending, up to 90 seconds. |
| Output | Scores, recommendation, narrative, strengths/weaknesses, question details, or failure message. |
| Priority | High |
| Acceptance Criteria | Saved report renders; missing ID/404/timeout produces a visible failure state. |


| Field | Description |
| --- | --- |
| Requirement ID | FR-021 |
| Requirement Name | Handle provider/report fallback |
| Description | The agent SHALL use configured speech provider, fallback path when configured provider is unavailable, and report narrative fallback when report LLM fails. |
| Actor | AI interviewer/operator |
| Input | Environment configuration/provider response |
| Processing | Select provider at startup; bound question speech and report narrative waits; log failures. |
| Output | Speech output, fallback narrative, or visible report failure. |
| Priority | Medium |
| Acceptance Criteria | A narrative LLM failure can still save evaluated results and fallback text. |



### 5.5 Recruiter History and Full Report Review

Module Description: Load scheduled interviews and instant sessions, expose current status, and expand stored reports.

Module Objective: Retain recruiter-visible interview records and detailed report content across refreshes.

Actors/User Roles: Recruiter/admin.

Preconditions: Dashboard can reach API and configured storage.

Trigger: Open dashboard or select Refresh history.

Input Requirements: See listed fields and the related requirements below.

Processing Logic: Fetch scheduled interview list and instant-session list; render records and report summaries; toggle complete report view.

Output Requirements: Two history lists with candidate, setup, status, date/time, score, and full report when expanded.

UI Components and Interactions: Scheduled interview history; instant screening history; refresh; View/Hide complete report; report details by question.

Validation Rules: Reports shown only when report object exists; empty state for each list; history sort is newest schedule/creation first.

Exception and Error Handling: API failure displays loading error text; persistent data depends on same database configuration and durable storage.

Postconditions: Stored records remain available after browser refresh and API restart if storage persists.

#### Functional Requirement Specifications
| Field | Description |
| --- | --- |
| Requirement ID | FR-016 |
| Requirement Name | Load recruiter history |
| Description | The dashboard SHALL list scheduled interviews and instant sessions from storage. |
| Actor | Recruiter/admin |
| Input | Dashboard route |
| Processing | Request two history endpoints; render status, candidate/setup/date, score, report availability. |
| Output | Separate scheduled and instant history sections. |
| Priority | High |
| Acceptance Criteria | Persisted records are present after browser refresh; empty collections show explicit empty states. |


| Field | Description |
| --- | --- |
| Requirement ID | FR-017 |
| Requirement Name | Expand full report in history |
| Description | The dashboard SHALL allow the recruiter to expand and collapse the stored full report for either record type. |
| Actor | Recruiter/admin |
| Input | Record report and toggle action |
| Processing | Render overall score, recommendation, feedback, strengths, weaknesses and per-question details. |
| Output | Expanded/collapsed report panel. |
| Priority | High |
| Acceptance Criteria | Every report field and question result returned by API is available for recruiter review. |



### 5.6 Read-only Report Sharing

Module Description: Create or reuse a token URL for a completed report and render its content publicly as read-only.

Module Objective: Allow recruiter to share assessment details without creating recipient accounts.

Actors/User Roles: Recruiter/admin; recipient.

Preconditions: Report exists and share endpoint can access its record.

Trigger: Recruiter selects Copy share link.

Input Requirements: See listed fields and the related requirements below.

Processing Logic: Create or reuse unguessable report token; build `/shared-report/:token`; endpoint resolves scheduled or instant record and returns report content.

Output Requirements: Clipboard URL and read-only assessment page.

UI Components and Interactions: Copy share link; banner link field; shared report header, candidate assessment, score, recommendation, feedback, strengths, weaknesses, and all Q/A evaluations.

Validation Rules: Share token only available after report exists; token must match a stored report.

Exception and Error Handling: Missing token/report returns 404 and “Report unavailable”; clipboard failure instructs manual copy.

Postconditions: Recipient can view report in read-only form while token and record remain available.

#### Functional Requirement Specifications
| Field | Description |
| --- | --- |
| Requirement ID | FR-018 |
| Requirement Name | Create or reuse report share URL |
| Description | The share endpoint SHALL create or return the stored token for a completed scheduled or instant report. |
| Actor | Recruiter/admin |
| Input | Record ID |
| Processing | Verify record and report; persist URL-safe token if absent. |
| Output | Share token. |
| Priority | High |
| Acceptance Criteria | Completed report returns stable token; absent record/report returns 404/409. |


| Field | Description |
| --- | --- |
| Requirement ID | FR-019 |
| Requirement Name | View shared report |
| Description | The shared report endpoint/UI SHALL return and render a read-only report for a valid token. |
| Actor | Recipient |
| Input | Report share token |
| Processing | Resolve scheduled or instant token and return supported report metadata. |
| Output | Read-only assessment page. |
| Priority | High |
| Acceptance Criteria | Valid link renders report and question details; invalid link displays unavailable message. |



---

## 6. USER INTERFACE SPECIFICATIONS

### UI-001 Screening Setup
| Specification | Current behavior |
| --- | --- |
| Screen ID | UI-001 |
| Screen Name | Screening Setup |
| Screen Purpose | Configure an instant screening. |
| Navigation Path | `/` home route. |
| Layout Description | Responsive InterviewOS header, hero, configuration form, screening brief panel. |
| Input Fields | Domain, target role, difficulty, focus-area entry, question count. |
| Available Actions | Create AI screening; recruiter portal link. |
| Interaction Behavior | Selecting chips updates summary; Enter adds a topic; submit creates session and navigates to room. |
| Validation and Error States | Domain/role required; creation failure displays generic alert. |
| Expected Output | Session ID and interview room. |



### UI-002 Recruiter Dashboard
| Specification | Current behavior |
| --- | --- |
| Screen ID | UI-002 |
| Screen Name | Recruiter Dashboard |
| Screen Purpose | Schedule invitations and review saved activity. |
| Navigation Path | `/admin` direct route or home portal link. |
| Layout Description | Recruiter header; scheduling card and candidate link panel; scheduled and instant history sections. |
| Input Fields | Candidate name/email/date-time, target role, domain, focus areas, difficulty, question count. |
| Available Actions | Create invitation link; copy invitation; refresh history; view/hide report; copy share link. |
| Interaction Behavior | On successful scheduling it shows a URL and loads updated history; reports expand inline. |
| Validation and Error States | Required browser inputs; API error displayed; clipboard errors ask manual copy. |
| Expected Output | Invitation URL, history items, full report panels. |



### UI-003 Candidate Invitation
| Specification | Current behavior |
| --- | --- |
| Screen ID | UI-003 |
| Screen Name | Candidate Invitation |
| Screen Purpose | Show invitation details and permit joining. |
| Navigation Path | `/invite/:token`. |
| Layout Description | Secure interview header, invitation hero, centered detail card. |
| Input Fields | No user-entered fields. |
| Available Actions | Join interview. |
| Interaction Behavior | Loads invite by token; displays name, role/domain, scheduled time; navigates to room after join. |
| Validation and Error States | Loading and unavailable states; join button disabled for completed invite or while joining; too-early API response shown. |
| Expected Output | Interview room session or visible error. |



### UI-004 Live Interview Room
| Specification | Current behavior |
| --- | --- |
| Screen ID | UI-004 |
| Screen Name | Live Interview Room |
| Screen Purpose | Conduct real-time voice assessment. |
| Navigation Path | `/room?session_id={id}`. |
| Layout Description | Dark room layout, AI interviewer visuals, state and question content, progress/control area. |
| Input Fields | Browser microphone permission; voice response. |
| Available Actions | Start Answering, Stop Answering, Repeat question, Complete Interview. |
| Interaction Behavior | Mic enabled only for recording; states and question number update from room data; repeat replays question. |
| Validation and Error States | Connecting spinner; initialization error; controls limited to valid state; report generation indicator. |
| Expected Output | Completed assessment redirects/disconnects to report route. |



### UI-005 Candidate Screening Report
| Specification | Current behavior |
| --- | --- |
| Screen ID | UI-005 |
| Screen Name | Candidate Screening Report |
| Screen Purpose | Present completed assessment to candidate. |
| Navigation Path | `/report?session_id={id}`. |
| Layout Description | Light loading/error screens followed by dark report view, scorecards, narrative, competency lists, question cards. |
| Input Fields | Session ID query parameter. |
| Available Actions | Expand/collapse each question result. |
| Interaction Behavior | Poll session endpoint while report is unavailable; show report when saved. |
| Validation and Error States | Missing ID/404/time limit shows inability-to-load state; long wait receives separate message. |
| Expected Output | Summary scores, recommendation, feedback, strengths/weaknesses, per-question score/answer/feedback. |



### UI-006 Shared Read-only Report
| Specification | Current behavior |
| --- | --- |
| Screen ID | UI-006 |
| Screen Name | Shared Read-only Report |
| Screen Purpose | Display a report to anyone with its share token. |
| Navigation Path | `/shared-report/:token`. |
| Layout Description | Light InterviewOS page and assessment card. |
| Input Fields | Share token route parameter. |
| Available Actions | No report mutations; page can be copied/shared externally by recipient. |
| Interaction Behavior | Fetch token endpoint and display summary and all question results. |
| Validation and Error States | Loading state; invalid token displays Report unavailable and API error. |
| Expected Output | Candidate name, role/domain, score, recommendation, feedback, strengths, weaknesses, question details. Scheduled response includes candidate email in current API contract. |



### UI-007 Private Access Information
| Specification | Current behavior |
| --- | --- |
| Screen ID | UI-007 |
| Screen Name | Private Access Information |
| Screen Purpose | Direct candidates toward recruiter invitation. |
| Navigation Path | `/private`. |
| Layout Description | Interview portal header, invitation-only hero, informational card. |
| Input Fields | None. |
| Available Actions | Open candidate link externally. |
| Interaction Behavior | Displays that interview access is invitation-only. |
| Validation and Error States | No interactive access form. |
| Expected Output | Instruction to open recruiter-provided link. |



---

## 7. USE CASE SPECIFICATIONS

![InterviewOS end-to-end workflow](frs_render/workflow-final.png)

**Figure 2. End-to-end workflow.**

Screening starts instantly or by invitation; the candidate completes sequential spoken questions; the report is stored for recruiter review and optional read-only sharing.

### UC-001 Create and complete instant screening
| Field | Description |
| --- | --- |
| Use Case ID | UC-001 |
| Use Case Name | Create and complete instant screening |
| Primary Actor | User/candidate |
| Secondary Actors | Groq, LiveKit, API |
| Preconditions | Home setup screen is available; required services are configured. |
| Main Flow | 1. Enter domain and role. / 2. Choose difficulty, focus areas, and question count. / 3. Select Create AI screening. / 4. API persists session and dispatches interviewer. / 5. Browser receives session ID and connects to room. / 6. Candidate permits microphone; agent asks questions sequentially. / 7. Candidate starts/stops each answer and may repeat the question. / 8. After final answer, candidate selects Complete Interview. / 9. Agent creates and saves report; browser displays report. |
| Alternative Flow | Optional focus areas may be empty. / Invalid setup is rejected. / Speech service fallback can be used when configured. |
| Exception Flow | Session dispatch failure returns service error. / Room/network loss may interrupt the interview. / Report save or retrieval failure displays an error state. |
| Postconditions | Completed session and saved report, when API persistence succeeds. |



### UC-002 Schedule candidate invitation
| Field | Description |
| --- | --- |
| Use Case ID | UC-002 |
| Use Case Name | Schedule candidate invitation |
| Primary Actor | Recruiter/admin |
| Secondary Actors | FastAPI, SQLite/Supabase |
| Preconditions | Recruiter dashboard is reachable. |
| Main Flow | 1. Enter candidate details and schedule. / 2. Set role and domain; optionally set focus areas; choose difficulty and question count. / 3. Select Create invitation link. / 4. API validates and stores invitation. / 5. Dashboard displays generated link. / 6. Recruiter copies and sends link using an external channel. |
| Alternative Flow | Invalid/missing fields are rejected. / History may not refresh if API is unavailable. |
| Exception Flow | API returns validation or service error; user can correct or retry. |
| Postconditions | Invitation row and unique candidate URL are available. |



### UC-003 Join scheduled interview
| Field | Description |
| --- | --- |
| Use Case ID | UC-003 |
| Use Case Name | Join scheduled interview |
| Primary Actor | Candidate |
| Secondary Actors | FastAPI, LiveKit, agent worker |
| Preconditions | Candidate has unique link; current time is within opening window; record incomplete. |
| Main Flow | 1. Open invitation URL. / 2. Review candidate name, role/domain, scheduled time. / 3. Select Join interview. / 4. API verifies token/time/status and creates or reuses session. / 5. Browser obtains room token and connects. / 6. Interview proceeds as in UC-001. |
| Alternative Flow | Before opening threshold, API rejects join with 403. / Active session is reused when a session ID already exists. |
| Exception Flow | Unknown token gives unavailable; completed interview gives 409; dispatch failure gives 503. |
| Postconditions | Candidate joins one interview session; completed report is linked to scheduled record. |



### UC-004 Review recruiter history and full report
| Field | Description |
| --- | --- |
| Use Case ID | UC-004 |
| Use Case Name | Review recruiter history and full report |
| Primary Actor | Recruiter/admin |
| Secondary Actors | FastAPI, persistence layer |
| Preconditions | Records are present in configured database. |
| Main Flow | 1. Open `/admin` or select Refresh history. / 2. Dashboard requests scheduled and instant history. / 3. Review candidate/date/status/score. / 4. Select View complete report. / 5. Review summary and question-specific details. |
| Alternative Flow | Empty history shows empty-state text. / Reports can be expanded/collapsed independently. |
| Exception Flow | Load failure appears as dashboard error; check configured DB/API. |
| Postconditions | Recruiter sees current persisted records and report detail. |



### UC-005 Share completed report
| Field | Description |
| --- | --- |
| Use Case ID | UC-005 |
| Use Case Name | Share completed report |
| Primary Actor | Recruiter/admin and recipient |
| Secondary Actors | FastAPI, browser clipboard |
| Preconditions | Completed report exists. |
| Main Flow | 1. Recruiter selects Copy share link. / 2. API creates or reuses report token. / 3. Dashboard constructs and copies shared URL. / 4. Recipient opens URL. / 5. Shared page fetches and renders report. |
| Alternative Flow | Clipboard unavailable requires manual copy. / Existing token is reused. |
| Exception Flow | Nonexistent record/report returns error; invalid token returns report unavailable. |
| Postconditions | Recipient has read-only access while share URL is valid and active. |



---

## 8. NON-FUNCTIONAL REQUIREMENTS
| Category | Classification | Requirement / observed condition |
| --- | --- | --- |
| 8.1 Performance | Verified behavior | The report page polls approximately every 1.8 seconds and stops after 90 seconds. Final narrative generation is bounded to 15 seconds; configured TTS question delivery has a timeout. No system-wide response-time SLA or load benchmark is defined. |
| 8.2 Security | Verified behavior and limitation | LiveKit room credentials are issued as signed JWTs and API secrets remain server-side by design. Invitation/report tokens are random URL-safe bearer credentials. The recruiter dashboard, history, direct session creation, session read, token generation, completion, and shared report routes have no identity-based authentication in the current code. Public report links do not expire or have revocation. Scheduled shared-report responses include candidate email. Supabase RLS is enabled in schema, but API uses service secret and implements application authorization itself; the current admin helper is a no-op. |
| 8.3 Scalability | Verified behavior and target | FastAPI and agent worker are separate deployable processes; Supabase can support external persistent storage. No load limits, concurrency target, or horizontal-scaling validation is documented. Proposed target: define and validate simultaneous interview capacity before production use. |
| 8.4 Reliability and Availability | Verified behavior and limitation | Agent report save retries are bounded; report narrative has a fallback; question generation and speech paths contain fallback/error behavior. SQLite is the default. Durable history across host replacement requires persistent volume or Supabase. No availability SLA, backup policy, or disaster recovery procedure is specified. |
| 8.5 Usability and Accessibility | Verified behavior | The UI provides loading, error, progress and empty states, labeled input controls, state-aware buttons, and live status text. The interview state region uses polite live announcements. A formal WCAG audit, keyboard-only audit, and screen-reader acceptance assessment are not documented. |
| 8.6 Maintainability | Verified behavior | Frontend, API, agent worker, and SQL schema are separated into distinct modules. Environment variables control providers and storage. Project tests exist, but this specification generation did not execute them. No coverage target or formal API versioning policy is documented. |
| 8.7 Compatibility | Verified behavior and target | Local setup documentation targets Windows 10/11, Python 3.11, Node.js 20+, and a modern browser supporting WebRTC/microphone permissions. CORS allows configured localhost and project Vercel origins; optional tunnel origins are configuration-dependent. No browser/version support matrix is defined. |
| 8.8 Data Integrity | Verified behavior | SQLite uses transactions per database context; unique indexes protect invitation and report share tokens; Supabase uses UUID keys and a foreign-key relation. Reports are stored as JSON. No immutable audit log, idempotency key, or concurrency locking guarantee for duplicate invitation joins is specified. |
| 8.9 Privacy and Compliance | Verified behavior and gap | Candidate name, email for scheduled records, setup, transcript/answers, assessments, and report content are stored and can be shared. No retention duration, consent capture, deletion workflow, data residency statement, or compliance certification is evident in source. These are open requirements for a real hiring deployment. |



---

## 9. DATA REQUIREMENTS

### 9.1 Data Inputs

Instant screening: domain, role, difficulty, topics, question count. Scheduled screening additionally collects candidate name, candidate email, and timezone-aware scheduled time. During interviewing, the system receives LiveKit room events, spoken audio/transcripts, and agent evaluation outputs. Runtime provider settings and secrets are environment inputs.

### 9.2 Data Outputs

Invitation token/URL; session identifier; LiveKit JWT/URL; question text and audio; interview state messages; per-question evaluations; final report JSON; recruiter history records; and read-only shared-report payloads. Shared scheduled report payload currently returns candidate email as well as name, schedule, setup, and report.

### 9.3 Data Models

InterviewSetup: domain, role, difficulty, topics list, num_questions. ScheduledInterviewRequest: candidate_name, candidate_email, scheduled_at, setup. Interview session representation: id, candidate_name, setup, status, report and report share token. Report data includes overall_score, technical_score, communication_score, strengths, weaknesses, final_feedback, recommendation, and question_results. A question result includes question number/text, answer, evaluation/feedback, score, and competency attributes as generated by the worker.

### 9.4 Database Entities

`scheduled_interviews`: ID, invite token, candidate name/email, legacy nullable password hash, scheduled time, setup JSON, status, session ID, report JSON, share token, creation/start/completion timestamps. `interview_sessions`: ID, optional scheduled interview ID, candidate name, setup JSON, status, report JSON, share token, creation/completion timestamps. `admin_sessions`: token, expiry, creation timestamp; retained in schema but not used by current authentication routes.

### 9.5 Entity Relationships

One scheduled interview can be associated with one created session through the session’s optional `interview_id` and the scheduled row’s `session_id`. The Supabase schema declares `interview_sessions.interview_id` as a foreign key to scheduled_interviews with `ON DELETE SET NULL`. Instant sessions have no scheduled parent. Reports are embedded as JSON in both session and scheduled parent on completion.

### 9.6 Data Validation

Pydantic validates setup lengths, topic count, question count, candidate name/email lengths, and scheduled time timezone. UI additionally requires domain and role, and topic input ignores blank entries and duplicate topics. Email syntax is constrained by input type and length, but backend model only enforces string length; robust email syntax validation is not evidenced.

### 9.7 Data Retention and Management

No automatic retention or deletion process is implemented. SQLite defaults to `interviewos.db` at project root unless `DATABASE_PATH` is configured. SQLite survives process restarts on the same persistent disk. Supabase is activated when both URL and secret key are present. Container filesystem replacement can erase SQLite data unless a persistent volume is attached. Share tokens are stored with records and remain stable once created; no expiry/revoke endpoint is present.
| Entity | Primary key | Important fields | Relationships / notes |
| --- | --- | --- | --- |
| scheduled_interviews | id (UUID text) | invite_token unique; candidate_name/email; scheduled_at; setup_json; status; session_id; report_json; report_share_token unique; timestamps | Optional one-session association; legacy password_hash unused. |
| interview_sessions | id (UUID text) | interview_id; candidate_name; setup_json; status; report_json; report_share_token; timestamps | Scheduled parent optional; null for instant screening. |
| admin_sessions | token | expires_at; created_at | Legacy schema entity; not used by current access control. |



---

## 10. EXTERNAL INTERFACE REQUIREMENTS

### 10.1 User Interfaces

The browser UI uses React routes listed in Section 4.2. Candidate voice access depends on browser microphone permission and WebRTC support. Recruiter and report recipient pages use standard browser clipboard/navigation behavior where applicable.

### 10.2 Software Interfaces

The frontend API client communicates with FastAPI using JSON over HTTP. The API uses SQLite locally or Supabase PostgREST over HTTPS. LiveKit SDK/API provides WebRTC room connection, participant JWTs, and agent dispatch. Environment variables select provider endpoints and credentials.

### 10.3 API Interfaces

The FastAPI service exposes JSON endpoints. See Appendix 16.3 for the endpoint inventory and request/response purpose. Validation errors use HTTP 422; common domain errors include 403 for early invitation, 404 for unknown record/token, 409 for completed/no-report state, 500 for missing LiveKit server credentials, and 503 for agent dispatch unavailability.

### 10.4 Hardware Interfaces

No dedicated hardware integration is present. Candidate device microphone and speakers/headphones are accessed through browser media APIs and LiveKit. Webcam video is disabled in the LiveKitRoom configuration.

### 10.5 Third-Party Integrations

LiveKit Cloud, Groq, the configured speech services, and optional Supabase. Speech provider activation depends on worker environment settings and installed plugins; source presence alone does not establish which is active. API credentials must remain server-side.
| Interface | Purpose | Direction / data | Configuration |
| --- | --- | --- | --- |
| LiveKit | Realtime interview room, participant token, agent dispatch | Browser and worker publish/receive audio and reliable room data; API signs JWT and dispatches worker. | LIVEKIT_URL, LIVEKIT_API_KEY, LIVEKIT_API_SECRET, LIVEKIT_AGENT_NAME |
| Groq | Question generation, answer evaluation, report narrative; STT path | Worker sends prompts/audio through plugin; receives generated text/structured JSON or transcription. | GROQ_API_KEY, optional GROQ_LLM_MODEL |
| Cartesia | Optional configured TTS, including account voice ID | Worker sends question text for speech synthesis. | INTERVIEW_TTS_PROVIDER=cartesia, CARTESIA_API_KEY, CARTESIA_VOICE_ID, optional model/language |
| Gnani / ElevenLabs / LiveKit Inference | Alternative speech providers | Worker exchanges speech text/audio with selected provider. | Provider-specific environment keys/settings |
| Supabase | Optional persistent PostgreSQL storage through PostgREST | API reads/writes records and JSON. | SUPABASE_URL and SUPABASE_SECRET_KEY together |



---

## 11. BUSINESS RULES AND VALIDATION
| Rule ID | Business rule |
| --- | --- |
| BR-001 | A screening setup must include non-empty domain and role; API accepts 1-120 characters for each. |
| BR-002 | Difficulty accepts 1-40 characters at the API. UI presents Beginner, Intermediate, and Advanced options. |
| BR-003 | API accepts at most 20 focus topics. The setup UI ignores blank topic additions and does not add an exact duplicate. |
| BR-004 | API question count range is 1-10. Instant and scheduled UI offers 3, 5, 7, or 10 questions; instant default is 5; recruiter form default is 3. |
| BR-005 | The interviewer generates questions sequentially and advances after answer processing; the total follows the saved num_questions value. |
| BR-006 | Current agent source fixes interview question language to English; older README language-mode claims are not implemented by current source. |
| BR-007 | A scheduled interview is joinable from 10 minutes before its scheduled time. Earlier join attempts return 403. |
| BR-008 | A completed scheduled interview cannot be started again and returns 409. A link can reuse its existing session while the interview remains active. |
| BR-009 | Final overall score is the rounded average of substantive answer scores; role skills/technical score is derived from technical depth; communication score is averaged from evaluated communication scores. Values are normalized to 0-100. |
| BR-010 | Recommendation thresholds: STRONG HIRE requires overall >=85, technical >=85, communication >=75, and lowest answer >=70. HIRE requires overall >=70, technical >=70, communication >=60, and lowest answer >=40. Otherwise overall >=50 yields CONSIDER; lower yields NO HIRE. |
| BR-011 | If no substantive answer is recorded, scores are zero, strengths are empty, the report states assessment could not be made, and recommendation is NO HIRE. |
| BR-012 | Report share links are read-only capability links. They are created only after a report exists, use URL-safe random tokens, and have no current expiry/revocation control. |
| BR-013 | A scheduled candidate invitation uses a unique random token; the candidate does not enter a separate password. |
| BR-014 | The report is decision support. Final hiring disposition is a recruiter/human responsibility; no automatic offer/reject action is executed. |



---

## 12. ERROR HANDLING AND EXCEPTION MANAGEMENT
| Failure type | Current behavior | Recovery / limitation |
| --- | --- | --- |
| Input validation | Browser required attributes and FastAPI/Pydantic constraints reject invalid values; API commonly returns 422. | Correct fields and resubmit. Backend email check is length-based rather than full syntax verification. |
| Authentication / authorization | Application authentication is not implemented for recruiter/API routes. Invitation and report access use bearer tokens. | No login recovery flow exists. Secure deployment boundary is an operational responsibility; this is a material limitation. |
| Invitation access | Unknown token 404; too-early join 403; completed interview 409. | Candidate can retry after opening time. Completed invitation cannot rejoin. |
| Agent dispatch / LiveKit config | Dispatch exception is logged and API returns 503. Missing LiveKit token credentials can return 500. | Verify API/worker configuration and service availability; create/retry a session as appropriate. |
| Speech / transcription | Worker has provider selection, bounded TTS delivery, and fallback paths; a blank transcript is represented without substantive evaluation. | Provider-specific outage behavior varies; some provider failures may end the question/session. |
| LLM question/evaluation/report | Question text is validated and retried once before fallback; narrative report may fall back to per-question data. | Numeric scores/recommendation are derived locally from available evaluations; narrative is explicitly marked fallback when unavailable. |
| Database / persistence | API storage errors may prevent create, load, or save. Default SQLite database is local; Supabase calls have a 15-second HTTP timeout. | Check logs, DB configuration, and volume. No user-facing automated repair/backup workflow is implemented. |
| Report retrieval | Candidate page polls about 1.8 seconds up to 90 seconds; 404 or elapsed timeout shows inability-to-load screen. | Keep page open while preparing; contact recruiter if report remains unavailable. Recruiter history refresh can reload records. |
| Clipboard / network | Copy action catches clipboard errors and asks user to copy manually; API load failures show route-level error messages. | Retry or manually copy; restore network/API and refresh. |
| Unexpected room disconnect | LiveKit disconnection navigates to report route for the session. | Report route polls persisted session; if no saved report, user sees unavailable/error state. |



---

## 13. REQUIREMENTS TRACEABILITY MATRIX
| Requirement ID | Functional Module | User Role | UI Screen | Use Case | Acceptance Criteria | Implementation Status |
| --- | --- | --- | --- | --- | --- | --- |
| FR-001 | Setup / instant | User | UI-001 | UC-001 | Given valid fields and available services, a session is created and the room route opens. | Implemented |
| FR-002 | Setup / instant | API | UI-001 | UC-001 | Boundary-valid inputs pass and out-of-range inputs are rejected with 422. | Implemented |
| FR-003 | Setup / instant | User | UI-001 | UC-001 | Added topic appears once; removed topic is absent on submit. | Implemented |
| FR-004 | Scheduling / invite | Recruiter/admin | UI-002 | UC-002 | Valid request creates one scheduled entry and token; invalid schedule is rejected. | Implemented |
| FR-005 | Scheduling / invite | Recruiter/admin | UI-002 | UC-002 | Displayed URL resolves to the invitation and copy action writes that URL. | Implemented |
| FR-006 | Scheduling / invite | Candidate | UI-003 | UC-003 | Known token renders fields; unknown token shows unavailable state. | Implemented |
| FR-007 | Scheduling / invite | Candidate | UI-003 | UC-003 | Join is permitted at/after opening threshold; early and completed cases are rejected. | Implemented |
| FR-008 | Voice interview | Candidate browser | UI-004 | UC-001/003 | Valid session returns scoped room token; missing credentials produce a clear server error. | Partial |
| FR-009 | Voice interview | AI interviewer | UI-004 | UC-001/003 | Question index advances once after evaluation and total matches setup. | Implemented |
| FR-010 | Voice interview | Candidate | UI-004 | UC-001/003 | Mic is disabled outside recording; start/stop transitions appear in room state. | Implemented |
| FR-011 | Voice interview | Candidate | UI-004 | UC-001/003 | Repeat does not increment question number or replace current question. | Implemented |
| FR-012 | Voice interview | AI interviewer | UI-004 | UC-001/003 | Each processed question is represented in final results; empty transcript is not misrepresented as a substantive answer. | Implemented |
| FR-020 | Voice interview | Candidate | UI-004 | UC-001/003 | State changes update UI and disable controls outside valid state. | Implemented |
| FR-013 | Assessment / report | AI interviewer | UI-005 | UC-001/003 | Report schema contains summary fields and question results; all-empty case follows specified zero/NO HIRE behavior. | Implemented |
| FR-014 | Assessment / report | Agent/API | UI-005 | UC-001/003 | Refresh and API restart with same persistent database retain the report. | Partial |
| FR-015 | Assessment / report | Candidate | UI-005 | UC-001/003 | Saved report renders; missing ID/404/timeout produces a visible failure state. | Implemented |
| FR-021 | Assessment / report | AI interviewer/operator | UI-004/UI-005 | UC-001/003 | A narrative LLM failure can still save evaluated results and fallback text. | Partial |
| FR-016 | History | Recruiter/admin | UI-002 | UC-004 | Persisted records are present after browser refresh; empty collections show explicit empty states. | Implemented |
| FR-017 | History | Recruiter/admin | UI-002 | UC-004 | Every report field and question result returned by API is available for recruiter review. | Implemented |
| FR-018 | Report sharing | Recruiter/admin | UI-002 | UC-005 | Completed report returns stable token; absent record/report returns 404/409. | Partial |
| FR-019 | Report sharing | Recipient | UI-006 | UC-005 | Valid link renders report and question details; invalid link displays unavailable message. | Implemented |



---

## 14. TESTING AND ACCEPTANCE CRITERIA

### 14.1 Functional Testing Requirements

Verify request validation boundaries, instant session creation, scheduled invitation creation, link resolution, ten-minute join window, completed-invitation rejection, active session reuse, question count sequencing, repeat behavior, audio capture, evaluation persistence, report score rules, history retrieval, and report share access.

### 14.2 UI Testing Requirements

Verify each route and navigation path in Section 6 at desktop and narrow viewport sizes; labels and button states; loading, error, empty and completed states; microphone-permission flow; state text updates; expandable report details; and clipboard success/fallback behavior.

### 14.3 Integration Testing Requirements

Verify frontend/API payload and response compatibility; API-to-SQLite and API-to-Supabase storage selection; API-to-LiveKit dispatch/token issuance; worker room join/data messaging; Groq question/evaluation/report calls; selected TTS/STT provider; report save and retrieval; and bearer-link share response.

### 14.4 Validation Testing

Exercise minimum/maximum string boundaries, topics cap, question range, malformed/missing schedule timezone, unknown invite and share tokens, early and completed invite conditions, missing session, and all-empty/substantive answer sets. Confirm exact HTTP status and UI behavior.

### 14.5 Security Testing

Before real candidate deployment, validate unauthenticated dashboard and endpoints, direct session read/token access, candidate email exposure in scheduled report shares, token entropy and handling, transport security, secret storage, CORS settings, and record/share-link revocation needs. These are test areas because the implementation currently has no recruiter authentication.

### 14.6 Performance Testing

Measure time to first spoken question, speech transcription/evaluation latency, report generation, database list latency, and concurrent LiveKit sessions. No numerical pass thresholds are specified in the source; project stakeholders must set them before acceptance.

### 14.7 Module-level Acceptance Criteria

Each FR table defines a module-level testable condition. At minimum, setup creates a room; scheduled link enforces opening time; voice flow advances by configured count; report calculations follow BR-009 to BR-011; stored history survives restart on persistent storage; and valid report share URL renders read-only content.

### 14.8 End-to-end Acceptance Criteria

A recruiter can schedule a candidate and copy an invitation link; the candidate opens it within the join window, completes the configured spoken questions, and receives a saved report; recruiter history displays the full report after refresh; recruiter copies a share link; and a recipient opens the shared report. A separate instant-screening path must also save its report to history.

---

## 15. SYSTEM LIMITATIONS AND FUTURE ENHANCEMENTS

### Current Limitations
- No admin authentication or organization-level authorization is implemented; recruiter history and several APIs are public when the service is exposed.
- Bearer invitation and report links have no expiration/revocation UI; a scheduled shared report API response includes candidate email.
- No candidate consent capture, retention schedule, deletion workflow, audit history, or compliance certification is present in the reviewed source.
- Provider credentials, connectivity, and quota limits are external dependencies. The code may fall back for some speech/report paths, but provider behavior can vary.
- Local SQLite persistence depends on retaining the same file; ephemeral hosted filesystems can lose records when replaced.
- No formal uptime, performance, concurrency, browser support, or accessibility compliance target is specified.
- README language-mode descriptions do not fully match current source: interview questions are currently English-only.

### Future Enhancements (Proposed, Not Implemented)
- Add organization-managed recruiter authentication and role-based authorization for history, report access, and administrative actions.
- Add share-link expiry and revocation, candidate-data minimization, retention/deletion controls, and explicit consent handling.
- Add an audit log, backups and restore procedure, and monitored database migration workflow.
- Define service-level targets for concurrent interviews, response latency, availability, browser support, and accessibility; then measure them.
- Add configurable interview language selection only after the current English-only worker behavior and provider compatibility are reconciled.

---

## 16. APPENDICES

### 16.1 Glossary
| Term | Definition |
| --- | --- |
| Candidate invitation | Unique URL containing a token that identifies a scheduled interview. |
| Instant screening | Screening session created directly from the home setup screen without schedule record. |
| Report share token | Random URL-safe capability token used to retrieve a read-only report. |
| Question result | A single interview question with candidate transcript, score, evaluation, and feedback. |
| Recommendation | Deterministic screening label derived from assessment scores; requires human review. |
| RLS | Supabase Row-Level Security; schema enables it, while API server accesses data with secret key. |
| Persistent volume | Storage that remains available across service/container replacement. |



### 16.2 Supporting Diagram

### 16.3 API Reference
| Method and path | Purpose | Access / result |
| --- | --- | --- |
| POST `/api/interview/session` | Create instant screening session and dispatch agent. | No auth check in current source; InterviewSetup request. |
| GET `/api/interview/session/{session_id}` | Read session/setup/status/report. | No auth check; session representation. |
| GET `/api/interview/session/{session_id}/token` | Issue LiveKit room token and URL. | No auth check; requires server LiveKit credentials. |
| POST `/api/interview/session/{session_id}/complete` | Persist report and mark session/parent complete. | No auth check; report JSON. |
| POST `/api/admin/interviews` | Create scheduled invitation. | No identity authentication in current route; candidate/setup/schedule request. |
| GET `/api/admin/interviews` | List scheduled interview history. | No identity authentication in current route. |
| GET `/api/admin/sessions` | List instant screening history. | No auth check. |
| GET `/api/invitations/{token}` | Read invitation summary. | Bearer invitation token. |
| POST `/api/invitations/{token}/join` | Validate schedule/status; create/reuse interview session. | Bearer invitation token. |
| POST `/api/admin/interviews/{id}/share` | Create/reuse scheduled report token. | No identity authentication in current route; report required. |
| POST `/api/admin/sessions/{id}/share` | Create/reuse instant report token. | No auth check; report required. |
| GET `/api/shared-reports/{token}` | Read report by share token. | Bearer report token; read-only UI. |



### 16.4 Database References

### 16.5 Technical Notes and Evidence Boundaries
- Source reviewed: frontend/src/App.jsx; frontend/src/pages/InterviewSetup.jsx, AdminDashboard.jsx, CandidateInvite.jsx, InterviewRoom.jsx, InterviewReport.jsx, SharedReport.jsx, PrivateAccess.jsx; backend/app/main.py; backend/app/interview/agent.py; backend/supabase/schema.sql; README.md; DEPLOYMENT.md.
- UI specifications were checked against active React routes and components in the project source.
- README and deployment prose contains older language-mode/provider setup statements; current code for language, provider selection, database behavior, and access control is used when there is a discrepancy.
- This FRS describes code paths and configured options, not successful live credentials, external account status, production deployment state, or executed tests.
