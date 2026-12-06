import React, { useEffect, useState } from 'react';
import { api } from '../api';

const initialForm = {
  candidateName: '',
  candidateEmail: '',
  scheduledAt: '',
  domain: 'Artificial Intelligence / Machine Learning',
  role: 'AI/ML Engineer',
  difficulty: 'Intermediate',
  topics: 'Python, Machine Learning, NLP',
  numQuestions: 3,
};

function ReportView({ report }) {
  const questions = report.question_results || report.question_evaluations || report.questions || [];

  return (
    <div className="mt-5 rounded-2xl border border-indigo-100 bg-indigo-50/50 p-5 text-sm text-[#334155]">
      <div className="flex gap-4 items-center">
        <b className="text-3xl text-indigo-700">{report.overall_score == null ? 'Unavailable' : `${report.overall_score}/100`}</b>
        <div>
          <b>{report.recommendation || 'Assessment complete'}</b>
          <p className="text-slate-600">{report.final_feedback}</p>
        </div>
      </div>
      <div className="grid md:grid-cols-2 gap-4 mt-5">
        <div>
          <b className="text-emerald-700">Strengths</b>
          <ul className="list-disc ml-5 mt-2">{(report.strengths || []).map((item, index) => <li key={index}>{item}</li>)}</ul>
        </div>
        <div>
          <b className="text-rose-700">Improvement areas</b>
          <ul className="list-disc ml-5 mt-2">{(report.weaknesses || []).map((item, index) => <li key={index}>{item}</li>)}</ul>
        </div>
      </div>
      {questions.map((question, index) => (
        <details key={index} className="mt-3 rounded-lg bg-white p-3">
          <summary className="cursor-pointer font-bold">
            Question {question.question_number || index + 1}: {question.evaluation_status === 'evaluation_failed' || question.evaluation?.status === 'evaluation_failed' ? 'Evaluation failed' : `${question.score ?? question.evaluation?.score ?? 0}/100`}
          </summary>
          <p className="mt-3"><b>Asked:</b> {question.question}</p>
          <p className="mt-2"><b>Answer:</b> {question.candidate_answer || question.answer}</p>
          <p className="mt-2"><b>Feedback:</b> {question.feedback || question.evaluation?.feedback}</p>
        </details>
      ))}
    </div>
  );
}

