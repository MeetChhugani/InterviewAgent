from pathlib import Path
import json, math, os, re

from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import letter, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, PageBreak, Table,
    TableStyle, KeepTogether, Image, HRFlowable)
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase import pdfmetrics

ROOT = Path(__file__).resolve().parent
OUT_DOCX = ROOT / 'InterviewOS_Functional_Requirements_Specification.docx'
OUT_PDF = ROOT / 'InterviewOS_Functional_Requirements_Specification.pdf'
TMP = ROOT / 'frs_render'
TMP.mkdir(exist_ok=True)
DIAGRAM = TMP / 'architecture.png'

NAVY = '172554'; BLUE = '3155A6'; TEAL = '087E8B'; PALE = 'EAF0FA'; LIGHT = 'F5F7FB'; GRAY = '596579'; BORDER = 'CDD5E1'

def set_cell_shading(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr(); shd = OxmlElement('w:shd'); shd.set(qn('w:fill'), fill); tcPr.append(shd)

def set_cell_margins(cell, top=75, start=95, bottom=75, end=95):
    tc = cell._tc; tcPr = tc.get_or_add_tcPr(); mar = tcPr.first_child_found_in('w:tcMar')
    if mar is None: mar = OxmlElement('w:tcMar'); tcPr.append(mar)
    for m,v in [('top',top),('start',start),('bottom',bottom),('end',end)]:
        node = mar.find(qn('w:'+m))
        if node is None: node = OxmlElement('w:'+m); mar.append(node)
        node.set(qn('w:w'),str(v)); node.set(qn('w:type'),'dxa')

def set_repeat_table_header(row):
    trPr = row._tr.get_or_add_trPr(); tblHeader = OxmlElement('w:tblHeader'); tblHeader.set(qn('w:val'),'true'); trPr.append(tblHeader)

def set_keep_with_next(p):
    p.paragraph_format.keep_with_next = True

def add_page_field(p):
    r = p.add_run(); begin=OxmlElement('w:fldChar'); begin.set(qn('w:fldCharType'),'begin')
    instr=OxmlElement('w:instrText'); instr.set(qn('xml:space'),'preserve'); instr.text=' PAGE '
    sep=OxmlElement('w:fldChar'); sep.set(qn('w:fldCharType'),'separate')
    txt=OxmlElement('w:t'); txt.text='1'
    end=OxmlElement('w:fldChar'); end.set(qn('w:fldCharType'),'end')
    r._r.extend([begin,instr,sep,txt,end])

def add_bookmark(p, name, bid):
    start=OxmlElement('w:bookmarkStart'); start.set(qn('w:id'),str(bid)); start.set(qn('w:name'),name)
    end=OxmlElement('w:bookmarkEnd'); end.set(qn('w:id'),str(bid)); p._p.insert(0,start); p._p.append(end)

def add_internal_link(p, label, anchor):
    h=OxmlElement('w:hyperlink'); h.set(qn('w:anchor'),anchor)
    r=OxmlElement('w:r'); pr=OxmlElement('w:rPr'); c=OxmlElement('w:color'); c.set(qn('w:val'),BLUE); pr.append(c)
    u=OxmlElement('w:u'); u.set(qn('w:val'),'single'); pr.append(u); r.append(pr)
    t=OxmlElement('w:t'); t.text=label; r.append(t); h.append(r); p._p.append(h)

def build_diagram():
    from PIL import Image as PILImage, ImageDraw, ImageFont
    W,H=1800,760; im=PILImage.new('RGB',(W,H),'white'); d=ImageDraw.Draw(im)
    candidates=[r'C:\Windows\Fonts\arial.ttf',r'C:\Windows\Fonts\arialbd.ttf']
    reg=next((p for p in candidates if p.endswith('arial.ttf') and Path(p).exists()),None)
    bold=next((p for p in candidates if p.endswith('arialbd.ttf') and Path(p).exists()),reg)
    f=ImageFont.truetype(reg,27) if reg else ImageFont.load_default(); fb=ImageFont.truetype(bold,32) if bold else ImageFont.load_default()
    def box(x,y,w,h,title,sub,fill='#EEF3FC'):
        d.rounded_rectangle((x,y,x+w,y+h),radius=24,fill=fill,outline='#3155A6',width=3)
        d.text((x+w/2,y+34),title,font=fb,fill='#172554',anchor='mm')
        for i,line in enumerate(sub.split('\n')): d.text((x+w/2,y+86+i*36),line,font=f,fill='#34445E',anchor='mm')
    def arrow(p1,p2,label=None):
        d.line((*p1,*p2),fill='#526579',width=5); ang=math.atan2(p2[1]-p1[1],p2[0]-p1[0]); a=18
        for da in (2.55,-2.55): d.line((p2[0],p2[1],p2[0]+a*math.cos(ang+da),p2[1]+a*math.sin(ang+da)),fill='#526579',width=5)
        if label: d.text(((p1[0]+p2[0])/2,(p1[1]+p2[1])/2-20),label,font=f,fill='#526579',anchor='mm')
    box(40,275,390,210,'React / Vite UI','Recruiter tools\nCandidate screens')
    box(650,275,390,210,'FastAPI API','Session and report services\nInvitation and history API')
    box(1250,55,430,190,'LiveKit Cloud','Realtime voice room\nParticipant connection')
    box(1250,340,430,190,'LiveKit Agent Worker','Questions and speech\nAnswer evaluation')
    box(650,565,300,135,'Groq','LLM and evaluation')
    box(1050,565,300,135,'Speech services','Configured TTS / STT')
    box(1450,565,300,135,'SQLite / Supabase','Interview data')
    # Keep service nodes unobstructed. The exact links are described in the
    # adjacent, numbered flow note instead of drawing connectors over labels.
    im.save(DIAGRAM)

build_diagram()

# Document and PDF targets share the same authored content operations.
doc = Document()
sec = doc.sections[0]; sec.top_margin=Inches(.75); sec.bottom_margin=Inches(.72); sec.left_margin=Inches(.78); sec.right_margin=Inches(.78)
styles=doc.styles
for s in ['Normal','Title','Subtitle','Heading 1','Heading 2','Heading 3']:
    styles[s].font.name='Times New Roman'; styles[s]._element.rPr.rFonts.set(qn('w:eastAsia'),'Times New Roman')
styles['Normal'].font.size=Pt(11); styles['Normal'].font.color.rgb=RGBColor.from_string('202938')
styles['Normal'].paragraph_format.space_after=Pt(5); styles['Normal'].paragraph_format.line_spacing=1.08
styles['Title'].font.size=Pt(25); styles['Title'].font.bold=True; styles['Title'].font.color.rgb=RGBColor.from_string(NAVY)
styles['Heading 1'].font.size=Pt(15); styles['Heading 1'].font.bold=True; styles['Heading 1'].font.color.rgb=RGBColor.from_string(NAVY); styles['Heading 1'].paragraph_format.space_before=Pt(10); styles['Heading 1'].paragraph_format.space_after=Pt(6)
styles['Heading 2'].font.size=Pt(12); styles['Heading 2'].font.bold=True; styles['Heading 2'].font.color.rgb=RGBColor.from_string(BLUE); styles['Heading 2'].paragraph_format.space_before=Pt(7); styles['Heading 2'].paragraph_format.space_after=Pt(3)
styles['Heading 3'].font.size=Pt(10.5); styles['Heading 3'].font.bold=True; styles['Heading 3'].font.color.rgb=RGBColor.from_string(TEAL)
for style in styles:
    if style.type==1:
        style.font.name='Times New Roman'; style._element.rPr.rFonts.set(qn('w:eastAsia'),'Times New Roman')
footer=sec.footer.paragraphs[0]; footer.alignment=WD_ALIGN_PARAGRAPH.CENTER
rr=footer.add_run('InterviewOS FRS  |  Version 1.0  |  Page '); rr.font.name='Times New Roman'; rr.font.size=Pt(9)
add_page_field(footer)

story=[]
pdf_styles=getSampleStyleSheet()
pdf_styles.add(ParagraphStyle(name='BodyFRS',parent=pdf_styles['BodyText'],fontName='Times-Roman',fontSize=10,leading=13,textColor=colors.HexColor('#202938'),spaceAfter=5))
pdf_styles.add(ParagraphStyle(name='H1FRS',parent=pdf_styles['Heading1'],fontName='Times-Bold',fontSize=14,leading=17,textColor=colors.HexColor('#172554'),spaceBefore=10,spaceAfter=6,keepWithNext=True))
pdf_styles.add(ParagraphStyle(name='H2FRS',parent=pdf_styles['Heading2'],fontName='Times-Bold',fontSize=11.5,leading=14,textColor=colors.HexColor('#3155A6'),spaceBefore=7,spaceAfter=4,keepWithNext=True))
pdf_styles.add(ParagraphStyle(name='H3FRS',parent=pdf_styles['Heading3'],fontName='Times-Bold',fontSize=10,leading=12,textColor=colors.HexColor('#087E8B'),spaceBefore=5,spaceAfter=3,keepWithNext=True))
pdf_styles.add(ParagraphStyle(name='SmallFRS',parent=pdf_styles['BodyText'],fontName='Times-Roman',fontSize=7.1,leading=9,textColor=colors.HexColor('#202938'),spaceAfter=1))
pdf_styles.add(ParagraphStyle(name='TableHeadFRS',parent=pdf_styles['BodyText'],fontName='Times-Bold',fontSize=7.2,leading=8.5,textColor=colors.white,spaceAfter=0))
pdf_styles.add(ParagraphStyle(name='CoverFRS',parent=pdf_styles['Title'],fontName='Times-Bold',fontSize=26,leading=31,textColor=colors.HexColor('#172554'),alignment=TA_CENTER,spaceAfter=12))
pdf_styles.add(ParagraphStyle(name='CoverSubFRS',parent=pdf_styles['BodyText'],fontName='Times-Roman',fontSize=13,leading=17,textColor=colors.HexColor('#526579'),alignment=TA_CENTER,spaceAfter=8))

def esc(s):
    s=str(s); return s.replace('&','&amp;').replace('<','&lt;').replace('>','&gt;').replace('\n','<br/>')

def pdoc(text='',boldlead=None,style=None):
    p=doc.add_paragraph(style=style or 'Normal')
    if boldlead and text.startswith(boldlead): p.add_run(boldlead).bold=True; p.add_run(text[len(boldlead):])
    else: p.add_run(str(text))
    return p

def par(text='',style='BodyFRS'):
    story.append(Paragraph(esc(text),pdf_styles[style]))

def heading(text,level=1):
    sty={1:'Heading 1',2:'Heading 2',3:'Heading 3'}[level]; p=doc.add_paragraph(style=sty); p.add_run(text); set_keep_with_next(p)
    story.append(Paragraph(esc(text),pdf_styles[{1:'H1FRS',2:'H2FRS',3:'H3FRS'}[level]]))
    return p

def table(headers,rows,widths=None,font=8):
    rows=list(rows)
    t=doc.add_table(rows=1,cols=len(headers)); t.alignment=WD_TABLE_ALIGNMENT.CENTER; t.style='Table Grid'; t.autofit=False
    t.rows[0]._tr.get_or_add_trPr().append(OxmlElement('w:cantSplit'))
    for i,h in enumerate(headers):
        cell=t.rows[0].cells[i]; cell.text=str(h); set_cell_shading(cell,NAVY); set_cell_margins(cell)
        for run in cell.paragraphs[0].runs: run.bold=True; run.font.color.rgb=RGBColor(255,255,255); run.font.name='Times New Roman'; run.font.size=Pt(font)
    set_repeat_table_header(t.rows[0])
    for ri,row in enumerate(rows):
        cells=t.add_row().cells
        cells[0]._tc.getparent().get_or_add_trPr().append(OxmlElement('w:cantSplit'))
        for i,val in enumerate(row):
            cells[i].text=str(val); set_cell_margins(cells[i]); cells[i].vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.TOP
            if ri%2==1: set_cell_shading(cells[i],LIGHT)
            for pp in cells[i].paragraphs:
                pp.paragraph_format.space_after=Pt(1); pp.paragraph_format.line_spacing=1.0
                for run in pp.runs: run.font.name='Times New Roman'; run.font.size=Pt(font)
        if widths:
            for i,w in enumerate(widths): cells[i].width=Inches(w)
    if widths:
        for row in t.rows:
            for i,w in enumerate(widths): row.cells[i].width=Inches(w)
    doc.add_paragraph().paragraph_format.space_after=Pt(1)
    data=[[Paragraph(esc(h),pdf_styles['TableHeadFRS']) for h in headers]]
    for row in rows: data.append([Paragraph(esc(v),pdf_styles['SmallFRS']) for v in row])
    usable=7.0*inch
    colwidths=[w*inch for w in widths] if widths else [usable/len(headers)]*len(headers)
    pt=Table(data,colWidths=colwidths,repeatRows=1,hAlign='LEFT')
    pt.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#172554')),('GRID',(0,0),(-1,-1),.35,colors.HexColor('#CDD5E1')),('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),4),('RIGHTPADDING',(0,0),(-1,-1),4),('TOPPADDING',(0,0),(-1,-1),4),('BOTTOMPADDING',(0,0),(-1,-1),4),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#F5F7FB')])]))
    story.append(pt); story.append(Spacer(1,5))
    return t

def subsection(n,title,body):
    heading(f'{n} {title}',2)
    pp=pdoc(body); pp.paragraph_format.keep_together=True
    par(body)

def label_block(items):
    for k,v in items:
        p=doc.add_paragraph(); p.paragraph_format.space_after=Pt(3); p.paragraph_format.keep_together=True; r=p.add_run(k+': '); r.bold=True; p.add_run(v)
        story.append(Paragraph(f'<b>{esc(k)}:</b> {esc(v)}',pdf_styles['BodyFRS']))

# Cover and deterministic, navigable contents (linked in DOCX, static in PDF).
doc.core_properties.title='InterviewOS Functional Requirements Specification'
doc.core_properties.subject='Project-specific Functional Requirements Specification'
doc.core_properties.author='Business Analysis and Systems Documentation'
p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_before=Pt(110); p.paragraph_format.space_after=Pt(18)
r=p.add_run('InterviewOS'); r.bold=True; r.font.name='Times New Roman'; r.font.size=Pt(30); r.font.color.rgb=RGBColor.from_string(NAVY)
story += [Spacer(1,2.0*inch),Paragraph('InterviewOS',pdf_styles['CoverFRS'])]
p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; r=p.add_run('Functional Requirements Specification'); r.font.name='Times New Roman'; r.font.size=Pt(17); r.font.color.rgb=RGBColor.from_string(BLUE)
story.append(Paragraph('Functional Requirements Specification',pdf_styles['CoverSubFRS']))
for line in ['Version 1.0 | Submission Draft','Prepared 1 December 2026','Document status: Draft for review']:
    p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_before=Pt(9); p.add_run(line)
    story.append(Paragraph(esc(line),pdf_styles['CoverSubFRS']))
doc.add_page_break(); story.append(PageBreak())

contents_heading=heading('Contents',1)
toc_items=[('1. DOCUMENT CONTROL','sec1'),('2. INTRODUCTION','sec2'),('3. OVERALL SYSTEM DESCRIPTION','sec3'),('4. SYSTEM ARCHITECTURE OVERVIEW','sec4'),('5. FUNCTIONAL REQUIREMENTS','sec5'),('6. USER INTERFACE SPECIFICATIONS','sec6'),('7. USE CASE SPECIFICATIONS','sec7'),('8. NON-FUNCTIONAL REQUIREMENTS','sec8'),('9. DATA REQUIREMENTS','sec9'),('10. EXTERNAL INTERFACE REQUIREMENTS','sec10'),('11. BUSINESS RULES AND VALIDATION','sec11'),('12. ERROR HANDLING AND EXCEPTION MANAGEMENT','sec12'),('13. REQUIREMENTS TRACEABILITY MATRIX','sec13'),('14. TESTING AND ACCEPTANCE CRITERIA','sec14'),('15. SYSTEM LIMITATIONS AND FUTURE ENHANCEMENTS','sec15'),('16. APPENDICES','sec16')]
for i,(label,anchor) in enumerate(toc_items,1):
    pp=doc.add_paragraph(); pp.add_run(label); pp.paragraph_format.left_indent=Inches(.12); pp.paragraph_format.space_after=Pt(3); story.append(Paragraph(esc(label),pdf_styles['BodyFRS']))
toc=doc.add_paragraph(); doc.add_page_break()

def top(n,title):
    if n==1:
        story.append(PageBreak())
    heading(f'{n}. {title}',1)

# 1. DOCUMENT CONTROL
top(1,'DOCUMENT CONTROL')
table(['Field','Value'],[
('Document Title','InterviewOS Functional Requirements Specification'),('Project Name','InterviewOS'),('Document Type','Functional Requirements Specification (FRS)'),('Document Version','1.0'),('Prepared By','Business Analysis and Systems Documentation'),('Date','1 December 2026'),('Document Status','Draft for academic submission and stakeholder review'),('Evidence Basis','Current source code, project README, deployment notes, and supplied screenshot context. Source code is treated as authoritative when it differs from older prose or screenshots.')],[1.55,5.45],9)

# 2. INTRODUCTION
top(2,'INTRODUCTION')
subsection('2.1','Purpose of the Document','This FRS defines the verified behavior, interfaces, data, rules, and acceptance conditions for the current InterviewOS implementation. It is intended to support implementation review, QA planning, and academic or stakeholder assessment.')
subsection('2.2','Project Overview','InterviewOS is a voice-based candidate screening application. A recruiter can create a scheduled candidate invitation, or a user can start an instant screening. A LiveKit-connected AI interviewer asks role-specific questions, evaluates spoken answers, and stores a structured report for review and optional read-only sharing.')
subsection('2.3','Project Objectives','The implemented product objectives are to configure role and focus-area screening, conduct a sequential voice interview, record per-question assessment results, generate a final screening report, retain interview history, and provide invitation and report links. The report supports recruiter review and does not itself make a final employment decision.')
subsection('2.4','Scope of the System','In scope: setup, scheduling, invitation access, live voice interview, speech transcription and synthesis, question evaluation, report generation, persistence to SQLite or Supabase, recruiter history, report detail, and bearer-link report sharing. Out of scope: applicant tracking, résumé ingestion, calendar/email delivery, identity verification, organization tenancy, authenticated admin accounts, candidate ranking across a population, and a final hiring decision. These out-of-scope items are not represented as implemented features.')
subsection('2.5','Intended Audience','Recruiters and hiring teams using the browser interface; candidates completing an interview; developers maintaining frontend, API, agent, and persistence services; QA engineers deriving tests; and project evaluators reviewing system behavior and constraints.')
subsection('2.6','Definitions, Acronyms, and Abbreviations','FRS: Functional Requirements Specification. API: Application Programming Interface. RTC: Real-Time Communication. STT: Speech-to-Text. TTS: Text-to-Speech. LLM: Large Language Model. JWT: JSON Web Token. Bearer link: a URL whose unguessable token grants access to its associated resource. RLS: Row-Level Security.')

# 3. OVERALL SYSTEM DESCRIPTION
top(3,'OVERALL SYSTEM DESCRIPTION')
subsection('3.1','Product Perspective','InterviewOS is a browser application backed by a FastAPI service and a LiveKit Agents worker. The browser handles setup, recruiter administration, interview controls, and report screens. LiveKit provides the real-time room; the agent generates questions, handles speech, evaluates answers, and submits reports to the API. Data is stored in SQLite by default or Supabase when both required server settings are configured.')
subsection('3.2','Product Functions','The system accepts role, domain, difficulty, focus areas, and question count; supports instant session creation and scheduled invitations; validates invitation timing; joins the candidate to a real-time interview; creates questions one at a time; accepts push-to-talk spoken responses; supports question replay; evaluates responses; derives scores and a recommendation; persists reports; and exposes recruiter history and token-based report sharing.')
subsection('3.3','User Classes and Characteristics','Recruiter/admin: uses the public recruiter dashboard to schedule candidates and inspect records. Candidate: uses a direct session or unique invitation URL, browser microphone, and interview controls. Shared-report recipient: views a read-only assessment through a bearer URL. Operator/developer: configures API keys, database, frontend/API origins, LiveKit, and speech services; this is an operational role rather than an in-product account.')
subsection('3.4','User Roles and Permissions','There are no authenticated application roles or login checks in the current implementation. The `/admin` dashboard and its main API listing/scheduling endpoints are unauthenticated. Candidates access invitation data and join through a unique invitation token; direct instant-screening creation is also accessible from the public home screen. Anyone holding a report share token can view that report. Treat these as access patterns, not identity-based permissions.')
subsection('3.5','Operating Environment','Browser-based React application (Vite development server or static Vercel deployment); Python FastAPI/Uvicorn API; separate LiveKit Agents worker process; LiveKit Cloud room and credentials; and SQLite local database or configured Supabase Postgres. Local development is documented for Windows 10/11, Python 3.11, and Node.js 20+; browser microphone permission and network connectivity are required for voice interviews.')
subsection('3.6','Technology Stack','Verified from package and source configuration: React, Vite, Tailwind CSS, React Router, LiveKit Components and client SDK; FastAPI, Pydantic, Uvicorn, Python; LiveKit Agents; Groq LLM/STT integrations; configurable Cartesia, Gnani, ElevenLabs, and LiveKit Inference TTS paths; SQLite; optional Supabase Postgres over PostgREST. Deployment notes describe Vercel frontend and Railway API/agent, but the active deployment state is not verifiable from repository files.')
subsection('3.7','System Dependencies','The API needs LiveKit URL/API key/API secret to create participant tokens and dispatch an agent. The worker needs GROQ_API_KEY for question generation, answer evaluation, and narrative reporting. Speech synthesis depends on the configured provider and credentials; Cartesia selection requires its server-side API key and voice ID. Supabase is selected only when both SUPABASE_URL and SUPABASE_SECRET_KEY are set; otherwise SQLite is used. Browser microphone permission and the external RTC/API network are required for voice sessions.')
subsection('3.8','Assumptions and Constraints','Question count is constrained by API validation to 1–10; the home UI offers 3, 5, 7, or 10 and defaults to 5. Interview questions are English-only in the current agent source despite older README language-mode instructions. The home page allows direct screening, while recruiter scheduling generates invitation links. A candidate link opens 10 minutes before schedule and completed interviews cannot be started again. SQLite persists across API restarts on a stable filesystem; ephemeral host replacement may erase it. No admin authentication, invitation revocation, share expiry, or account-level data boundary is implemented.')

# 4. SYSTEM ARCHITECTURE OVERVIEW
top(4,'SYSTEM ARCHITECTURE OVERVIEW')
subsection('4.1','High-Level Architecture','The application uses a browser-to-API control plane and a browser-to-LiveKit media/data plane. The API creates session records, issues room JWTs, dispatches the named agent, and stores reports. The worker joins the LiveKit room, communicates with the candidate through room media and reliable data messages, and writes the completed report back through the API.')
subsection('4.2','Frontend Architecture','The React Router application maps `/` to InterviewSetup, `/admin` to AdminDashboard, `/invite/:token` to CandidateInvite, `/room` to InterviewRoom, `/report` to InterviewReport, `/shared-report/:token` to SharedReport, and `/private` to PrivateAccess. A shared API client sends requests to the configured API base URL. The interview room uses LiveKit React components and a UI state machine for speaking, answer readiness, recording, processing, and report generation.')
subsection('4.3','Backend Architecture','FastAPI defines Pydantic request models, session lifecycle routes, invitation routes, recruiter history and scheduling routes, share-link routes, and report retrieval. `backend/app/interview/agent.py` runs a separate LiveKit Agents worker. It requests structured JSON from Groq, handles speech through configured plugins, evaluates each response, calculates report scores and recommendation locally, then calls the completion API. The API also creates participant JWTs and dispatches the agent to the room.')
subsection('4.4','Database Architecture','Two primary entities are persisted: scheduled_interviews and interview_sessions. A scheduled interview may reference one interview session; the session optionally references its scheduled parent. Both records hold serialized setup and report JSON; scheduled rows also hold candidate name/email and invitation token. A legacy `password_hash` column and `admin_sessions` table remain in schema but current routes do not use them for access control. SQLite initialization performs an in-place migration to add report-share-token columns. Supabase schema uses UUIDs, JSONB, foreign key, indexes, and enabled RLS; server access uses the secret key.')
subsection('4.5','External Integrations','LiveKit Cloud supplies realtime media transport, room access tokens, and agent dispatch. Groq supplies LLM-based question generation, per-answer evaluation, report narrative, and configured STT integration. Cartesia can supply TTS when `INTERVIEW_TTS_PROVIDER=cartesia` and the server API key and voice ID are present; default model is `sonic-3`. Optional Gnani, ElevenLabs, and LiveKit Inference paths are present. Supabase is optional persistent storage. Provider availability and account-level configuration are external operational dependencies.')
subsection('4.6','Data Flow Overview','Recruiter or candidate submits configuration to FastAPI; FastAPI persists an interview session and dispatches an agent. For a scheduled invitation, the candidate link is checked against the invitation token and schedule before a session is created or reused. The browser requests a LiveKit JWT and connects to the room. Candidate readiness and interview state use reliable LiveKit data messages; audio travels through the room. The worker generates each question, transcribes/evaluates spoken answers, builds the report, and POSTs it to the completion endpoint. The API persists report JSON and returns history/share-link data on later requests.')
doc.add_picture(str(DIAGRAM),width=Inches(6.85)); cap=doc.add_paragraph('Figure 1. Verified InterviewOS service and data-flow overview.'); cap.alignment=WD_ALIGN_PARAGRAPH.CENTER; cap.paragraph_format.keep_with_next=True
flow_note='Architecture flow: (1) Browser sends configuration and recruiter actions to FastAPI over JSON. (2) The API stores session data and issues a LiveKit room token or dispatches the agent. (3) Browser and agent exchange voice and state through the LiveKit room. (4) The agent uses Groq and the selected speech service. (5) The API stores the completed report in SQLite or Supabase.'
pdoc(flow_note); par(flow_note)
story.append(Spacer(1,4)); story.append(Image(str(DIAGRAM),width=6.75*inch,height=6.75*inch*760/1800)); story.append(Paragraph('Figure 1. Verified InterviewOS service and data-flow overview.',pdf_styles['SmallFRS']))

# 5. FUNCTIONAL REQUIREMENTS
top(5,'FUNCTIONAL REQUIREMENTS')
par('Requirements below describe observed behavior in the current source. Acceptance criteria define observable outcomes for the implemented scope; they are specifications and are not claims that automated acceptance tests have been executed.')

modules=[
('5.1','Screening Configuration and Instant Session','Configure an on-demand screening and create the session that starts the interview.','Let a user tailor a voice screening to a role without recruiter scheduling.','User/candidate; recruiter may also launch.','Home route is available and API is reachable.','Submit screening configuration.','Validate required role/domain and API ranges; save a session; dispatch the agent; return session ID; navigate to room.','Session record and interview room.','Domain and role text fields; difficulty chips; topic pills/input; question-count chips; live summary; Create AI screening button; recruiter portal link.','Domain/role required in UI; API domain/role 1-120 chars, difficulty 1-40 chars, topics at most 20, questions 1-10.','Display generic service failure; API returns 503 when LiveKit dispatch fails; persisted session may exist after dispatch failure.','Session exists and browser navigates to room when creation succeeds.'),
('5.2','Recruiter Scheduling and Candidate Invitation','Collect candidate details and configuration, create a scheduled record, and present a unique URL.','Enable invitation-only scheduled participation through an individual link.','Recruiter/admin; candidate.','Recruiter opens `/admin`; no login is requested.','Submit required candidate and interview form.','Normalize candidate name/email; require timezone-aware schedule; store scheduled row and random invitation token; return token to client. Candidate URL resolves invitation details.','Copyable `/invite/:token` URL and scheduled history entry.','Candidate name/email/date-time/role/domain/focus topics/difficulty/question count; Create invitation link; copy control; candidate invitation landing page.','Required browser fields; server name 1-120, email 3-254, valid timezone-aware schedule, and nested InterviewSetup validation. Link opens 10 minutes before schedule.','Unavailable token returns 404; too-early join 403; completed join 409; agent dispatch failure 503.','Scheduled interview is stored; invite remains joinable according to schedule/status.'),
('5.3','Live Voice Interview and Answer Capture','Run a sequential voice interview through LiveKit with clear interview-state controls.','Ask configured role-specific questions and capture spoken answers for evaluation.','Candidate; AI interviewer worker; LiveKit.','A valid session and LiveKit token are loaded; candidate grants microphone permission.','Candidate joins room and acknowledges readiness; worker begins question generation.','Generate one question at a time; synthesize speech; broadcast state; enable microphone only while recording; accept start/stop, repeat and complete messages; transcribe and evaluate answer; move to next question or completion.','Question text, spoken audio, state updates, per-question result, and final completion state.','AI interviewer visual, state copy, question counter/text, Start Answering, Stop Answering, Repeat question, Complete Interview; room audio renderer.','Only recording state enables microphone; question count follows saved setup; repeat is available while ready; controls disabled in processing/speaking states.','Connection/setup failure displays initialization error; provider timeout/failure may trigger fallback or explicit failed report state; empty transcript is recorded without substantive assessment.','Answer evaluation is appended; after the configured final question, candidate may complete and generate report.'),
('5.4','Assessment and Report Generation','Calculate per-question and summary assessment, save it, and show the candidate report.','Provide explainable screening information for recruiter review.','AI interviewer worker; candidate; recruiter/admin.','Interview questions have been processed and worker receives Complete Interview.','Candidate selects Complete Interview after final question.','Derive scores from substantive answer evaluations; request narrative strengths/weaknesses/feedback; use fallback narrative if LLM synthesis fails; apply deterministic recommendation rules; persist report via API.','Report JSON with overall, role skills/technical and communication scores, recommendation, feedback, strengths, weaknesses, and question results.','Report progress state; report loading/long-wait/error states; score cards; recommendation; strengths/areas; expandable question answer and feedback.','Scores bounded 0-100; no substantive answer yields zero scores, empty strengths, specific weakness/feedback, and NO HIRE. Final recommendation is system-generated screening aid.','Report view polls session for up to 90 seconds; API save retries are bounded; failure is surfaced as report unavailable.','Completed report is saved to session and scheduled parent where applicable.'),
('5.5','Recruiter History and Full Report Review','Load scheduled interviews and instant sessions, expose current status, and expand stored reports.','Retain recruiter-visible interview records and detailed report content across refreshes.','Recruiter/admin.','Dashboard can reach API and configured storage.','Open dashboard or select Refresh history.','Fetch scheduled interview list and instant-session list; render records and report summaries; toggle complete report view.','Two history lists with candidate, setup, status, date/time, score, and full report when expanded.','Scheduled interview history; instant screening history; refresh; View/Hide complete report; report details by question.','Reports shown only when report object exists; empty state for each list; history sort is newest schedule/creation first.','API failure displays loading error text; persistent data depends on same database configuration and durable storage.','Stored records remain available after browser refresh and API restart if storage persists.'),
('5.6','Read-only Report Sharing','Create or reuse a token URL for a completed report and render its content publicly as read-only.','Allow recruiter to share assessment details without creating recipient accounts.','Recruiter/admin; recipient.','Report exists and share endpoint can access its record.','Recruiter selects Copy share link.','Create or reuse unguessable report token; build `/shared-report/:token`; endpoint resolves scheduled or instant record and returns report content.','Clipboard URL and read-only assessment page.','Copy share link; banner link field; shared report header, candidate assessment, score, recommendation, feedback, strengths, weaknesses, and all Q/A evaluations.','Share token only available after report exists; token must match a stored report.','Missing token/report returns 404 and “Report unavailable”; clipboard failure instructs manual copy.','Recipient can view report in read-only form while token and record remain available.'),
]
frs=[]
reqrows=[
('FR-001','Configure instant screening','The setup screen SHALL collect domain, role, difficulty, optional focus areas, and question count and submit a session request.','User','Domain, role, difficulty, topics, question count','Validate and POST `/api/interview/session`; API stores session and dispatches interviewer.','Session ID; navigate to `/room?session_id=...`.','High','Given valid fields and available services, a session is created and the room route opens.'),
('FR-002','Validate setup limits','The API SHALL enforce configured string and list limits for screening input.','API','InterviewSetup JSON','Pydantic validates domain/role 1-120, difficulty 1-40, topics <=20, question count 1-10.','Valid request proceeds; invalid request returns 422.','High','Boundary-valid inputs pass and out-of-range inputs are rejected with 422.'),
('FR-003','Add and remove focus areas','The setup UI SHALL add a non-empty topic on Enter, avoid duplicates, and allow a topic pill to be removed.','User','Topic text or remove action','Update local topic array.','Selected topics appear in payload and summary count.','Medium','Added topic appears once; removed topic is absent on submit.'),
('FR-004','Create scheduled interview','The API SHALL persist candidate, schedule, setup, and a unique invitation token.','Recruiter/admin','Name, email, timezone-aware date/time, setup','Validate nested fields; create scheduled row with random URL-safe token.','Scheduled record and invitation token.','High','Valid request creates one scheduled entry and token; invalid schedule is rejected.'),
('FR-005','Copy invitation link','The recruiter UI SHALL display and copy the generated candidate invitation URL.','Recruiter/admin','Returned invite token','Construct same-origin `/invite/:token` URL and write it to clipboard.','Candidate invitation URL; copied status or manual-copy error.','High','Displayed URL resolves to the invitation and copy action writes that URL.'),
('FR-006','View invitation','The API/UI SHALL resolve a token to candidate display name, scheduled time, role, domain, and status.','Candidate','Invitation token in route','Look up scheduled record and expose invitation summary.','Candidate invitation page.','High','Known token renders fields; unknown token shows unavailable state.'),
('FR-007','Enforce invitation join window','The API SHALL reject joins earlier than 10 minutes before scheduled time and reject completed interviews.','Candidate','Invitation token and current server time','Check status and scheduled time; reuse existing active session or create and dispatch one.','Session ID or 403/409/503 response.','High','Join is permitted at/after opening threshold; early and completed cases are rejected.'),
('FR-008','Issue LiveKit participant token','The API SHALL return a room JWT and configured LiveKit URL for an existing session.','Candidate browser','Session ID and optional participant name','Load session; validate server credentials; sign room-join grant.','Token and LiveKit URL.','High','Valid session returns scoped room token; missing credentials produce a clear server error.'),
('FR-009','Generate sequential questions','The agent SHALL generate and deliver one role/domain/difficulty/focus-area question at a time until configured count.','AI interviewer','Setup and interview state','Request structured question from Groq; validate answer; retry once and use role fallback when invalid.','Question text and question number/count state.','High','Question index advances once after evaluation and total matches setup.'),
('FR-010','Record spoken answer','The room SHALL enable candidate microphone only in RECORDING and transmit start/stop actions reliably.','Candidate','Microphone audio and control actions','Toggle room microphone based on state; send reliable data messages; transcribe final response.','Transcript and processing state.','High','Mic is disabled outside recording; start/stop transitions appear in room state.'),
('FR-011','Repeat current question','The candidate SHALL be able to replay the current question while ready to answer.','Candidate','Repeat question action','Send repeat message; agent speaks same question without advancing index.','Repeated audio/question state.','Medium','Repeat does not increment question number or replace current question.'),
('FR-012','Evaluate answer','The agent SHALL evaluate each captured answer for role-relevant quality and store score, feedback, and competency data.','AI interviewer','Question and transcript','Request structured evaluation; normalize score and store question result.','Per-question score and feedback.','High','Each processed question is represented in final results; empty transcript is not misrepresented as a substantive answer.'),
('FR-013','Generate final report','The agent SHALL produce a report with calculated summary scores, recommendation, narrative, and question details.','AI interviewer','Question evaluation records','Calculate averages from substantive answers; synthesize narrative; use deterministic fallback/rules.','Report object and completion state.','High','Report schema contains summary fields and question results; all-empty case follows specified zero/NO HIRE behavior.'),
('FR-014','Persist completed report','The API SHALL persist completed report JSON and completion status to session and linked scheduled record.','Agent/API','Session ID and report JSON','Update SQLite or Supabase rows and completion timestamps.','Retrievable completed session/history entry.','High','Refresh and API restart with same persistent database retain the report.'),
('FR-015','View candidate report','The report route SHALL retrieve and display saved report data for its session ID.','Candidate','Session ID query parameter','Poll session endpoint while report is pending, up to 90 seconds.','Scores, recommendation, narrative, strengths/weaknesses, question details, or failure message.','High','Saved report renders; missing ID/404/timeout produces a visible failure state.'),
('FR-016','Load recruiter history','The dashboard SHALL list scheduled interviews and instant sessions from storage.','Recruiter/admin','Dashboard route','Request two history endpoints; render status, candidate/setup/date, score, report availability.','Separate scheduled and instant history sections.','High','Persisted records are present after browser refresh; empty collections show explicit empty states.'),
('FR-017','Expand full report in history','The dashboard SHALL allow the recruiter to expand and collapse the stored full report for either record type.','Recruiter/admin','Record report and toggle action','Render overall score, recommendation, feedback, strengths, weaknesses and per-question details.','Expanded/collapsed report panel.','High','Every report field and question result returned by API is available for recruiter review.'),
('FR-018','Create or reuse report share URL','The share endpoint SHALL create or return the stored token for a completed scheduled or instant report.','Recruiter/admin','Record ID','Verify record and report; persist URL-safe token if absent.','Share token.','High','Completed report returns stable token; absent record/report returns 404/409.'),
('FR-019','View shared report','The shared report endpoint/UI SHALL return and render a read-only report for a valid token.','Recipient','Report share token','Resolve scheduled or instant token and return supported report metadata.','Read-only assessment page.','High','Valid link renders report and question details; invalid link displays unavailable message.'),
('FR-020','Display current state and question progress','The room SHALL show interview state, question count, AI visual state, and contextual controls.','Candidate','LiveKit reliable data messages','Map worker states to visual text and available controls.','Accessible live state and interview progress UI.','Medium','State changes update UI and disable controls outside valid state.'),
('FR-021','Handle provider/report fallback','The agent SHALL use configured speech provider, fallback path when configured provider is unavailable, and report narrative fallback when report LLM fails.','AI interviewer/operator','Environment configuration/provider response','Select provider at startup; bound question speech and report narrative waits; log failures.','Speech output, fallback narrative, or visible report failure.','Medium','A narrative LLM failure can still save evaluated results and fallback text.'),
]
for mi,(num,name,desc,obj,actors,pre,trig,logic,out,ui,val,err,post) in enumerate(modules):
    heading(f'{num} {name}',2)
    label_block([('Module Description',desc),('Module Objective',obj),('Actors/User Roles',actors),('Preconditions',pre),('Trigger',trig),('Input Requirements','See listed fields and the related requirements below.'),('Processing Logic',logic),('Output Requirements',out),('UI Components and Interactions',ui),('Validation Rules',val),('Exception and Error Handling',err),('Postconditions',post)])
    matches=[r for r in reqrows if (mi==0 and r[0] in ['FR-001','FR-002','FR-003']) or (mi==1 and r[0] in ['FR-004','FR-005','FR-006','FR-007']) or (mi==2 and r[0] in ['FR-008','FR-009','FR-010','FR-011','FR-012','FR-020']) or (mi==3 and r[0] in ['FR-013','FR-014','FR-015','FR-021']) or (mi==4 and r[0] in ['FR-016','FR-017']) or (mi==5 and r[0] in ['FR-018','FR-019'])]
    heading('Functional Requirement Specifications',3)
    for r in matches:
        frs.append(r)
        table(['Field','Description'],[( 'Requirement ID',r[0]),('Requirement Name',r[1]),('Description',r[2]),('Actor',r[3]),('Input',r[4]),('Processing',r[5]),('Output',r[6]),('Priority',r[7]),('Acceptance Criteria',r[8])],[1.45,5.55],8)

# 6. UI specs
top(6,'USER INTERFACE SPECIFICATIONS')
screens=[
('UI-001','Screening Setup','Configure an instant screening.','`/` home route.','Responsive InterviewOS header, hero, configuration form, screening brief panel.','Domain, target role, difficulty, focus-area entry, question count.','Create AI screening; recruiter portal link.','Selecting chips updates summary; Enter adds a topic; submit creates session and navigates to room.','Domain/role required; creation failure displays generic alert.','Session ID and interview room.'),
('UI-002','Recruiter Dashboard','Schedule invitations and review saved activity.','`/admin` direct route or home portal link.','Recruiter header; scheduling card and candidate link panel; scheduled and instant history sections.','Candidate name/email/date-time, target role, domain, focus areas, difficulty, question count.','Create invitation link; copy invitation; refresh history; view/hide report; copy share link.','On successful scheduling it shows a URL and loads updated history; reports expand inline.','Required browser inputs; API error displayed; clipboard errors ask manual copy.','Invitation URL, history items, full report panels.'),
('UI-003','Candidate Invitation','Show invitation details and permit joining.','`/invite/:token`.','Secure interview header, invitation hero, centered detail card.','No user-entered fields.','Join interview.','Loads invite by token; displays name, role/domain, scheduled time; navigates to room after join.','Loading and unavailable states; join button disabled for completed invite or while joining; too-early API response shown.','Interview room session or visible error.'),
('UI-004','Live Interview Room','Conduct real-time voice assessment.','`/room?session_id={id}`.','Dark room layout, AI interviewer visuals, state and question content, progress/control area.','Browser microphone permission; voice response.','Start Answering, Stop Answering, Repeat question, Complete Interview.','Mic enabled only for recording; states and question number update from room data; repeat replays question.','Connecting spinner; initialization error; controls limited to valid state; report generation indicator.','Completed assessment redirects/disconnects to report route.'),
('UI-005','Candidate Screening Report','Present completed assessment to candidate.','`/report?session_id={id}`.','Light loading/error screens followed by dark report view, scorecards, narrative, competency lists, question cards.','Session ID query parameter.','Expand/collapse each question result.','Poll session endpoint while report is unavailable; show report when saved.','Missing ID/404/time limit shows inability-to-load state; long wait receives separate message.','Summary scores, recommendation, feedback, strengths/weaknesses, per-question score/answer/feedback.'),
('UI-006','Shared Read-only Report','Display a report to anyone with its share token.','`/shared-report/:token`.','Light InterviewOS page and assessment card.','Share token route parameter.','No report mutations; page can be copied/shared externally by recipient.','Fetch token endpoint and display summary and all question results.','Loading state; invalid token displays Report unavailable and API error.','Candidate name, role/domain, score, recommendation, feedback, strengths, weaknesses, question details. Scheduled response includes candidate email in current API contract.'),
('UI-007','Private Access Information','Direct candidates toward recruiter invitation.','`/private`.','Interview portal header, invitation-only hero, informational card.','None.','Open candidate link externally.','Displays that interview access is invitation-only.','No interactive access form.','Instruction to open recruiter-provided link.'),
]
for s in screens:
    heading(f'{s[0]} {s[1]}',2)
    table(['Specification','Current behavior'],list(zip(['Screen ID','Screen Name','Screen Purpose','Navigation Path','Layout Description','Input Fields','Available Actions','Interaction Behavior','Validation and Error States','Expected Output'],s)),[1.5,5.5],8)
par('Visual evidence note: the previously supplied HR email/password sign-in screenshot shows a login form that is not present in the current React router or `/admin` component. It is treated as an earlier design reference; this FRS describes active source behavior. The current recruiter dashboard opens without sign-in.')

# 7. Use cases
top(7,'USE CASE SPECIFICATIONS')
ucs=[
('UC-001','Create and complete instant screening','User/candidate','Groq, LiveKit, API','Home setup screen is available; required services are configured.',['Enter domain and role.','Choose difficulty, focus areas, and question count.','Select Create AI screening.','API persists session and dispatches interviewer.','Browser receives session ID and connects to room.','Candidate permits microphone; agent asks questions sequentially.','Candidate starts/stops each answer and may repeat the question.','After final answer, candidate selects Complete Interview.','Agent creates and saves report; browser displays report.'],['Optional focus areas may be empty.','Invalid setup is rejected.','Speech service fallback can be used when configured.'],['Session dispatch failure returns service error.','Room/network loss may interrupt the interview.','Report save or retrieval failure displays an error state.'],'Completed session and saved report, when API persistence succeeds.'),
('UC-002','Schedule candidate invitation','Recruiter/admin','FastAPI, SQLite/Supabase','Recruiter dashboard is reachable.',['Enter candidate details and schedule.','Set role and domain; optionally set focus areas; choose difficulty and question count.','Select Create invitation link.','API validates and stores invitation.','Dashboard displays generated link.','Recruiter copies and sends link using an external channel.'],['Invalid/missing fields are rejected.','History may not refresh if API is unavailable.'],['API returns validation or service error; user can correct or retry.'],'Invitation row and unique candidate URL are available.'),
('UC-003','Join scheduled interview','Candidate','FastAPI, LiveKit, agent worker','Candidate has unique link; current time is within opening window; record incomplete.',['Open invitation URL.','Review candidate name, role/domain, scheduled time.','Select Join interview.','API verifies token/time/status and creates or reuses session.','Browser obtains room token and connects.','Interview proceeds as in UC-001.'],['Before opening threshold, API rejects join with 403.','Active session is reused when a session ID already exists.'],['Unknown token gives unavailable; completed interview gives 409; dispatch failure gives 503.'],'Candidate joins one interview session; completed report is linked to scheduled record.'),
('UC-004','Review recruiter history and full report','Recruiter/admin','FastAPI, persistence layer','Records are present in configured database.',['Open `/admin` or select Refresh history.','Dashboard requests scheduled and instant history.','Review candidate/date/status/score.','Select View complete report.','Review summary and question-specific details.'],['Empty history shows empty-state text.','Reports can be expanded/collapsed independently.'],['Load failure appears as dashboard error; check configured DB/API.'],'Recruiter sees current persisted records and report detail.'),
('UC-005','Share completed report','Recruiter/admin and recipient','FastAPI, browser clipboard','Completed report exists.',['Recruiter selects Copy share link.','API creates or reuses report token.','Dashboard constructs and copies shared URL.','Recipient opens URL.','Shared page fetches and renders report.'],['Clipboard unavailable requires manual copy.','Existing token is reused.'],['Nonexistent record/report returns error; invalid token returns report unavailable.'],'Recipient has read-only access while share URL is valid and active.'),
]
for u in ucs:
    heading(f'{u[0]} {u[1]}',2)
    table(['Field','Description'],[( 'Use Case ID',u[0]),('Use Case Name',u[1]),('Primary Actor',u[2]),('Secondary Actors',u[3]),('Preconditions',u[4]),('Main Flow','\n'.join(f'{i+1}. {x}' for i,x in enumerate(u[5]))),('Alternative Flow','\n'.join(u[6])),('Exception Flow','\n'.join(u[7])),('Postconditions',u[8])],[1.5,5.5],8)

# 8 NFR
top(8,'NON-FUNCTIONAL REQUIREMENTS')
nfr=[
('8.1 Performance','Verified behavior','The report page polls approximately every 1.8 seconds and stops after 90 seconds. Final narrative generation is bounded to 15 seconds; configured TTS question delivery has a timeout. No system-wide response-time SLA or load benchmark is defined.'),
('8.2 Security','Verified behavior and limitation','LiveKit room credentials are issued as signed JWTs and API secrets remain server-side by design. Invitation/report tokens are random URL-safe bearer credentials. The recruiter dashboard, history, direct session creation, session read, token generation, completion, and shared report routes have no identity-based authentication in the current code. Public report links do not expire or have revocation. Scheduled shared-report responses include candidate email. Supabase RLS is enabled in schema, but API uses service secret and implements application authorization itself; the current admin helper is a no-op.'),
('8.3 Scalability','Verified behavior and target','FastAPI and agent worker are separate deployable processes; Supabase can support external persistent storage. No load limits, concurrency target, or horizontal-scaling validation is documented. Proposed target: define and validate simultaneous interview capacity before production use.'),
('8.4 Reliability and Availability','Verified behavior and limitation','Agent report save retries are bounded; report narrative has a fallback; question generation and speech paths contain fallback/error behavior. SQLite is the default. Durable history across host replacement requires persistent volume or Supabase. No availability SLA, backup policy, or disaster recovery procedure is specified.'),
('8.5 Usability and Accessibility','Verified behavior','The UI provides loading, error, progress and empty states, labeled input controls, state-aware buttons, and live status text. The interview state region uses polite live announcements. A formal WCAG audit, keyboard-only audit, and screen-reader acceptance assessment are not documented.'),
('8.6 Maintainability','Verified behavior','Frontend, API, agent worker, and SQL schema are separated into distinct modules. Environment variables control providers and storage. Project tests exist, but this specification generation did not execute them. No coverage target or formal API versioning policy is documented.'),
('8.7 Compatibility','Verified behavior and target','Local setup documentation targets Windows 10/11, Python 3.11, Node.js 20+, and a modern browser supporting WebRTC/microphone permissions. CORS allows configured localhost and project Vercel origins; optional tunnel origins are configuration-dependent. No browser/version support matrix is defined.'),
('8.8 Data Integrity','Verified behavior','SQLite uses transactions per database context; unique indexes protect invitation and report share tokens; Supabase uses UUID keys and a foreign-key relation. Reports are stored as JSON. No immutable audit log, idempotency key, or concurrency locking guarantee for duplicate invitation joins is specified.'),
('8.9 Privacy and Compliance','Verified behavior and gap','Candidate name, email for scheduled records, setup, transcript/answers, assessments, and report content are stored and can be shared. No retention duration, consent capture, deletion workflow, data residency statement, or compliance certification is evident in source. These are open requirements for a real hiring deployment.'),
]
table(['Category','Classification','Requirement / observed condition'],nfr,[1.35,1.45,4.2],8)
par('Classification key: “Verified behavior” describes behavior present in the reviewed implementation. “Target” and “gap” label requirements or operational decisions that are not yet established as implemented capabilities.')

# 9 DATA
top(9,'DATA REQUIREMENTS')
subsection('9.1','Data Inputs','Instant screening: domain, role, difficulty, topics, question count. Scheduled screening additionally collects candidate name, candidate email, and timezone-aware scheduled time. During interviewing, the system receives LiveKit room events, spoken audio/transcripts, and agent evaluation outputs. Runtime provider settings and secrets are environment inputs.')
subsection('9.2','Data Outputs','Invitation token/URL; session identifier; LiveKit JWT/URL; question text and audio; interview state messages; per-question evaluations; final report JSON; recruiter history records; and read-only shared-report payloads. Shared scheduled report payload currently returns candidate email as well as name, schedule, setup, and report.')
subsection('9.3','Data Models','InterviewSetup: domain, role, difficulty, topics list, num_questions. ScheduledInterviewRequest: candidate_name, candidate_email, scheduled_at, setup. Interview session representation: id, candidate_name, setup, status, report and report share token. Report data includes overall_score, technical_score, communication_score, strengths, weaknesses, final_feedback, recommendation, and question_results. A question result includes question number/text, answer, evaluation/feedback, score, and competency attributes as generated by the worker.')
subsection('9.4','Database Entities','`scheduled_interviews`: ID, invite token, candidate name/email, legacy nullable password hash, scheduled time, setup JSON, status, session ID, report JSON, share token, creation/start/completion timestamps. `interview_sessions`: ID, optional scheduled interview ID, candidate name, setup JSON, status, report JSON, share token, creation/completion timestamps. `admin_sessions`: token, expiry, creation timestamp; retained in schema but not used by current authentication routes.')
subsection('9.5','Entity Relationships','One scheduled interview can be associated with one created session through the session’s optional `interview_id` and the scheduled row’s `session_id`. The Supabase schema declares `interview_sessions.interview_id` as a foreign key to scheduled_interviews with `ON DELETE SET NULL`. Instant sessions have no scheduled parent. Reports are embedded as JSON in both session and scheduled parent on completion.')
subsection('9.6','Data Validation','Pydantic validates setup lengths, topic count, question count, candidate name/email lengths, and scheduled time timezone. UI additionally requires domain and role, and topic input ignores blank entries and duplicate topics. Email syntax is constrained by input type and length, but backend model only enforces string length; robust email syntax validation is not evidenced.')
subsection('9.7','Data Retention and Management','No automatic retention or deletion process is implemented. SQLite defaults to `interviewos.db` at project root unless `DATABASE_PATH` is configured. SQLite survives process restarts on the same persistent disk. Supabase is activated when both URL and secret key are present. Container filesystem replacement can erase SQLite data unless a persistent volume is attached. Share tokens are stored with records and remain stable once created; no expiry/revoke endpoint is present.')
table(['Entity','Primary key','Important fields','Relationships / notes'],[
('scheduled_interviews','id (UUID text)','invite_token unique; candidate_name/email; scheduled_at; setup_json; status; session_id; report_json; report_share_token unique; timestamps','Optional one-session association; legacy password_hash unused.'),
('interview_sessions','id (UUID text)','interview_id; candidate_name; setup_json; status; report_json; report_share_token; timestamps','Scheduled parent optional; null for instant screening.'),
('admin_sessions','token','expires_at; created_at','Legacy schema entity; not used by current access control.'),
],[1.25,1.0,2.65,2.1],7.5)

# 10 external interfaces
top(10,'EXTERNAL INTERFACE REQUIREMENTS')
subsection('10.1','User Interfaces','The browser UI uses React routes listed in Section 4.2. Candidate voice access depends on browser microphone permission and WebRTC support. Recruiter and report recipient pages use standard browser clipboard/navigation behavior where applicable.')
subsection('10.2','Software Interfaces','The frontend API client communicates with FastAPI using JSON over HTTP. The API uses SQLite locally or Supabase PostgREST over HTTPS. LiveKit SDK/API provides WebRTC room connection, participant JWTs, and agent dispatch. Environment variables select provider endpoints and credentials.')
subsection('10.3','API Interfaces','The FastAPI service exposes JSON endpoints. See Appendix 16.3 for the endpoint inventory and request/response purpose. Validation errors use HTTP 422; common domain errors include 403 for early invitation, 404 for unknown record/token, 409 for completed/no-report state, 500 for missing LiveKit server credentials, and 503 for agent dispatch unavailability.')
subsection('10.4','Hardware Interfaces','No dedicated hardware integration is present. Candidate device microphone and speakers/headphones are accessed through browser media APIs and LiveKit. Webcam video is disabled in the LiveKitRoom configuration.')
subsection('10.5','Third-Party Integrations','LiveKit Cloud; Groq; configurable Cartesia (Sonic 3 default model), Gnani, ElevenLabs, and LiveKit Inference speech services; and optional Supabase. The exact runtime provider depends on worker environment settings and installed plugins. API credentials must remain server-side.')
table(['Interface','Purpose','Direction / data','Configuration'],[
('LiveKit','Realtime interview room, participant token, agent dispatch','Browser and worker publish/receive audio and reliable room data; API signs JWT and dispatches worker.','LIVEKIT_URL, LIVEKIT_API_KEY, LIVEKIT_API_SECRET, LIVEKIT_AGENT_NAME'),
('Groq','Question generation, answer evaluation, report narrative; STT path','Worker sends prompts/audio through plugin; receives generated text/structured JSON or transcription.','GROQ_API_KEY, optional GROQ_LLM_MODEL'),
('Cartesia','Optional configured TTS, including account voice ID','Worker sends question text for speech synthesis.','INTERVIEW_TTS_PROVIDER=cartesia, CARTESIA_API_KEY, CARTESIA_VOICE_ID, optional model/language'),
('Gnani / ElevenLabs / LiveKit Inference','Alternative speech providers','Worker exchanges speech text/audio with selected provider.','Provider-specific environment keys/settings'),
('Supabase','Optional persistent PostgreSQL storage through PostgREST','API reads/writes records and JSON.','SUPABASE_URL and SUPABASE_SECRET_KEY together'),
],[1.45,1.55,2.3,1.7],7.5)

# 11 business rules
top(11,'BUSINESS RULES AND VALIDATION')
business=[
('BR-001','A screening setup must include non-empty domain and role; API accepts 1-120 characters for each.'),
('BR-002','Difficulty accepts 1-40 characters at the API. UI presents Beginner, Intermediate, and Advanced options.'),
('BR-003','API accepts at most 20 focus topics. The setup UI ignores blank topic additions and does not add an exact duplicate.'),
('BR-004','API question count range is 1-10. Instant and scheduled UI offers 3, 5, 7, or 10 questions; instant default is 5; recruiter form default is 3.'),
('BR-005','The interviewer generates questions sequentially and advances after answer processing; the total follows the saved num_questions value.'),
('BR-006','Current agent source fixes interview question language to English; older README language-mode claims are not implemented by current source.'),
('BR-007','A scheduled interview is joinable from 10 minutes before its scheduled time. Earlier join attempts return 403.'),
('BR-008','A completed scheduled interview cannot be started again and returns 409. A link can reuse its existing session while the interview remains active.'),
('BR-009','Final overall score is the rounded average of substantive answer scores; role skills/technical score is derived from technical depth; communication score is averaged from evaluated communication scores. Values are normalized to 0-100.'),
('BR-010','Recommendation thresholds: STRONG HIRE requires overall >=85, technical >=85, communication >=75, and lowest answer >=70. HIRE requires overall >=70, technical >=70, communication >=60, and lowest answer >=40. Otherwise overall >=50 yields CONSIDER; lower yields NO HIRE.'),
('BR-011','If no substantive answer is recorded, scores are zero, strengths are empty, the report states assessment could not be made, and recommendation is NO HIRE.'),
('BR-012','Report share links are read-only capability links. They are created only after a report exists, use URL-safe random tokens, and have no current expiry/revocation control.'),
('BR-013','A scheduled candidate invitation uses a unique random token; the candidate does not enter a separate password.'),
('BR-014','The report is decision support. Final hiring disposition is a recruiter/human responsibility; no automatic offer/reject action is executed.'),
]
table(['Rule ID','Business rule'],business,[.8,6.2],8)

# 12 Error handling
top(12,'ERROR HANDLING AND EXCEPTION MANAGEMENT')
table(['Failure type','Current behavior','Recovery / limitation'],[
('Input validation','Browser required attributes and FastAPI/Pydantic constraints reject invalid values; API commonly returns 422.','Correct fields and resubmit. Backend email check is length-based rather than full syntax verification.'),
('Authentication / authorization','Application authentication is not implemented for recruiter/API routes. Invitation and report access use bearer tokens.','No login recovery flow exists. Secure deployment boundary is an operational responsibility; this is a material limitation.'),
('Invitation access','Unknown token 404; too-early join 403; completed interview 409.','Candidate can retry after opening time. Completed invitation cannot rejoin.'),
('Agent dispatch / LiveKit config','Dispatch exception is logged and API returns 503. Missing LiveKit token credentials can return 500.','Verify API/worker configuration and service availability; create/retry a session as appropriate.'),
('Speech / transcription','Worker has provider selection, bounded TTS delivery, and fallback paths; a blank transcript is represented without substantive evaluation.','Provider-specific outage behavior varies; some provider failures may end the question/session.'),
('LLM question/evaluation/report','Question text is validated and retried once before fallback; narrative report may fall back to per-question data.','Numeric scores/recommendation are derived locally from available evaluations; narrative is explicitly marked fallback when unavailable.'),
('Database / persistence','API storage errors may prevent create, load, or save. Default SQLite database is local; Supabase calls have a 15-second HTTP timeout.','Check logs, DB configuration, and volume. No user-facing automated repair/backup workflow is implemented.'),
('Report retrieval','Candidate page polls about 1.8 seconds up to 90 seconds; 404 or elapsed timeout shows inability-to-load screen.','Keep page open while preparing; contact recruiter if report remains unavailable. Recruiter history refresh can reload records.'),
('Clipboard / network','Copy action catches clipboard errors and asks user to copy manually; API load failures show route-level error messages.','Retry or manually copy; restore network/API and refresh.'),
('Unexpected room disconnect','LiveKit disconnection navigates to report route for the session.','Report route polls persisted session; if no saved report, user sees unavailable/error state.'),
],[1.25,3.1,2.65],7.6)

# 13 Traceability
top(13,'REQUIREMENTS TRACEABILITY MATRIX')
par('Status labels reflect source inspection only: Implemented means the code path is present; Partial means implementation exists with a material security/operational limit; Proposed is reserved for future requirements. This matrix does not mean a test has passed.')
modmap={'FR-001':'Setup / instant','FR-002':'Setup / instant','FR-003':'Setup / instant','FR-004':'Scheduling / invite','FR-005':'Scheduling / invite','FR-006':'Scheduling / invite','FR-007':'Scheduling / invite','FR-008':'Voice interview','FR-009':'Voice interview','FR-010':'Voice interview','FR-011':'Voice interview','FR-012':'Voice interview','FR-013':'Assessment / report','FR-014':'Assessment / report','FR-015':'Assessment / report','FR-016':'History','FR-017':'History','FR-018':'Report sharing','FR-019':'Report sharing','FR-020':'Voice interview','FR-021':'Assessment / report'}
scrmap={'FR-001':'UI-001','FR-002':'UI-001','FR-003':'UI-001','FR-004':'UI-002','FR-005':'UI-002','FR-006':'UI-003','FR-007':'UI-003','FR-008':'UI-004','FR-009':'UI-004','FR-010':'UI-004','FR-011':'UI-004','FR-012':'UI-004','FR-013':'UI-005','FR-014':'UI-005','FR-015':'UI-005','FR-016':'UI-002','FR-017':'UI-002','FR-018':'UI-002','FR-019':'UI-006','FR-020':'UI-004','FR-021':'UI-004/UI-005'}
ucmap={'FR-001':'UC-001','FR-002':'UC-001','FR-003':'UC-001','FR-004':'UC-002','FR-005':'UC-002','FR-006':'UC-003','FR-007':'UC-003','FR-008':'UC-001/003','FR-009':'UC-001/003','FR-010':'UC-001/003','FR-011':'UC-001/003','FR-012':'UC-001/003','FR-013':'UC-001/003','FR-014':'UC-001/003','FR-015':'UC-001/003','FR-016':'UC-004','FR-017':'UC-004','FR-018':'UC-005','FR-019':'UC-005','FR-020':'UC-001/003','FR-021':'UC-001/003'}
trrows=[]
for r in frs:
    trrows.append((r[0],modmap[r[0]],r[3],scrmap[r[0]],ucmap[r[0]],r[8], 'Implemented' if r[0] not in ['FR-008','FR-014','FR-018','FR-021'] else 'Partial'))
table(['Requirement ID','Functional Module','User Role','UI Screen','Use Case','Acceptance Criteria','Implementation Status'],trrows,[.72,1.08,.72,.72,.75,2.3,.71],6.8)

# 14 Testing
top(14,'TESTING AND ACCEPTANCE CRITERIA')
subsection('14.1','Functional Testing Requirements','Verify request validation boundaries, instant session creation, scheduled invitation creation, link resolution, ten-minute join window, completed-invitation rejection, active session reuse, question count sequencing, repeat behavior, audio capture, evaluation persistence, report score rules, history retrieval, and report share access.')
subsection('14.2','UI Testing Requirements','Verify each route and navigation path in Section 6 at desktop and narrow viewport sizes; labels and button states; loading, error, empty and completed states; microphone-permission flow; state text updates; expandable report details; and clipboard success/fallback behavior.')
subsection('14.3','Integration Testing Requirements','Verify frontend/API payload and response compatibility; API-to-SQLite and API-to-Supabase storage selection; API-to-LiveKit dispatch/token issuance; worker room join/data messaging; Groq question/evaluation/report calls; selected TTS/STT provider; report save and retrieval; and bearer-link share response.')
subsection('14.4','Validation Testing','Exercise minimum/maximum string boundaries, topics cap, question range, malformed/missing schedule timezone, unknown invite and share tokens, early and completed invite conditions, missing session, and all-empty/substantive answer sets. Confirm exact HTTP status and UI behavior.')
subsection('14.5','Security Testing','Before real candidate deployment, validate unauthenticated dashboard and endpoints, direct session read/token access, candidate email exposure in scheduled report shares, token entropy and handling, transport security, secret storage, CORS settings, and record/share-link revocation needs. These are test areas because the implementation currently has no recruiter authentication.')
subsection('14.6','Performance Testing','Measure time to first spoken question, speech transcription/evaluation latency, report generation, database list latency, and concurrent LiveKit sessions. No numerical pass thresholds are specified in the source; project stakeholders must set them before acceptance.')
subsection('14.7','Module-level Acceptance Criteria','Each FR table defines a module-level testable condition. At minimum, setup creates a room; scheduled link enforces opening time; voice flow advances by configured count; report calculations follow BR-009 to BR-011; stored history survives restart on persistent storage; and valid report share URL renders read-only content.')
subsection('14.8','End-to-end Acceptance Criteria','A recruiter can schedule a candidate and copy an invitation link; the candidate opens it within the join window, completes the configured spoken questions, and receives a saved report; recruiter history displays the full report after refresh; recruiter copies a share link; and a recipient opens the shared report. A separate instant-screening path must also save its report to history.')

# 15 limitations
top(15,'SYSTEM LIMITATIONS AND FUTURE ENHANCEMENTS')
heading('Current Limitations',2)
for text in [
    'No admin authentication or organization-level authorization is implemented; recruiter history and several APIs are public when the service is exposed.',
    'Bearer invitation and report links have no expiration/revocation UI; a scheduled shared report API response includes candidate email.',
    'No candidate consent capture, retention schedule, deletion workflow, audit history, or compliance certification is present in the reviewed source.',
    'Provider credentials, connectivity, and quota limits are external dependencies. The code may fall back for some speech/report paths, but provider behavior can vary.',
    'Local SQLite persistence depends on retaining the same file; ephemeral hosted filesystems can lose records when replaced.',
    'No formal uptime, performance, concurrency, browser support, or accessibility compliance target is specified.',
    'Older screenshot and README language-mode descriptions do not fully match current source: `/admin` is passwordless; agent questions are currently English-only.',
]:
    p=doc.add_paragraph(style='List Bullet'); p.add_run(text); story.append(Paragraph(' - '+esc(text),pdf_styles['BodyFRS']))
heading('Future Enhancements (Proposed, Not Implemented)',2)
for text in [
    'Add organization-managed recruiter authentication and role-based authorization for history, report access, and administrative actions.',
    'Add share-link expiry and revocation, candidate-data minimization, retention/deletion controls, and explicit consent handling.',
    'Add an audit log, backups and restore procedure, and monitored database migration workflow.',
    'Define service-level targets for concurrent interviews, response latency, availability, browser support, and accessibility; then measure them.',
    'Add configurable interview language selection only after the current English-only worker behavior and provider compatibility are reconciled.',
]:
    p=doc.add_paragraph(style='List Bullet'); p.add_run(text); story.append(Paragraph(' - '+esc(text),pdf_styles['BodyFRS']))

# 16 appendices
top(16,'APPENDICES')
heading('16.1 Glossary',2)
table(['Term','Definition'],[
('Candidate invitation','Unique URL containing a token that identifies a scheduled interview.'),('Instant screening','Screening session created directly from the home setup screen without schedule record.'),('Report share token','Random URL-safe capability token used to retrieve a read-only report.'),('Question result','A single interview question with candidate transcript, score, evaluation, and feedback.'),('Recommendation','Deterministic screening label derived from assessment scores; requires human review.'),('RLS','Supabase Row-Level Security; schema enables it, while API server accesses data with secret key.'),('Persistent volume','Storage that remains available across service/container replacement.'),],[1.65,5.35],8)
heading('16.2 Supporting Diagram',2)
par('Figure 1 in Section 4.6 shows the high-level browser, API, LiveKit, worker, speech/LLM, and storage components. The arrows represent the verified control and data paths; provider-specific runtime selection is environment-dependent.')
heading('16.3 API Reference',2)
table(['Method and path','Purpose','Access / result'],[
('POST `/api/interview/session`','Create instant screening session and dispatch agent.','No auth check in current source; InterviewSetup request.'),
('GET `/api/interview/session/{session_id}`','Read session/setup/status/report.','No auth check; session representation.'),
('GET `/api/interview/session/{session_id}/token`','Issue LiveKit room token and URL.','No auth check; requires server LiveKit credentials.'),
('POST `/api/interview/session/{session_id}/complete`','Persist report and mark session/parent complete.','No auth check; report JSON.'),
('POST `/api/admin/interviews`','Create scheduled invitation.','Admin helper currently no-op; candidate/setup/schedule request.'),
('GET `/api/admin/interviews`','List scheduled interview history.','Admin helper currently no-op.'),
('GET `/api/admin/sessions`','List instant screening history.','No auth check.'),
('GET `/api/invitations/{token}`','Read invitation summary.','Bearer invitation token.'),
('POST `/api/invitations/{token}/join`','Validate schedule/status; create/reuse interview session.','Bearer invitation token.'),
('POST `/api/admin/interviews/{id}/share`','Create/reuse scheduled report token.','Admin helper currently no-op; report required.'),
('POST `/api/admin/sessions/{id}/share`','Create/reuse instant report token.','No auth check; report required.'),
('GET `/api/shared-reports/{token}`','Read report by share token.','Bearer report token; read-only UI.'),
],[2.5,2.7,1.8],7.3)
heading('16.4 Database References',2)
par('SQLite schema and migration are created in `backend/app/main.py` during API startup. Supabase schema and indexes are defined in `backend/supabase/schema.sql`. SQLite database path defaults to the project-root `interviewos.db`; `DATABASE_PATH` overrides the path. Supabase mode requires both `SUPABASE_URL` and `SUPABASE_SECRET_KEY` on the API service.')
heading('16.5 Technical Notes and Evidence Boundaries',2)
for text in [
    'Source reviewed: frontend/src/App.jsx; frontend/src/pages/InterviewSetup.jsx, AdminDashboard.jsx, CandidateInvite.jsx, InterviewRoom.jsx, InterviewReport.jsx, SharedReport.jsx, PrivateAccess.jsx; backend/app/main.py; backend/app/interview/agent.py; backend/supabase/schema.sql; README.md; DEPLOYMENT.md.',
    'The supplied HR login screenshot conflicts with current routing and active dashboard implementation. It is documented as historical/stale evidence, not current functionality.',
    'README and deployment prose contains older language-mode/provider setup statements; current code for language, provider selection, database behavior, and access control is used when there is a discrepancy.',
    'This FRS describes code paths and configured options, not successful live credentials, external account status, production deployment state, or executed tests.',
]:
    p=doc.add_paragraph(style='List Bullet'); p.add_run(text); story.append(Paragraph(' - '+esc(text),pdf_styles['BodyFRS']))

doc.save(OUT_DOCX)

def page(canvas, document):
    if document.page>1:
        canvas.saveState(); w,h=letter
        canvas.setFont('Times-Roman',8); canvas.setFillColor(colors.HexColor('#64748B'))
        canvas.drawString(.78*inch,.42*inch,'InterviewOS FRS  |  Version 1.0')
        canvas.drawRightString(w-.78*inch,.42*inch,str(document.page))
        canvas.restoreState()

pdf=SimpleDocTemplate(str(OUT_PDF),pagesize=letter,rightMargin=.78*inch,leftMargin=.78*inch,topMargin=.68*inch,bottomMargin=.67*inch,title='InterviewOS Functional Requirements Specification',author='Business Analysis and Systems Documentation')
pdf.build(story,onFirstPage=page,onLaterPages=page)
print(json.dumps({'docx':str(OUT_DOCX),'pdf':str(OUT_PDF),'requirements':len(frs),'business_rules':len(business),'use_cases':len(ucs),'screens':len(screens),'sections':16,'diagram':str(DIAGRAM)}))
