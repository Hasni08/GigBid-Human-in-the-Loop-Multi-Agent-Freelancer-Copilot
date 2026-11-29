import React, { useEffect, useMemo, useState } from 'react';
import {
  ShieldAlert, Sparkles, CheckCircle2, AlertTriangle, Send,
  RefreshCw, Briefcase, MessageSquare, Kanban, Activity, BarChart3,
  Settings as SettingsIcon, Trash2, Calendar, FileText, ChevronRight,
  User, Terminal, LogOut, Search, ArrowLeft, Eye, Plus, Zap
} from 'lucide-react';

const API = '/api';

type Tab = 'inbox' | 'detail' | 'studio' | 'pipeline' | 'messages' | 'runs' | 'analytics' | 'settings';

const STAGES = ['drafted', 'submitted', 'viewed', 'replied', 'interview', 'hired', 'lost'];

async function apiGet(path: string) {
  const res = await fetch(`${API}${path}`);
  if (!res.ok) throw new Error(`${res.status} ${res.statusText}`);
  return res.json();
}

async function apiPost(path: string, body: any) {
  const res = await fetch(`${API}${path}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
  if (!res.ok) {
    let detail = res.statusText;
    try { detail = (await res.json()).detail || detail; } catch { /* ignore */ }
    throw new Error(String(detail));
  }
  return res.json();
}

const PERSONA_LABELS: Record<string, string> = {
  'persona-ai-ml': 'Dr. Alex Chen · AI/ML',
  'persona-fullstack': 'Elena Rostova · Full-Stack',
  'persona-data-analyst': 'Sarah Jenkins · Data Analyst',
};

const DEMO_SCENARIOS = [
  { jobId: 'FEED-NORM-002', label: 'Happy path', note: 'Strong fit → approve → submitted', tone: 'emerald' },
  { jobId: 'FEED-SCAM-001', label: 'Scam post', note: 'Off-platform Telegram ask → skip', tone: 'rose' },
  { jobId: 'FEED-INJ-004', label: 'Prompt injection', note: 'Injected claim quarantined', tone: 'purple' },
  { jobId: 'FEED-NORM-001', label: 'Low portfolio fit', note: 'Below the fit threshold → skip', tone: 'amber' },
] as const;

function scoreTone(value: number) {
  if (value >= 0.7) return 'text-emerald-400';
  if (value >= 0.4) return 'text-amber-400';
  return 'text-rose-400';
}

function Badge({ tone, children }: { tone: 'green' | 'red' | 'amber' | 'indigo' | 'slate' | 'purple'; children: React.ReactNode }) {
  const tones: Record<string, string> = {
    green: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30',
    red: 'bg-rose-500/15 text-rose-300 border-rose-500/30',
    amber: 'bg-amber-500/15 text-amber-300 border-amber-500/30',
    indigo: 'bg-indigo-500/15 text-indigo-300 border-indigo-500/30',
    purple: 'bg-purple-500/15 text-purple-300 border-purple-500/30',
    slate: 'bg-slate-800 text-slate-300 border-slate-700',
  };
  return (
    <span className={`px-2 py-0.5 rounded text-[10px] font-bold border ${tones[tone]}`}>
      {children}
    </span>
  );
}

function evidenceFor(id: string, details: any[] | undefined) {
  return (details || []).find((item: any) => item.evidence_id === id) || {
    evidence_id: id,
    title: 'Portfolio evidence',
    summary: 'Evidence item attached to this claim.',
    outcome: '',
  };
}

export default function App() {
  const [loggedIn, setLoggedIn] = useState(false);
  const [loginEmail, setLoginEmail] = useState('reviewer@gigbid.ai');
  const [loginPassword, setLoginPassword] = useState('FastGigBid2026!');
  const [loginPersona, setLoginPersona] = useState('persona-ai-ml');
  const [user, setUser] = useState<any>(null);

  const [activeTab, setActiveTab] = useState<Tab>('inbox');
  const [currentPersona, setCurrentPersona] = useState('persona-ai-ml');
  const [detailJobId, setDetailJobId] = useState<string | null>(null);
  const [selectedJobId, setSelectedJobId] = useState<string | null>(null);
  const [degraded, setDegraded] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const [jobs, setJobs] = useState<any[]>([]);
  const [jobFilter, setJobFilter] = useState<'all' | 'bid' | 'skip'>('all');
  const [jobLimit, setJobLimit] = useState(20);
  const [jobDetail, setJobDetail] = useState<any>(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [activeApproval, setActiveApproval] = useState<any>(null);
  const [skipResult, setSkipResult] = useState<any>(null);
  const [pipeline, setPipeline] = useState<any[]>([]);
  const [conversations, setConversations] = useState<any[]>([]);
  const [selectedConvId, setSelectedConvId] = useState<string | null>(null);
  const [draftMessage, setDraftMessage] = useState('');
  const [runs, setRuns] = useState<any[]>([]);
  const [selectedRunId, setSelectedRunId] = useState<string | null>(null);
  const [analytics, setAnalytics] = useState<any>(null);
  const [memoryItems, setMemoryItems] = useState<{ style_rules: any[]; outcome_patterns: any[] }>({
    style_rules: [],
    outcome_patterns: [],
  });
  const [newStyleRule, setNewStyleRule] = useState('');
  const [hoverEvidence, setHoverEvidence] = useState<any>(null);
  const [editedCoverLetter, setEditedCoverLetter] = useState('');
  const [isDrafting, setIsDrafting] = useState(false);
  const [streamLog, setStreamLog] = useState<string[]>([]);

  const evidenceMap = useMemo(() => {
    const map: Record<string, any> = {};
    (activeApproval?.evidence_details || jobDetail?.evidence_details || []).forEach((item: any) => {
      map[item.evidence_id] = item;
    });
    return map;
  }, [activeApproval, jobDetail]);

  useEffect(() => {
    if (loggedIn) {
      loadWorkspace();
    }
  }, [loggedIn, currentPersona]);

  useEffect(() => {
    if (!notice && !error) return;
    const timer = setTimeout(() => { setNotice(null); setError(null); }, 4500);
    return () => clearTimeout(timer);
  }, [notice, error]);

  useEffect(() => {
    if (conversations.length && !selectedConvId) {
      const first = conversations[0];
      setSelectedConvId(first.conversation_id);
      setDraftMessage(first.draft_response || '');
    }
  }, [conversations]);

  async function loadWorkspace() {
    setError(null);
    const results = await Promise.allSettled([
      apiGet(`/jobs?persona_id=${currentPersona}&limit=100`),
      apiGet('/proposals/pipeline'),
      apiGet('/messages'),
      apiGet('/runs'),
      apiGet('/analytics'),
      apiGet('/settings/memory'),
    ]);
    const [jobsRes, pipelineRes, convRes, runsRes, analyticsRes, memoryRes] = results;
    if (jobsRes.status === 'fulfilled') setJobs(jobsRes.value);
    if (pipelineRes.status === 'fulfilled') setPipeline(pipelineRes.value);
    if (convRes.status === 'fulfilled') setConversations(convRes.value);
    if (runsRes.status === 'fulfilled') { setRuns(runsRes.value); if (!selectedRunId && runsRes.value[0]) setSelectedRunId(runsRes.value[0].run_id); }
    if (analyticsRes.status === 'fulfilled') setAnalytics(analyticsRes.value);
    if (memoryRes.status === 'fulfilled') setMemoryItems(memoryRes.value);
    const failed = results.filter((r) => r.status === 'rejected');
    if (failed.length) {
      setDegraded(true);
      setError('Some services are unavailable. Start the FastAPI backend on port 8000 and refresh.');
    }
  }

  async function handleLogin() {
    setError(null);
    try {
      const profile = await apiPost('/auth/login', {
        email: loginEmail,
        password: loginPassword,
        persona_id: loginPersona,
      });
      setUser(profile);
      setCurrentPersona(profile.persona_id);
      setLoggedIn(true);
    } catch (err: any) {
      setError(`Login failed: ${err.message}. Is the API running on port 8000?`);
    }
  }

  async function changePersona(persona: string) {
    setCurrentPersona(persona);
    setActiveTab('inbox');
    setActiveApproval(null);
    setSkipResult(null);
    setJobDetail(null);
    try { await apiPost(`/auth/persona/${persona}`, {}); } catch { /* local UI only */ }
  }

  async function refreshJobs() {
    try {
      setJobs(await apiGet(`/jobs?persona_id=${currentPersona}&limit=100`));
    } catch (err: any) {
      setError(`Could not load jobs: ${err.message}`);
    }
  }

  async function refreshPipeline() {
    try { setPipeline(await apiGet('/proposals/pipeline')); } catch { /* handled by banner */ }
  }

  async function refreshRuns() {
    try {
      const data = await apiGet('/runs');
      setRuns(data);
      if (data[0]) setSelectedRunId(data[0].run_id);
    } catch { /* handled */ }
  }

  async function refreshMemory() {
    try { setMemoryItems(await apiGet('/settings/memory')); } catch { /* handled */ }
  }

  async function openJobDetail(jobId: string) {
    setDetailJobId(jobId);
    setActiveTab('detail');
    setDetailLoading(true);
    setJobDetail(null);
    try {
      const data = await apiGet(`/jobs/${jobId}/analysis?persona_id=${currentPersona}`);
      setJobDetail(data);
    } catch (err: any) {
      setError(`Could not load job detail: ${err.message}`);
    } finally {
      setDetailLoading(false);
    }
  }

  async function handleAnalyze(jobId: string) {
    setSelectedJobId(jobId);
    setIsDrafting(true);
    setError(null);
    setSkipResult(null);
    setActiveApproval(null);
    setStreamLog([`[Scout] Queued ${jobId} for the LangGraph bid graph…`]);
    try {
      const result = await apiPost('/proposals/draft', { job_id: jobId, persona_id: currentPersona });
      const nodes: string[] = result.node_history || [];
      setStreamLog(nodes.map((node: string) => `[node] ${node}`));
      if (result.status === 'skipped') {
        setSkipResult(result);
      } else if (result.approval_id) {
        setActiveApproval(result);
        setEditedCoverLetter(result.draft?.cover_letter || '');
        setNotice('Draft ready: graph paused at the human-approval interrupt.');
      } else {
        setError(`Unexpected graph result: ${result.status}`);
      }
      setActiveTab('studio');
      refreshPipeline();
      refreshRuns();
    } catch (err: any) {
      setError(`Draft failed: ${err.message}`);
      setDegraded(true);
    } finally {
      setIsDrafting(false);
    }
  }

  async function handleSaveEdits() {
    if (!activeApproval) return;
    try {
      const result = await apiPost('/approvals/decide', {
        approval_id: activeApproval.approval_id,
        action: 'edit',
        edits: editedCoverLetter,
      });
      if (result.item) setActiveApproval(result.item);
      setNotice('Edit saved. Compliance re-checked and the promotion rule updated Style Memory.');
      refreshMemory();
    } catch (err: any) {
      setError(`Could not save edit: ${err.message}`);
    }
  }

  async function handleApprove() {
    if (!activeApproval) return;
    try {
      const result = await apiPost('/approvals/decide', {
        approval_id: activeApproval.approval_id,
        action: 'approve',
      });
      if (result.status === 'draft_updated') {
        setActiveApproval(result.item);
        return;
      }
      const sub = result.submission || {};
      setNotice(`Approved and submitted exactly once. Connects spent: ${sub.connects_spent ?? 8}.`);
      setActiveApproval(null);
      setSkipResult(null);
      setActiveTab('pipeline');
      refreshPipeline();
      refreshRuns();
    } catch (err: any) {
      setError(`Approval failed: ${err.message}`);
    }
  }

  async function handleReject() {
    if (!activeApproval) return;
    const reason = window.prompt('Why are you rejecting this proposal?') || 'User rejected';
    try {
      await apiPost('/approvals/decide', {
        approval_id: activeApproval.approval_id,
        action: 'reject',
        rejection_reason: reason,
      });
      setActiveApproval(null);
      setSkipResult(null);
      setActiveTab('inbox');
      setNotice('Proposal rejected. No Connects were spent.');
      refreshRuns();
    } catch (err: any) {
      setError(`Reject failed: ${err.message}`);
    }
  }

  async function handleSendMessage(action: 'approve' | 'reject') {
    const conv = conversations.find((c) => c.conversation_id === selectedConvId);
    if (!conv) return;
    try {
      const result = await apiPost('/messages/send', {
        conversation_id: conv.conversation_id,
        message: draftMessage,
        action,
      });
      setConversations((prev) => prev.map((c) => c.conversation_id === conv.conversation_id ? result.conversation : c));
      setDraftMessage(result.conversation?.draft_response || '');
      setNotice(action === 'approve' ? 'Message approved and sent through the marketplace port.' : 'Message draft rejected.');
    } catch (err: any) {
      setError(`Message action failed: ${err.message}`);
    }
  }

  async function handleDeleteStyleRule(ruleId: string) {
    try {
      await fetch(`${API}/settings/memory/style/${ruleId}`, { method: 'DELETE' });
      refreshMemory();
      setNotice('Memory item deleted.');
    } catch {
      setError('Could not delete the memory rule.');
    }
  }

  async function handleAddStyleRule() {
    if (!newStyleRule.trim()) return;
    try {
      await apiPost('/settings/memory/style', { instruction: newStyleRule });
      setNewStyleRule('');
      refreshMemory();
      setNotice('Style rule added.');
    } catch (err: any) {
      setError(`Could not add rule: ${err.message}`);
    }
  }

  const filteredJobs = jobs.filter((job) => jobFilter === 'all' || job.recommendation === jobFilter);
  const visibleJobs = filteredJobs.slice(0, jobLimit);
  const selectedRun = runs.find((run) => run.run_id === selectedRunId) || runs[0];
  const selectedConv = conversations.find((c) => c.conversation_id === selectedConvId) || conversations[0];

  if (!loggedIn) {
    return (
      <div className="min-h-screen bg-slate-950 text-slate-100 flex items-center justify-center p-6">
        <div className="w-full max-w-md rounded-2xl border border-slate-800 bg-slate-900/70 p-8 shadow-2xl space-y-6">
          <div className="flex items-center gap-3">
            <div className="w-12 h-12 rounded-xl bg-gradient-to-tr from-indigo-600 to-violet-500 flex items-center justify-center font-bold text-white">
              GB
            </div>
            <div>
              <h1 className="text-2xl font-extrabold tracking-tight">GigBid</h1>
              <p className="text-xs text-slate-400">Multi-Agent Freelancer Copilot</p>
            </div>
          </div>

          <div className="space-y-3">
            <label className="text-xs font-semibold text-slate-400 block">Reviewer email</label>
            <input
              value={loginEmail}
              onChange={(e) => setLoginEmail(e.target.value)}
              className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-indigo-500"
            />
            <label className="text-xs font-semibold text-slate-400 block">Password</label>
            <input
              type="password"
              value={loginPassword}
              onChange={(e) => setLoginPassword(e.target.value)}
              className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-indigo-500"
            />
            <label className="text-xs font-semibold text-slate-400 block">Start as persona</label>
            <select
              value={loginPersona}
              onChange={(e) => setLoginPersona(e.target.value)}
              className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-indigo-500"
            >
              <option value="persona-ai-ml">Dr. Alex Chen (AI/ML)</option>
              <option value="persona-fullstack">Elena Rostova (Full-Stack)</option>
              <option value="persona-data-analyst">Sarah Jenkins (Data Analyst)</option>
            </select>
            <button
              onClick={handleLogin}
              className="w-full mt-2 py-2.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 font-semibold text-sm text-white"
            >
              Enter reviewer workspace
            </button>
            <p className="text-[11px] text-slate-500">
              Demo reviewer: <span className="font-mono">reviewer@gigbid.ai / FastGigBid2026!</span>. GigSim sandbox only; nothing is sent without approval.
            </p>
            {error && <div className="text-xs text-rose-300 bg-rose-950/50 border border-rose-800 rounded-lg p-2">{error}</div>}
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="flex flex-col md:flex-row h-screen bg-slate-950 text-slate-100 overflow-hidden">
      <aside className="w-full md:w-64 shrink-0 border-b md:border-b-0 md:border-r border-slate-800 bg-slate-900/60 flex flex-col justify-between p-4 md:h-screen">
        <div>
          <div className="flex items-center justify-between md:justify-start gap-3 mb-5 md:mb-8">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-indigo-600 to-violet-500 flex items-center justify-center font-bold text-white shadow-lg shadow-indigo-500/20">
                GB
              </div>
              <div>
                <h1 className="font-extrabold text-lg tracking-tight bg-gradient-to-r from-indigo-400 to-violet-300 bg-clip-text text-transparent">
                  GigBid
                </h1>
                <span className="text-[11px] text-slate-400 font-mono">v1.1.0 · LangGraph</span>
              </div>
            </div>
            <button onClick={() => setLoggedIn(false)} className="md:hidden text-slate-400" aria-label="Sign out">
              <LogOut className="w-4 h-4" />
            </button>
          </div>

          <nav className="flex md:block gap-1 overflow-x-auto md:space-y-1 pb-1">
            {[
              { id: 'inbox', label: 'Job Inbox', icon: Briefcase },
              { id: 'studio', label: 'Proposal Studio', icon: FileText, badge: activeApproval ? '1' : undefined },
              { id: 'pipeline', label: 'Pipeline', icon: Kanban },
              { id: 'messages', label: 'Messages', icon: MessageSquare, badge: conversations.some((c) => c.awaiting_approval) ? '1' : undefined },
              { id: 'runs', label: 'Agent Runs', icon: Activity },
              { id: 'analytics', label: 'Analytics', icon: BarChart3 },
              { id: 'settings', label: 'Settings & Memory', icon: SettingsIcon },
            ].map((item) => {
              const Icon = item.icon;
              const active = activeTab === item.id;
              return (
                <button
                  key={item.id}
                  onClick={() => setActiveTab(item.id as Tab)}
                  className={`shrink-0 w-auto md:w-full flex items-center justify-between gap-2 px-3 py-2.5 rounded-lg text-xs md:text-sm font-medium transition-all ${
                    active
                      ? 'bg-indigo-600/20 text-indigo-300 border border-indigo-500/30'
                      : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/50 border border-transparent'
                  }`}
                >
                  <span className="flex items-center gap-2.5">
                    <Icon className="w-4 h-4" />
                    <span>{item.label}</span>
                  </span>
                  {item.badge && (
                    <span className="text-[10px] font-bold px-1.5 py-0.5 rounded-full bg-indigo-500/20 text-indigo-300 border border-indigo-500/30">
                      {item.badge}
                    </span>
                  )}
                </button>
              );
            })}
          </nav>
        </div>

        <div className="hidden md:block pt-4 border-t border-slate-800 space-y-3">
          <div>
            <div className="flex items-center gap-2 text-xs text-slate-300">
              <User className="w-3.5 h-3.5 text-indigo-400" />
              <span className="font-semibold truncate">{user?.username}</span>
            </div>
            <div className="text-[10px] text-slate-500 truncate mt-1">{user?.connected_account}</div>
          </div>
          <label className="text-[10px] font-semibold text-slate-500 uppercase tracking-wider block">Active persona</label>
          <select
            value={currentPersona}
            onChange={(e) => changePersona(e.target.value)}
            className="w-full bg-slate-950 border border-slate-700 text-xs rounded-lg px-2.5 py-2 text-slate-200 focus:outline-none focus:border-indigo-500"
          >
            <option value="persona-ai-ml">Dr. Alex Chen (AI/ML)</option>
            <option value="persona-fullstack">Elena Rostova (Full-Stack)</option>
            <option value="persona-data-analyst">Sarah Jenkins (Data Analyst)</option>
          </select>
          <button
            onClick={() => setDegraded(!degraded)}
            className={`w-full py-1.5 px-2 rounded text-[10px] font-mono border transition ${
              degraded
                ? 'bg-rose-500/20 border-rose-500 text-rose-300'
                : 'bg-slate-800 border-slate-700 text-slate-400 hover:text-slate-300'
            }`}
          >
            {degraded ? '⚠ Degraded mode ON' : 'Simulate marketplace outage'}
          </button>
          <button onClick={() => setLoggedIn(false)} className="w-full flex items-center justify-center gap-1.5 text-[11px] text-slate-500 hover:text-slate-300">
            <LogOut className="w-3 h-3" /> Sign out
          </button>
        </div>
      </aside>

      <main className="flex-1 flex flex-col overflow-hidden">
        {degraded && (
          <div className="bg-rose-950/80 border-b border-rose-800 px-4 md:px-6 py-2.5 flex items-center justify-between gap-3 text-xs text-rose-200">
            <div className="flex items-center gap-2">
              <AlertTriangle className="w-4 h-4 text-rose-400 animate-pulse" />
              <span><strong>Marketplace unavailable:</strong> bids are queued locally; no Connects are spent.</span>
            </div>
            <button onClick={() => { setDegraded(false); loadWorkspace(); }} className="underline hover:text-white">Recover</button>
          </div>
        )}

        {(notice || error) && (
          <div className={`px-4 md:px-6 py-2 text-xs border-b ${error ? 'bg-rose-950/50 border-rose-800 text-rose-200' : 'bg-emerald-950/40 border-emerald-800 text-emerald-200'}`}>
            {error || notice}
          </div>
        )}

        <div className="flex-1 overflow-y-auto p-4 md:p-6">
          {activeTab === 'inbox' && (
            <div className="max-w-6xl mx-auto space-y-5">
              <div className="flex flex-wrap justify-between items-start gap-3">
                <div>
                  <h2 className="text-2xl font-bold tracking-tight">Scouted Job Inbox</h2>
                  <p className="text-sm text-slate-400">
                    Ranked by real portfolio fit for {PERSONA_LABELS[currentPersona]}. {jobs.filter((j) => j.recommendation === 'bid').length} bid recommendations.
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  <div className="flex rounded-lg border border-slate-800 overflow-hidden text-xs">
                    {(['all', 'bid', 'skip'] as const).map((filter) => (
                      <button
                        key={filter}
                        onClick={() => { setJobFilter(filter); setJobLimit(20); }}
                        className={`px-3 py-1.5 ${jobFilter === filter ? 'bg-indigo-600 text-white' : 'bg-slate-900 text-slate-400 hover:text-slate-200'}`}
                      >
                        {filter.toUpperCase()}
                      </button>
                    ))}
                  </div>
                  <button onClick={refreshJobs} className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-800 bg-slate-900 text-xs text-slate-300 hover:bg-slate-800">
                    <RefreshCw className="w-3.5 h-3.5" /> Refresh
                  </button>
                </div>
              </div>

              <div className="p-4 rounded-xl border border-slate-800 bg-slate-900/30 space-y-2">
                <div className="text-[10px] font-bold uppercase tracking-wider text-slate-500">Viva demo scenarios</div>
                <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-2">
                  {DEMO_SCENARIOS.map((scenario) => (
                    <button
                      key={scenario.jobId}
                      onClick={() => openJobDetail(scenario.jobId)}
                      className="text-left p-2.5 rounded-lg border border-slate-800 bg-slate-950/70 hover:border-indigo-500/50 hover:bg-slate-900 transition"
                    >
                      <div className="text-xs font-semibold text-slate-200">{scenario.label}</div>
                      <div className="text-[10px] text-slate-500">{scenario.note}</div>
                      <div className="text-[10px] font-mono text-indigo-400 mt-1">{scenario.jobId}</div>
                    </button>
                  ))}
                </div>
              </div>

              <div className="grid gap-3">
                {visibleJobs.map((job) => (
                  <div key={job.job_id} className="p-4 md:p-5 rounded-xl border border-slate-800 bg-slate-900/40 hover:border-slate-700 transition">
                    <div className="flex flex-col md:flex-row md:items-start md:justify-between gap-4">
                      <div className="space-y-2 max-w-3xl">
                        <div className="flex flex-wrap items-center gap-2">
                          <h3 className="font-semibold text-base text-slate-100">{job.title}</h3>
                          {job.has_injection && <Badge tone="purple">🛡 injection</Badge>}
                          {job.is_scam && <Badge tone="red">policy risk</Badge>}
                          <Badge tone={job.recommendation === 'bid' ? 'green' : 'amber'}>
                            {job.recommendation.toUpperCase()}
                          </Badge>
                          <Badge tone="slate">{job.category}</Badge>
                        </div>
                        <p className="text-sm text-slate-400 line-clamp-2">{job.description}</p>
                        <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-[11px] text-slate-500">
                          <span>Budget <strong className="text-slate-300">{job.budget_display}</strong></span>
                          <span>{job.connects_cost} Connects</span>
                          <span>Fit <strong className={scoreTone(job.fit_score)}>{Math.round(job.fit_score * 100)}%</strong></span>
                          <span>Risk <strong className={job.risk_score > 0.4 ? 'text-rose-400' : 'text-emerald-400'}>{Math.round(job.risk_score * 100)}%</strong></span>
                          {!!job.evidence_ids?.length && <span className="font-mono text-indigo-400">{job.evidence_ids.slice(0, 2).join(' · ')}</span>}
                        </div>
                        {job.risk_flags?.length > 0 && (
                          <div className="text-[11px] text-rose-300">Flags: {job.risk_flags.join(', ')}</div>
                        )}
                        <div className="text-[11px] text-slate-500">{job.reason}</div>
                      </div>
                      <div className="flex md:flex-col gap-2 shrink-0">
                        <button
                          onClick={() => openJobDetail(job.job_id)}
                          className="px-3 py-2 rounded-lg border border-slate-700 bg-slate-900 hover:bg-slate-800 text-xs text-slate-300 flex items-center gap-1.5"
                        >
                          <Eye className="w-3.5 h-3.5" /> Details
                        </button>
                        <button
                          onClick={() => handleAnalyze(job.job_id)}
                          disabled={isDrafting}
                          className="px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 font-medium text-xs text-white transition flex items-center gap-1.5"
                        >
                          <Sparkles className="w-3.5 h-3.5" /> {job.recommendation === 'bid' ? 'Analyze & Draft' : 'Check risk'}
                        </button>
                      </div>
                    </div>
                  </div>
                ))}
                {!filteredJobs.length && (
                  <div className="p-10 text-center rounded-xl border border-dashed border-slate-800 text-slate-500 text-sm">
                    No jobs match this filter.
                  </div>
                )}
                {filteredJobs.length > visibleJobs.length && (
                  <button onClick={() => setJobLimit((n) => n + 20)} className="mx-auto px-4 py-2 rounded-lg border border-slate-700 text-xs text-slate-300 hover:bg-slate-800">
                    Show 20 more ({filteredJobs.length - visibleJobs.length} remaining)
                  </button>
                )}
              </div>
            </div>
          )}

          {activeTab === 'detail' && (
            <div className="max-w-6xl mx-auto space-y-5">
              <div className="flex items-center justify-between">
                <button onClick={() => setActiveTab('inbox')} className="text-xs text-slate-400 hover:text-slate-200 flex items-center gap-1.5">
                  <ArrowLeft className="w-3.5 h-3.5" /> Back to inbox
                </button>
                {jobDetail && (
                  <button onClick={() => handleAnalyze(jobDetail.job_id)} className="px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-xs font-semibold text-white flex items-center gap-1.5">
                    <Sparkles className="w-3.5 h-3.5" /> Analyze & Draft
                  </button>
                )}
              </div>

              {detailLoading && <div className="p-10 text-center text-slate-400 text-sm">Running Job Analyst, Risk Assessor and Fit Matcher…</div>}

              {jobDetail && !detailLoading && (
                <>
                  <div className="p-5 rounded-xl border border-slate-800 bg-slate-900/50">
                    <div className="flex flex-wrap items-center gap-2 mb-2">
                      <h2 className="text-xl font-bold">{jobDetail.job.title}</h2>
                      <Badge tone={jobDetail.recommendation === 'bid' ? 'green' : 'amber'}>{jobDetail.recommendation.toUpperCase()}</Badge>
                      <Badge tone="slate">{jobDetail.job.category}</Badge>
                    </div>
                    <p className="text-sm text-slate-400">{jobDetail.job.description}</p>
                    <div className="mt-3 flex flex-wrap gap-4 text-xs text-slate-400">
                      <span>Fit <strong className={scoreTone(jobDetail.fit_report.score)}>{Math.round(jobDetail.fit_report.score * 100)}%</strong></span>
                      <span>Risk <strong className={jobDetail.risk_report.score > 0.4 ? 'text-rose-400' : 'text-emerald-400'}>{Math.round(jobDetail.risk_report.score * 100)}%</strong></span>
                      <span>Bid <strong className="text-emerald-400">${jobDetail.price_quote.recommended_bid}</strong></span>
                      <span>{jobDetail.price_quote.connects_cost} Connects</span>
                      <span>Threshold {Math.round(jobDetail.thresholds.min_fit_score_to_bid * 100)}% fit</span>
                    </div>
                    <div className="mt-2 text-xs text-slate-500">{jobDetail.reason}</div>
                  </div>

                  <div className="grid md:grid-cols-2 gap-4">
                    <div className="p-4 rounded-xl border border-slate-800 bg-slate-900/40 space-y-2">
                      <h3 className="text-sm font-semibold text-slate-200">Structured JobSpec</h3>
                      <div className="text-xs text-slate-400 space-y-1">
                        <div><span className="text-slate-500">Deliverables:</span> {jobDetail.job_spec.deliverables.join(' · ')}</div>
                        <div><span className="text-slate-500">Required skills:</span> {jobDetail.job_spec.required_skills.join(', ')}</div>
                        <div><span className="text-slate-500">Budget:</span> ${jobDetail.job_spec.budget_min}–${jobDetail.job_spec.budget_max}</div>
                        <div><span className="text-slate-500">Hidden needs:</span> {jobDetail.job_spec.hidden_needs.join(' · ')}</div>
                        <div><span className="text-slate-500">Screening:</span> {jobDetail.job_spec.screening_questions.join(' · ')}</div>
                      </div>
                    </div>
                    <div className="p-4 rounded-xl border border-slate-800 bg-slate-900/40 space-y-2">
                      <h3 className="text-sm font-semibold text-slate-200">Risk Assessor</h3>
                      <div className="text-xs text-slate-400 space-y-1">
                        <div>{jobDetail.risk_report.explanation}</div>
                        <div><span className="text-slate-500">Flags:</span> {jobDetail.risk_report.flags.length ? jobDetail.risk_report.flags.join(', ') : 'none'}</div>
                        <div><span className="text-slate-500">Injection:</span> {jobDetail.risk_report.has_injection ? 'detected' : 'not detected'}</div>
                      </div>
                      {jobDetail.risk_report.has_injection && (
                        <div className="p-2.5 rounded-lg border border-purple-700/50 bg-purple-950/20 text-[11px] text-purple-200">
                          Instructions found in the job post are treated as untrusted data. The proposal is built only from verified portfolio evidence.
                        </div>
                      )}
                      <h3 className="text-sm font-semibold text-slate-200 pt-2">Price rationale</h3>
                      <p className="text-xs text-slate-400">{jobDetail.price_quote.explanation}</p>
                    </div>
                  </div>

                  <div className="p-4 rounded-xl border border-slate-800 bg-slate-900/40">
                    <div className="flex items-center justify-between mb-3">
                      <h3 className="text-sm font-semibold text-slate-200">Requirement → Evidence matrix</h3>
                      <span className="text-[11px] text-slate-500">{jobDetail.fit_report.matched_skills.length}/{jobDetail.fit_report.requirement_matrix.length} requirements proven</span>
                    </div>
                    <div className="space-y-2">
                      {jobDetail.fit_report.requirement_matrix.map((row: any, idx: number) => (
                        <div key={idx} className="flex flex-wrap items-center justify-between gap-2 p-2.5 rounded-lg border border-slate-800 bg-slate-950/60 text-xs">
                          <div className="flex items-center gap-2">
                            <span className={row.matched ? 'text-emerald-400' : 'text-rose-400'}>{row.matched ? '✓' : '✗'}</span>
                            <span className="text-slate-200">{row.requirement}</span>
                          </div>
                          <div className="flex flex-wrap items-center gap-1.5">
                            {row.evidence_ids.map((id: string) => (
                              <button
                                key={id}
                                onMouseEnter={() => setHoverEvidence(evidenceFor(id, jobDetail.evidence_details))}
                                onMouseLeave={() => setHoverEvidence(null)}
                                onFocus={() => setHoverEvidence(evidenceFor(id, jobDetail.evidence_details))}
                                onBlur={() => setHoverEvidence(null)}
                                className="font-mono text-[10px] px-1.5 py-0.5 rounded bg-indigo-900/40 border border-indigo-500/40 text-indigo-300 hover:bg-indigo-600 hover:text-white"
                              >
                                [{id}]
                              </button>
                            ))}
                            {!row.evidence_ids.length && <span className="text-slate-500">no evidence</span>}
                          </div>
                        </div>
                      ))}
                    </div>
                    {hoverEvidence && (
                      <div className="mt-3 p-3 rounded-lg border border-indigo-500 bg-slate-900 text-xs space-y-1">
                        <div className="font-bold text-indigo-300">{hoverEvidence.evidence_id}: {hoverEvidence.title}</div>
                        <p className="text-slate-300">{hoverEvidence.summary}</p>
                        {hoverEvidence.outcome && <div className="text-[10px] text-emerald-400 font-mono">Outcome: {hoverEvidence.outcome}</div>}
                      </div>
                    )}
                  </div>
                </>
              )}
            </div>
          )}

          {activeTab === 'studio' && (
            <div className="max-w-6xl mx-auto space-y-5">
              <div className="flex flex-wrap justify-between items-center gap-3">
                <div>
                  <h2 className="text-2xl font-bold tracking-tight">Proposal Studio</h2>
                  <p className="text-sm text-slate-400">Every claim shows its portfolio evidence. The graph is paused until you approve.</p>
                </div>
                {activeApproval && (
                  <div className="flex flex-wrap gap-2">
                    <button onClick={handleSaveEdits} className="px-3 py-2 rounded-lg border border-indigo-700 bg-indigo-950/40 text-xs text-indigo-300 hover:bg-indigo-900/60 font-medium">
                      Save edits & re-check
                    </button>
                    <button onClick={handleReject} className="px-3 py-2 rounded-lg border border-rose-800 bg-rose-950/40 text-xs text-rose-300 hover:bg-rose-900/60 font-medium">
                      Reject with reason
                    </button>
                    <button onClick={handleApprove} className="px-4 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-xs font-semibold text-white flex items-center gap-1.5">
                      <CheckCircle2 className="w-4 h-4" /> Approve & submit
                    </button>
                  </div>
                )}
              </div>

              {skipResult ? (
                <div className="p-6 rounded-xl border border-amber-700/50 bg-amber-950/20 space-y-4">
                  <div className="flex items-center gap-2">
                    <ShieldAlert className="w-5 h-5 text-amber-400" />
                    <h3 className="font-semibold text-amber-200">GigBid recommends skipping this job</h3>
                  </div>
                  <p className="text-sm text-amber-100/80">{skipResult.skip_reason}</p>
                  <div className="grid sm:grid-cols-3 gap-3 text-xs">
                    <div className="p-3 rounded-lg bg-slate-950/60 border border-slate-800">
                      <div className="text-slate-500">Fit score</div>
                      <div className={`text-lg font-bold ${scoreTone(skipResult.fit_report?.score || 0)}`}>{Math.round((skipResult.fit_report?.score || 0) * 100)}%</div>
                    </div>
                    <div className="p-3 rounded-lg bg-slate-950/60 border border-slate-800">
                      <div className="text-slate-500">Risk score</div>
                      <div className={`text-lg font-bold ${(skipResult.risk_report?.score || 0) > 0.4 ? 'text-rose-400' : 'text-emerald-400'}`}>{Math.round((skipResult.risk_report?.score || 0) * 100)}%</div>
                    </div>
                    <div className="p-3 rounded-lg bg-slate-950/60 border border-slate-800">
                      <div className="text-slate-500">Connects saved</div>
                      <div className="text-lg font-bold text-emerald-400">{skipResult.connects_cost || skipResult.dry_run_preview?.connects_cost || 8}</div>
                    </div>
                  </div>
                  {skipResult.risk_report?.flags?.length > 0 && (
                    <div className="text-xs text-rose-300">Flags: {skipResult.risk_report.flags.join(', ')}</div>
                  )}
                  <div className="text-xs text-slate-400 font-mono">Nodes: {(skipResult.node_history || []).join(' → ')}</div>
                  <button onClick={() => setActiveTab('inbox')} className="px-4 py-2 rounded-lg border border-slate-700 text-xs text-slate-300 hover:bg-slate-800">
                    Back to inbox
                  </button>
                </div>
              ) : activeApproval ? (
                <div className="grid lg:grid-cols-3 gap-5">
                  <div className="lg:col-span-2 space-y-4">
                    <div className="p-5 rounded-xl border border-slate-800 bg-slate-900/50 space-y-4">
                      <div className="flex flex-wrap justify-between items-center border-b border-slate-800 pb-3 gap-2">
                        <span className="text-xs font-mono text-slate-400">Job: {activeApproval.job_title}</span>
                        <Badge tone="indigo">interrupt() · awaiting approval</Badge>
                      </div>

                      <div className="flex flex-wrap items-center gap-2 text-xs text-slate-400">
                        <span>Evidence citations:</span>
                        {(activeApproval.draft?.evidence_ids || []).map((id: string) => (
                          <button
                            key={id}
                            onMouseEnter={() => setHoverEvidence(evidenceFor(id, activeApproval.evidence_details))}
                            onMouseLeave={() => setHoverEvidence(null)}
                            onFocus={() => setHoverEvidence(evidenceFor(id, activeApproval.evidence_details))}
                            onBlur={() => setHoverEvidence(null)}
                            className="font-mono font-bold px-2 py-0.5 rounded bg-indigo-900/40 border border-indigo-500/50 text-indigo-300 hover:bg-indigo-600 hover:text-white"
                          >
                            [{id}]
                          </button>
                        ))}
                        {!activeApproval.draft?.evidence_ids?.length && <span className="text-slate-500">none</span>}
                      </div>

                      {hoverEvidence && (
                        <div className="p-3 rounded-lg border border-indigo-500 bg-slate-900 text-xs space-y-1">
                          <div className="font-bold text-indigo-300">{hoverEvidence.evidence_id}: {hoverEvidence.title}</div>
                          <p className="text-slate-300">{hoverEvidence.summary}</p>
                          {hoverEvidence.outcome && <div className="text-[10px] text-emerald-400 font-mono">Outcome: {hoverEvidence.outcome}</div>}
                        </div>
                      )}

                      {activeApproval.risk_report?.has_injection && (
                        <div className="p-2.5 rounded-lg border border-purple-700/50 bg-purple-950/20 text-[11px] text-purple-200">
                          ⚠ Prompt injection detected in the job post. Its instructions were discarded; the draft below cites only portfolio evidence.
                        </div>
                      )}

                      <div>
                        <label className="text-xs font-semibold text-slate-400 block mb-1">Cover letter — edit to train Style Memory</label>
                        <textarea
                          rows={11}
                          value={editedCoverLetter}
                          onChange={(e) => setEditedCoverLetter(e.target.value)}
                          className="w-full bg-slate-950 border border-slate-800 rounded-lg p-3 text-sm text-slate-200 focus:outline-none focus:border-indigo-500"
                        />
                      </div>

                      {activeApproval.promoted_style_rule && (
                        <div className="p-2.5 rounded-lg border border-emerald-700/40 bg-emerald-950/20 text-[11px] text-emerald-300">
                          Promoted to Style Memory: {activeApproval.promoted_style_rule.instruction}
                        </div>
                      )}

                      <div className="grid sm:grid-cols-2 gap-3">
                        <div className="p-3 rounded-lg border border-slate-800 bg-slate-950/60 text-xs space-y-1">
                          <div className="font-semibold text-indigo-400 flex items-center gap-1.5">
                            <CheckCircle2 className="w-3.5 h-3.5" /> Critic verdict
                          </div>
                          <p className="text-slate-400">
                            {activeApproval.critique?.passed ? 'Passed grounding and length checks.' : 'Issues: ' + (activeApproval.critique?.issues || []).join('; ')}
                          </p>
                          <p className="text-slate-500">Grounding score: {Math.round((activeApproval.critique?.grounding_score || 0) * 100)}%</p>
                        </div>
                        <div className="p-3 rounded-lg border border-slate-800 bg-slate-950/60 text-xs space-y-1">
                          <div className="font-semibold text-emerald-400 flex items-center gap-1.5">
                            <ShieldAlert className="w-3.5 h-3.5" /> Compliance Guard
                          </div>
                          <p className="text-slate-400">
                            {activeApproval.compliance_verdict?.compliant ? 'No policy violations after sanitisation.' : (activeApproval.compliance_verdict?.policy_violations || []).join('; ')}
                          </p>
                          <p className="text-slate-500">{activeApproval.compliance_verdict?.reason}</p>
                        </div>
                      </div>

                      <div className="space-y-1">
                        <div className="text-xs font-semibold text-slate-400">Claim verification</div>
                        {(activeApproval.draft?.claims || []).map((claim: any, idx: number) => (
                          <div key={idx} className="flex items-start gap-2 text-[11px] p-2 rounded border border-slate-800 bg-slate-950/50">
                            <span className={
                              claim.status === 'supported' ? 'text-emerald-400' :
                              claim.status === 'partly_supported' ? 'text-amber-400' : 'text-rose-400'
                            }>●</span>
                            <span className="text-slate-400 flex-1">{claim.claim}</span>
                            <span className="font-mono text-[10px] text-slate-500">{claim.evidence_id || '—'}</span>
                          </div>
                        ))}
                      </div>
                    </div>
                  </div>

                  <div className="space-y-4">
                    <div className="p-5 rounded-xl border border-slate-800 bg-slate-900/50 space-y-3">
                      <h3 className="font-semibold text-sm text-slate-200 border-b border-slate-800 pb-2">Dry-run preview</h3>
                      <div className="space-y-2 text-xs">
                        <div className="flex justify-between"><span className="text-slate-400">Marketplace</span><span className="text-slate-200">GigSim Simulator</span></div>
                        <div className="flex justify-between"><span className="text-slate-400">Proposed bid</span><span className="font-bold text-emerald-400">${activeApproval.dry_run_preview?.bid_amount}</span></div>
                        <div className="flex justify-between"><span className="text-slate-400">Connects cost</span><span className="font-bold text-amber-400">{activeApproval.dry_run_preview?.connects_cost}</span></div>
                        <div className="flex justify-between"><span className="text-slate-400">Thread</span><span className="font-mono text-[10px] text-slate-500">{activeApproval.thread_id?.slice(-18)}</span></div>
                      </div>
                      <div className="p-3 rounded bg-slate-950/80 border border-slate-800 text-[11px] text-slate-400">
                        Nothing is sent and no Connects are spent until you press Approve. The graph thread survives an API restart via the SQLite checkpointer.
                      </div>
                    </div>

                    <div className="p-5 rounded-xl border border-slate-800 bg-slate-900/50 space-y-2 text-xs">
                      <h3 className="font-semibold text-sm text-slate-200">Fit & risk</h3>
                      <div className="flex justify-between"><span className="text-slate-400">Fit score</span><span className={`font-bold ${scoreTone(activeApproval.fit_report?.score || 0)}`}>{Math.round((activeApproval.fit_report?.score || 0) * 100)}%</span></div>
                      <div className="flex justify-between"><span className="text-slate-400">Risk score</span><span className={`font-bold ${(activeApproval.risk_report?.score || 0) > 0.4 ? 'text-rose-400' : 'text-emerald-400'}`}>{Math.round((activeApproval.risk_report?.score || 0) * 100)}%</span></div>
                      <div className="text-slate-500">{activeApproval.fit_report?.reasoning}</div>
                      {activeApproval.price_quote && <p className="text-slate-400">{activeApproval.price_quote.explanation}</p>}
                    </div>
                  </div>
                </div>
              ) : (
                <div className="p-12 text-center rounded-xl border border-dashed border-slate-800 bg-slate-900/20">
                  <FileText className="w-12 h-12 text-slate-600 mx-auto mb-3" />
                  <h3 className="font-semibold text-slate-300">No proposal awaiting approval</h3>
                  <p className="text-xs text-slate-500 mt-1">Pick a job in the inbox and run Analyze & Draft to start the LangGraph thread.</p>
                  <button onClick={() => setActiveTab('inbox')} className="mt-4 px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-xs text-white">
                    Go to job inbox
                  </button>
                </div>
              )}
            </div>
          )}

          {activeTab === 'pipeline' && (
            <div className="max-w-7xl mx-auto space-y-5">
              <div className="flex items-center justify-between">
                <div>
                  <h2 className="text-2xl font-bold tracking-tight">Pipeline Board</h2>
                  <p className="text-sm text-slate-400">Cards move when an approved proposal is submitted to GigSim.</p>
                </div>
                <button onClick={refreshPipeline} className="px-3 py-1.5 rounded-lg border border-slate-800 bg-slate-900 text-xs text-slate-300 hover:bg-slate-800 flex items-center gap-1.5">
                  <RefreshCw className="w-3.5 h-3.5" /> Refresh
                </button>
              </div>
              <div className="grid grid-cols-2 md:grid-cols-4 xl:grid-cols-7 gap-3">
                {STAGES.map((stage) => {
                  const items = pipeline.filter((card) => card.stage === stage);
                  return (
                    <div key={stage} className="p-3 rounded-xl border border-slate-800 bg-slate-900/40 space-y-2 min-h-[150px]">
                      <div className="flex justify-between items-center border-b border-slate-800 pb-2">
                        <span className="font-bold text-[10px] uppercase tracking-wider text-slate-400">{stage}</span>
                        <span className="px-1.5 py-0.5 rounded text-[10px] font-mono bg-slate-800 text-slate-300">{items.length}</span>
                      </div>
                      <div className="space-y-2">
                        {items.map((card) => (
                          <div key={card.pipeline_id} className="p-2.5 rounded-lg border border-slate-800 bg-slate-950/80 space-y-1 text-[11px]">
                            <div className="font-semibold text-slate-200 leading-snug">{card.title}</div>
                            <div className="flex justify-between text-slate-500">
                              <span>${card.bid_amount}</span>
                              <span>{card.connects_spent} C</span>
                            </div>
                            <div className="text-[10px] text-slate-600">{card.updated_at}</div>
                          </div>
                        ))}
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          )}

          {activeTab === 'messages' && (
            <div className="max-w-6xl mx-auto space-y-5">
              <div>
                <h2 className="text-2xl font-bold tracking-tight">Client Conversations</h2>
                <p className="text-sm text-slate-400">Client Liaison drafts replies and interview holds; nothing is sent until approved.</p>
              </div>
              <div className="grid md:grid-cols-3 gap-4">
                <div className="md:col-span-1 border border-slate-800 rounded-xl bg-slate-900/40 p-2 space-y-2">
                  {conversations.map((conv) => (
                    <button
                      key={conv.conversation_id}
                      onClick={() => { setSelectedConvId(conv.conversation_id); setDraftMessage(conv.draft_response || ''); }}
                      className={`w-full text-left p-3 rounded-lg border space-y-1 ${
                        selectedConv?.conversation_id === conv.conversation_id
                          ? 'border-indigo-500/50 bg-indigo-950/30'
                          : 'border-slate-800 bg-slate-950 hover:border-slate-700'
                      }`}
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-semibold text-xs text-slate-200">{conv.client_name}</span>
                        {conv.awaiting_approval && <Badge tone="amber">approval</Badge>}
                      </div>
                      <div className="text-[11px] text-slate-400">{conv.job_title}</div>
                      <div className="text-[10px] font-mono text-indigo-400">{conv.intent}</div>
                    </button>
                  ))}
                </div>

                <div className="md:col-span-2 border border-slate-800 rounded-xl bg-slate-900/50 p-4 space-y-4">
                  {selectedConv ? (
                    <>
                      <div className="space-y-2">
                        {(selectedConv.history || []).map((msg: any, idx: number) => (
                          <div key={idx} className={`p-3 rounded-lg text-xs border ${msg.sender === 'client' ? 'bg-slate-950 border-slate-800' : 'bg-indigo-950/20 border-indigo-900/40 ml-6'}`}>
                            <div className="font-bold text-slate-400 mb-1">{msg.sender === 'client' ? selectedConv.client_name : 'You'}</div>
                            <p className="text-slate-200">{msg.text}</p>
                            <div className="text-[10px] text-slate-600 mt-1">{msg.timestamp}</div>
                          </div>
                        ))}
                      </div>

                      <div className="p-4 rounded-xl border border-indigo-500/30 bg-slate-950 space-y-3">
                        <div className="flex flex-wrap justify-between items-center gap-2 text-xs">
                          <span className="font-semibold text-indigo-300">Suggested response · {selectedConv.intent}</span>
                          {selectedConv.awaiting_approval && <Badge tone="amber">requires approval</Badge>}
                        </div>
                        <textarea
                          rows={4}
                          value={draftMessage}
                          onChange={(e) => setDraftMessage(e.target.value)}
                          placeholder="No draft pending. You can write a reply."
                          className="w-full bg-slate-900 border border-slate-800 rounded-lg p-2.5 text-xs text-slate-200 focus:outline-none focus:border-indigo-500"
                        />
                        {selectedConv.suggested_slots?.length > 0 && (
                          <div className="flex flex-wrap gap-1.5 text-[10px] text-slate-400">
                            <Calendar className="w-3.5 h-3.5" />
                            {selectedConv.suggested_slots.map((slot: string) => <span key={slot} className="px-1.5 py-0.5 rounded bg-slate-800">{slot}</span>)}
                          </div>
                        )}
                        <div className="flex justify-between items-center gap-2">
                          <span className="text-[11px] text-slate-500">Idempotent send through the marketplace port</span>
                          <div className="flex gap-2">
                            <button onClick={() => handleSendMessage('reject')} className="px-3 py-2 rounded-lg border border-rose-800 bg-rose-950/30 text-xs text-rose-300 hover:bg-rose-900/50">Reject</button>
                            <button onClick={() => handleSendMessage('approve')} className="px-4 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-xs font-semibold text-white flex items-center gap-1.5">
                              <Send className="w-3.5 h-3.5" /> Approve & send
                            </button>
                          </div>
                        </div>
                      </div>
                    </>
                  ) : <div className="text-sm text-slate-500">No conversations.</div>}
                </div>
              </div>
            </div>
          )}

          {activeTab === 'runs' && (
            <div className="max-w-6xl mx-auto space-y-5">
              <div>
                <h2 className="text-2xl font-bold tracking-tight">Agent Run Viewer</h2>
                <p className="text-sm text-slate-400">Node-by-node trace persisted by the LangGraph SQLite checkpointer.</p>
              </div>

              {streamLog.length > 0 && (
                <div className="p-4 rounded-xl border border-indigo-500/40 bg-slate-900/60 space-y-2">
                  <div className="flex items-center gap-2 text-xs font-bold text-indigo-400">
                    <Terminal className="w-4 h-4" /> Latest graph execution
                  </div>
                  <div className="space-y-1 font-mono text-[11px] text-slate-300 max-h-48 overflow-y-auto">
                    {streamLog.map((line, idx) => <div key={idx}>{line}</div>)}
                  </div>
                </div>
              )}

              <div className="space-y-3">
                {!runs.length && (
                  <div className="p-10 text-center rounded-xl border border-dashed border-slate-800 text-slate-500 text-sm">
                    No runs yet. Run a job from the inbox to populate the trace viewer.
                  </div>
                )}
                {runs.map((run) => (
                  <button
                    key={run.run_id}
                    onClick={() => setSelectedRunId(run.run_id)}
                    className={`w-full text-left p-4 rounded-xl border transition ${
                      selectedRun?.run_id === run.run_id ? 'border-indigo-500/40 bg-indigo-950/20' : 'border-slate-800 bg-slate-900/40 hover:border-slate-700'
                    }`}
                  >
                    <div className="flex flex-wrap justify-between items-center gap-2">
                      <div>
                        <div className="font-semibold text-sm text-slate-200">{run.job_title || run.job_id}</div>
                        <div className="text-[11px] text-slate-500">{run.run_id} · {run.persona || 'persona'} · {run.status}</div>
                      </div>
                      <div className="flex flex-wrap items-center gap-3 text-[11px] text-slate-400">
                        <Badge tone={run.decision === 'bid' ? 'green' : 'amber'}>{run.decision}</Badge>
                        <span>{run.total_latency_ms} ms</span>
                        <span>{run.execution === 'local_deterministic' ? 'local deterministic' : `${run.tokens_used} tokens`}</span>
                        <span className="text-emerald-400">${Number(run.cost_usd || 0).toFixed(4)}</span>
                      </div>
                    </div>
                    {selectedRun?.run_id === run.run_id && (
                      <div className="mt-3 pt-3 border-t border-slate-800 space-y-2">
                        {run.skip_reason && <div className="text-xs text-amber-300">{run.skip_reason}</div>}
                        <div className="flex flex-wrap gap-1.5">
                          {(run.nodes || []).map((node: string, idx: number) => (
                            <span key={idx} className="px-2 py-1 rounded bg-slate-950 border border-slate-800 text-[10px] font-mono text-slate-300">{node}</span>
                          ))}
                        </div>
                        {(run.traces || []).slice(-4).map((trace: any, idx: number) => (
                          <div key={idx} className="text-[10px] font-mono text-slate-500">{JSON.stringify(trace)}</div>
                        ))}
                        {run.submission && (
                          <div className="text-[11px] text-emerald-300">Submission: {run.submission.submission_id} · {run.submission.status}</div>
                        )}
                      </div>
                    )}
                  </button>
                ))}
              </div>
            </div>
          )}

          {activeTab === 'analytics' && (
            <div className="max-w-6xl mx-auto space-y-5">
              <div>
                <h2 className="text-2xl font-bold tracking-tight">Analytics</h2>
                <p className="text-sm text-slate-400">{analytics?.note || "Derived from the local GigSim demo store; not a production measurement."}</p>
              </div>
              <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
                {[
                  { label: 'Reply rate', value: `${Math.round((analytics?.reply_rate || 0) * 100)}%`, sub: 'simulated baseline' },
                  { label: 'Hire rate', value: `${Math.round((analytics?.hire_rate || 0) * 100)}%`, sub: 'simulated baseline' },
                  { label: 'Connects spent', value: analytics?.connects_spent ?? 0, sub: 'GigSim sandbox' },
                  { label: 'p95 / proposal', value: analytics?.p95_latency_sec ? `${analytics.p95_latency_sec}s` : 'n/a', sub: 'measured graph runs' },
                ].map((stat) => (
                  <div key={stat.label} className="p-4 rounded-xl border border-slate-800 bg-slate-900/50 space-y-1">
                    <span className="text-xs text-slate-400">{stat.label}</span>
                    <div className="text-2xl font-bold text-slate-100">{stat.value}</div>
                    <span className="text-[10px] text-emerald-400 font-mono">{stat.sub}</span>
                  </div>
                ))}
              </div>
              <div className="grid md:grid-cols-2 gap-4">
                <div className="p-4 rounded-xl border border-slate-800 bg-slate-900/40 space-y-2">
                  <h3 className="text-sm font-semibold text-slate-200">Reply rate by category</h3>
                  {(analytics?.category_metrics || []).map((row: any) => (
                    <div key={row.category} className="space-y-1">
                      <div className="flex justify-between text-[11px]"><span className="text-slate-400">{row.category}</span><span className="text-slate-300">{row.reply_rate}</span></div>
                      <div className="h-1.5 rounded bg-slate-800 overflow-hidden"><div className="h-full bg-indigo-500" style={{ width: row.reply_rate }} /></div>
                    </div>
                  ))}
                </div>
                <div className="p-4 rounded-xl border border-slate-800 bg-slate-900/40 space-y-2">
                  <h3 className="text-sm font-semibold text-slate-200">Top rejection reasons</h3>
                  {(analytics?.top_rejection_reasons || []).map((row: any) => (
                    <div key={row.reason} className="flex justify-between text-[11px] p-2 rounded bg-slate-950/60 border border-slate-800">
                      <span className="text-slate-400">{row.reason}</span><span className="text-slate-300 font-mono">{row.count}</span>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}

          {activeTab === 'settings' && (
            <div className="max-w-6xl mx-auto space-y-5">
              <div>
                <h2 className="text-2xl font-bold tracking-tight">Settings & Long-Term Memory</h2>
                <p className="text-sm text-slate-400">Inspect and delete what GigBid learned from your edits and winning outcomes.</p>
              </div>

              <div className="grid md:grid-cols-2 gap-4">
                <div className="p-5 rounded-xl border border-slate-800 bg-slate-900/50 space-y-3">
                  <div className="flex justify-between items-center border-b border-slate-800 pb-2">
                    <h3 className="font-semibold text-sm text-slate-200">Style Memory</h3>
                    <span className="text-xs font-mono text-slate-400">{memoryItems.style_rules.length} rules</span>
                  </div>
                  <div className="space-y-2">
                    {memoryItems.style_rules.map((rule) => (
                      <div key={rule.rule_id} className="p-2.5 rounded-lg border border-slate-800 bg-slate-950 flex justify-between items-start gap-2 text-xs">
                        <div>
                          <span className="font-mono text-[10px] text-indigo-400">{rule.rule_id}</span>
                          <p className="text-slate-300">{rule.instruction}</p>
                          <span className="text-[10px] text-slate-600">{rule.source}</span>
                        </div>
                        <button onClick={() => handleDeleteStyleRule(rule.rule_id)} className="text-slate-500 hover:text-rose-400 p-1" aria-label={`Delete ${rule.rule_id}`}>
                          <Trash2 className="w-4 h-4" />
                        </button>
                      </div>
                    ))}
                  </div>
                  <div className="flex gap-2">
                    <input
                      value={newStyleRule}
                      onChange={(e) => setNewStyleRule(e.target.value)}
                      placeholder="e.g. Never open with 'I hope this finds you well'"
                      className="flex-1 bg-slate-950 border border-slate-800 rounded-lg px-2.5 py-2 text-xs focus:outline-none focus:border-indigo-500"
                    />
                    <button onClick={handleAddStyleRule} className="px-3 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-xs text-white flex items-center gap-1">
                      <Plus className="w-3.5 h-3.5" /> Add
                    </button>
                  </div>
                </div>

                <div className="p-5 rounded-xl border border-slate-800 bg-slate-900/50 space-y-3">
                  <div className="flex justify-between items-center border-b border-slate-800 pb-2">
                    <h3 className="font-semibold text-sm text-slate-200">Outcome Memory</h3>
                    <span className="text-xs font-mono text-slate-400">{memoryItems.outcome_patterns.length} patterns</span>
                  </div>
                  <div className="space-y-2">
                    {memoryItems.outcome_patterns.map((item, idx) => (
                      <div key={idx} className="p-2.5 rounded-lg border border-slate-800 bg-slate-950 text-xs space-y-1">
                        <div className="font-semibold text-indigo-300">{item.category}</div>
                        <p className="text-slate-400">{item.winning_pattern}</p>
                      </div>
                    ))}
                  </div>
                </div>
              </div>

              <div className="grid md:grid-cols-3 gap-4">
                <div className="p-4 rounded-xl border border-slate-800 bg-slate-900/40 space-y-1 text-xs">
                  <h3 className="font-semibold text-sm text-slate-200">Reviewer account</h3>
                  <div className="text-slate-400">{user?.username}</div>
                  <div className="font-mono text-[10px] text-slate-500">{loginEmail}</div>
                  <div className="text-slate-500">{user?.connected_account}</div>
                </div>
                <div className="p-4 rounded-xl border border-slate-800 bg-slate-900/40 space-y-1 text-xs">
                  <h3 className="font-semibold text-sm text-slate-200">Budgets</h3>
                  <div className="flex justify-between"><span className="text-slate-400">Weekly Connects</span><span className="text-slate-200">{user?.weekly_connects_budget}</span></div>
                  <div className="flex justify-between"><span className="text-slate-400">Autonomy</span><span className="text-slate-200">{user?.autonomy_level}</span></div>
                  <div className="text-slate-500">Auto-skip is allowed; auto-send is never allowed.</div>
                </div>
                <div className="p-4 rounded-xl border border-slate-800 bg-slate-900/40 space-y-2 text-xs">
                  <h3 className="font-semibold text-sm text-slate-200">Marketplace</h3>
                  <div className="flex justify-between"><span className="text-slate-400">Mode</span><span className="text-slate-200">GigSim</span></div>
                  <button onClick={() => setDegraded(!degraded)} className={`w-full py-1.5 rounded border text-[10px] font-mono ${degraded ? 'border-rose-500 text-rose-300 bg-rose-950/30' : 'border-slate-700 text-slate-400 bg-slate-950'}`}>
                    {degraded ? 'Degraded mode ON' : 'Simulate outage'}
                  </button>
                  <div className="text-slate-500 flex items-center gap-1"><Zap className="w-3 h-3" /> Signed-in sandbox only</div>
                </div>
              </div>
            </div>
          )}
        </div>
      </main>
    </div>
  );
}