export default function AdminDashboard() {
  const [items, setItems] = useState([]);
  const [sessions, setSessions] = useState([]);
  const [form, setForm] = useState(initialForm);
  const [error, setError] = useState('');
  const [invite, setInvite] = useState('');
  const [shareUrl, setShareUrl] = useState('');
  const [expanded, setExpanded] = useState(null);
  const [copied, setCopied] = useState('');

  const load = async () => {
    try {
      const [interviews, savedSessions] = await Promise.all([
        api.get('/api/admin/interviews'),
        api.get('/api/admin/sessions'),
      ]);
      setItems(interviews.data);
      setSessions(savedSessions.data);
      setError('');
    } catch (requestError) {
      setError(requestError.response?.data?.detail || 'Could not load records.');
    }
  };

  useEffect(() => { load(); }, []);

  const update = (name, value) => setForm((current) => ({ ...current, [name]: value }));

  const copy = async (kind, url) => {
    try {
      await navigator.clipboard.writeText(url);
      setCopied(kind);
      setTimeout(() => setCopied(''), 1800);
    } catch {
      setError('Could not copy the link. Please copy it manually.');
    }
  };

  const submit = async (event) => {
    event.preventDefault();
    try {
      const response = await api.post('/api/admin/interviews', {
        candidate_name: form.candidateName,
        candidate_email: form.candidateEmail,
        scheduled_at: new Date(form.scheduledAt).toISOString(),
        setup: {
          domain: form.domain,
          role: form.role,
          difficulty: form.difficulty,
          topics: form.topics.split(',').map((topic) => topic.trim()).filter(Boolean),
          num_questions: Number(form.numQuestions),
        },
      });
      setInvite(`${window.location.origin}/invite/${response.data.invite_token}`);
      setForm(initialForm);
      await load();
    } catch (requestError) {
      setError(requestError.response?.data?.detail || 'Could not schedule the interview.');
    }
  };

  const share = async (record, kind) => {
    try {
      const endpoint = kind === 'session'
        ? `/api/admin/sessions/${record.id}/share`
        : `/api/admin/interviews/${record.id}/share`;
      const response = await api.post(endpoint);
      const url = `${window.location.origin}/shared-report/${response.data.share_token}`;
      setShareUrl(url);
      await copy(`share-${kind}-${record.id}`, url);
    } catch (requestError) {
      setError(requestError.response?.data?.detail || 'Could not create report share link.');
    }
  };

  const fields = [
    ['candidateName', 'Candidate name', 'text'],
    ['candidateEmail', 'Candidate email', 'email'],
    ['scheduledAt', 'Interview date and time', 'datetime-local'],
    ['role', 'Target role', 'text'],
    ['domain', 'Domain', 'text'],
    ['topics', 'Focus areas (comma separated)', 'text'],
  ];

  return (
    <div className="app-shell min-h-screen">
      <header className="app-header">
        <div className="brand"><span className="brand-mark">✦</span>InterviewOS</div>
      </header>
      <main className="max-w-7xl mx-auto p-5 md:p-8">
        <div role="alert" className="mb-6 rounded-xl border border-amber-300 bg-amber-50 p-4 text-sm font-medium text-amber-950">
          Public demo — use fictional candidate details only. Interview history and reports are visible to anyone who can access this demo.
        </div>
        <section className="surface p-6 mb-6 flex justify-between gap-4 items-center">
          <div>
            <div className="eyebrow">Recruiter workspace</div>
            <h1 className="text-3xl md:text-4xl mt-1 mb-1">Candidate control centre</h1>
            <p className="text-[#73799A] text-sm">Schedule interviews and review the full saved report.</p>
          </div>
          <button onClick={load} className="choice selected">Refresh history</button>
        </section>

        <div className="grid xl:grid-cols-[minmax(0,1fr)_320px] gap-6">
          <form className="surface config-card" onSubmit={submit}>
            <h2 className="card-title">Schedule candidate interview</h2>
            <p className="card-subtitle">Create an invitation link to share with the candidate.</p>
            <div className="config-grid">
              {fields.map(([name, label, type]) => (
                <label className={`field ${name === 'topics' ? 'field-wide' : ''}`} key={name}>
                  <span className="field-label">{label}</span>
                  <input required className="field-input" type={type} value={form[name]} onChange={(event) => update(name, event.target.value)} />
                </label>
              ))}
              <label className="field">
                <span className="field-label">Difficulty</span>
                <select className="field-input" value={form.difficulty} onChange={(event) => update('difficulty', event.target.value)}>
                  <option>Beginner</option><option>Intermediate</option><option>Advanced</option>
                </select>
              </label>
              <label className="field">
                <span className="field-label">Questions</span>
                <select className="field-input" value={form.numQuestions} onChange={(event) => update('numQuestions', event.target.value)}>
                  {[3, 5, 7, 10].map((count) => <option key={count}>{count}</option>)}
                </select>
              </label>
            </div>
            {error && <p className="text-rose-600 text-sm mt-4">{error}</p>}
            <button className="primary-button mt-5" type="submit">Create invitation link</button>
          </form>

          <aside className="surface summary-card h-fit xl:sticky xl:top-5">
            <div className="summary-kicker">Candidate link</div>
            <h2 className="summary-role">Share the invitation</h2>
            <p className="summary-domain">Anyone with the invitation link can join when the interview opens.</p>
            {invite && (
              <div className="mt-5">
                <p className="field-label">Send this link</p>
                <input className="field-input text-xs" readOnly value={invite} />
                <button type="button" className={`primary-button mt-3 text-sm transition-all ${copied === 'invite' ? 'scale-105 !bg-emerald-500' : ''}`} onClick={() => copy('invite', invite)}>
                  {copied === 'invite' ? '✓ Copied!' : 'Copy invitation link'}
                </button>
              </div>
            )}
          </aside>
        </div>

        <section className="surface config-card mt-6">
          <h2 className="card-title">Scheduled interview history</h2>
          {shareUrl && (
            <div className="mt-4 rounded-xl border border-emerald-200 bg-emerald-50 p-3">
              <p className="text-sm font-bold text-emerald-700">Read-only report link</p>
              <div className="mt-2 flex gap-2">
                <input readOnly className="field-input text-xs flex-1" value={shareUrl} />
                <button type="button" className="choice selected whitespace-nowrap" onClick={() => copy('share-banner', shareUrl)}>
                  {copied === 'share-banner' ? '✓ Copied!' : 'Copy link'}
                </button>
              </div>
            </div>
          )}
          <div className="mt-5 space-y-3">
            {items.length === 0 ? <p className="text-[#73799A]">No scheduled interviews yet.</p> : items.map((item) => (
              <article key={item.id} className="rounded-xl border border-indigo-100 p-4 bg-white">
                <div className="flex flex-wrap justify-between gap-3">
                  <div>
                    <b className="text-[#20264A]">{item.candidate_name}</b>
                    <p className="text-sm text-[#73799A]">{item.candidate_email} · {item.setup.role}</p>
                    <p className="text-xs text-[#73799A] mt-1">{new Date(item.scheduled_at).toLocaleString()}</p>
                  </div>
                  <div className="text-right">
                    <span className="status-chip">{item.status}</span>
                    {item.report && <p className="mt-2 font-bold text-indigo-700">{item.report.overall_score}/100</p>}
                  </div>
                </div>
                {item.report && (
                  <div className="mt-3 flex gap-4">
                    <button type="button" className="text-sm font-bold text-indigo-600" onClick={() => setExpanded(expanded === item.id ? null : item.id)}>
                      {expanded === item.id ? 'Hide complete report' : 'View complete report'}
                    </button>
                    <button type="button" className="text-sm font-bold text-emerald-700" onClick={() => share(item, 'interview')}>
                      {copied === `share-interview-${item.id}` ? '✓ Link copied!' : 'Copy share link'}
                    </button>
                  </div>
                )}
                {expanded === item.id && item.report && <ReportView report={item.report} />}
              </article>
            ))}
          </div>
        </section>

        <section className="surface config-card mt-6">
          <h2 className="card-title">Instant screening history</h2>
          <p className="card-subtitle">Saved reports remain here after refreshes and server restarts.</p>
          <div className="mt-5 space-y-3">
            {sessions.length === 0 ? <p className="text-[#73799A]">No instant screenings have been saved yet.</p> : sessions.map((session) => (
              <article key={session.id} className="rounded-xl border border-indigo-100 p-4 bg-white">
                <div className="flex flex-wrap justify-between gap-3">
                  <div>
                    <b className="text-[#20264A]">{session.candidate_name}</b>
                    <p className="text-sm text-[#73799A]">{session.setup.role} · {session.setup.domain}</p>
                    <p className="text-xs text-[#73799A] mt-1">{new Date(session.created_at).toLocaleString()}</p>
                  </div>
                  <div className="text-right">
                    <span className="status-chip">{session.status}</span>
                    {session.report && <p className="mt-2 font-bold text-indigo-700">{session.report.overall_score}/100</p>}
                  </div>
                </div>
                {session.report && (
                  <div className="mt-3 flex gap-4">
                    <button type="button" className="text-sm font-bold text-indigo-600" onClick={() => setExpanded(expanded === `session-${session.id}` ? null : `session-${session.id}`)}>
                      {expanded === `session-${session.id}` ? 'Hide saved report' : 'View complete report'}
                    </button>
                    <button type="button" className="text-sm font-bold text-emerald-700" onClick={() => share(session, 'session')}>
                      {copied === `share-session-${session.id}` ? '✓ Link copied!' : 'Copy share link'}
                    </button>
                  </div>
                )}
                {expanded === `session-${session.id}` && session.report && <ReportView report={session.report} />}
              </article>
            ))}
          </div>
        </section>
      </main>
    </div>
  );
}
