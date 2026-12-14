'use client';

import { useEffect, useMemo, useState } from "react";
import type { ReactNode } from "react";
import {
  Activity, ArrowUpRight, BriefcaseBusiness, Check, CheckCircle2, ChevronRight,
  Clock3, ExternalLink, Filter, Globe2, LayoutDashboard, LoaderCircle, MapPin,
  Radar, Search, Settings2, ShieldCheck, Sparkles, Target, Wifi, XCircle, Zap,
} from "lucide-react";

type View = "dashboard" | "discover" | "opportunities" | "settings";
type Service = "graphic" | "web" | "ai";
type Intent = "HOT" | "WARM" | "POTENTIAL" | "LOW";

type Lead = {
  id: string;
  title: string;
  excerpt: string;
  source_id: string;
  source_name: string;
  original_url: string;
  published_at: string | null;
  discovered_at: string;
  author: string | null;
  profile_url: string | null;
  service: Service;
  requirements: string[];
  location: string | null;
  budget: string | null;
  intent: Intent;
  relevance_score: number;
  freshness_score: number;
  confidence: number;
  reasons: string[];
};

type Source = {
  id: string;
  name: string;
  description: string;
  access_method: string;
  auth_required: boolean;
  restrictions: string;
  homepage: string;
  status: string;
};

type SourceProgress = {
  source_id: string;
  service: string;
  status: "complete" | "failed";
  completed: number;
  total: number;
  qualified?: number;
  message?: string;
};

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? (process.env.NODE_ENV === "development" ? "http://127.0.0.1:8000" : "");
const apiUrl = (path: string) => API_BASE + path;

const NAV = [
  { id: "dashboard" as const, label: "Dashboard", icon: LayoutDashboard },
  { id: "discover" as const, label: "Discover", icon: Radar },
  { id: "opportunities" as const, label: "Opportunities", icon: BriefcaseBusiness },
  { id: "settings" as const, label: "Sources", icon: Settings2 },
];

const SERVICE_LABELS: Record<Service, string> = {
  graphic: "Graphic design",
  web: "Web development",
  ai: "AI & automation",
};

const SERVICE_COLORS: Record<Service, string> = {
  graphic: "violet",
  web: "blue",
  ai: "gold",
};

type ManualChannel = { name: string; description: string; url: string; label: string };

const MANUAL_CHANNELS: ManualChannel[] = [
  {
    name: "Facebook — Public South African posts",
    description: "Searches publicly indexed Facebook pages and posts for people asking for designers, website developers and AI specialists. Private groups and login-only content are excluded.",
    url: "https://www.google.com/search?q=" + encodeURIComponent('site:facebook.com ("looking for" OR "need a" OR "can anyone recommend") ("web designer" OR "graphic designer" OR "website developer" OR "AI developer") (Durban OR "KwaZulu-Natal" OR "South Africa")'),
    label: "Public social posts",
  },
  {
    name: "Facebook — Search public posts",
    description: "Opens Facebook's own public post search. Results depend on what Facebook makes visible to your account and region; review posts manually.",
    url: "https://www.facebook.com/search/posts/?q=" + encodeURIComponent('web designer South Africa'),
    label: "Social platform search",
  },
  {
    name: "LinkedIn — Public posts and hiring requests",
    description: "Targets public LinkedIn content where business owners and teams ask for website, design, branding or AI development help. Only publicly accessible posts are in scope.",
    url: "https://www.google.com/search?q=" + encodeURIComponent('site:linkedin.com/posts ("looking for" OR "need a" OR "seeking") ("web designer" OR "graphic designer" OR "AI developer") ("South Africa" OR Durban OR Johannesburg OR "Cape Town")'),
    label: "Public social posts",
  },
  {
    name: "LinkedIn — Content search",
    description: "Searches LinkedIn posts directly. Sign-in may be required by LinkedIn; ClientFinder does not access restricted content.",
    url: "https://www.linkedin.com/search/results/content/?keywords=" + encodeURIComponent('looking for web designer South Africa'),
    label: "Social platform search",
  },
  {
    name: "X — Public requests",
    description: "Finds public posts on X using buyer-intent phrases and South African location terms. Search results are opened on X and reviewed manually.",
    url: "https://x.com/search?q=" + encodeURIComponent('("looking for" OR "need a") ("web designer" OR "graphic designer" OR "AI developer") ("South Africa" OR Durban OR Johannesburg)'),
    label: "Public social posts",
  },
  {
    name: "Instagram — Public business posts",
    description: "Search-engine route for public Instagram posts and business pages mentioning website redesigns, branding or design requests. Instagram may restrict viewing or search.",
    url: "https://www.google.com/search?q=" + encodeURIComponent('site:instagram.com ("need a logo" OR "looking for a designer" OR "website redesign") ("South Africa" OR Durban OR KZN)'),
    label: "Indexed social posts",
  },
  {
    name: "TikTok — Public requests",
    description: "Searches indexed public TikTok pages for business owners discussing website, branding and AI project needs. Not a private-content scraper.",
    url: "https://www.google.com/search?q=" + encodeURIComponent('site:tiktok.com ("looking for a web designer" OR "need a website" OR "looking for a graphic designer") "South Africa"'),
    label: "Indexed social posts",
  },
  {
    name: "Google — South African client requests",
    description: "Searches the wider public web for direct requests and recommendations across Durban, KZN and major South African cities.",
    url: "https://www.google.com/search?q=" + encodeURIComponent('("looking for" OR "need a" OR "can anyone recommend") ("web designer" OR "website developer" OR WordPress) ("South Africa" OR Durban OR "KwaZulu-Natal" OR Johannesburg OR "Cape Town" OR Pretoria)'),
    label: "Web search",
  },
  {
    name: "Google — Graphic design enquiries",
    description: "Finds public pages mentioning logo design, branding, graphic design and print requests in South Africa.",
    url: "https://www.google.com/search?q=" + encodeURIComponent('("logo designer" OR "graphic designer" OR branding OR "need a logo") ("South Africa" OR Durban OR KZN OR Johannesburg OR "Cape Town")'),
    label: "Web search",
  },
  {
    name: "Google — AI development requests",
    description: "Targets AI developers, custom chatbots, trading bots, agents and business automation projects.",
    url: "https://www.google.com/search?q=" + encodeURIComponent('("AI developer" OR "AI chatbot" OR "trading bot" OR "business automation") ("South Africa" OR Durban OR Johannesburg OR "Cape Town" OR remote)'),
    label: "Web search",
  },
  {
    name: "Bing — South Africa social and web opportunities",
    description: "Alternative index for public social posts, community pages and direct service requests.",
    url: "https://www.bing.com/search?q=" + encodeURIComponent('("looking for" OR "need a") ("web designer" OR "graphic designer" OR "AI developer") ("South Africa" OR Durban OR "KwaZulu-Natal")'),
    label: "Alternative search index",
  },
  {
    name: "DuckDuckGo — South Africa social and web opportunities",
    description: "Alternative search route for publicly indexed requests and social pages.",
    url: "https://duckduckgo.com/?q=" + encodeURIComponent('("looking for" OR "need a") ("web designer" OR "graphic designer" OR "AI developer") ("South Africa" OR Durban OR "KwaZulu-Natal")'),
    label: "Alternative search index",
  },
  {
    name: "Website Design Community of South Africa",
    description: "South African web community with specialist groups, jobs, freelance gigs and business quote requests. Review public listings manually.",
    url: "https://www.webdesignsouthafrica.co.za/",
    label: "Local community",
  },
  {
    name: "Freelance Hub SA",
    description: "South African freelance marketplace with public activity for web development and graphic design projects. Browse public listings manually.",
    url: "https://www.freelancehubsa.co.za/",
    label: "Local project listings",
  },
  {
    name: "MyBroadband Forum",
    description: "South African technology and business discussions. Browse public threads manually; forum RSS access can be intermittent.",
    url: "https://mybroadband.co.za/forum/",
    label: "Local forum",
  },
];

function timeAgo(value: string | null): string {
  if (!value) return "Date not supplied";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "Date not supplied";
  const hours = Math.max(0, Math.floor((Date.now() - date.getTime()) / 3600000));
  if (hours < 1) return "Less than 1 hour ago";
  if (hours < 24) return String(hours) + "h ago";
  return String(Math.floor(hours / 24)) + "d ago";
}

function formatDate(value: string | null): string {
  if (!value) return "Not supplied by source";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? "Not supplied by source" :
    new Intl.DateTimeFormat(undefined, { dateStyle: "medium", timeStyle: "short" }).format(date);
}

function IntentBadge({ intent }: { intent: Intent }) {
  return <span className={"intent-badge intent-" + intent.toLowerCase()}>{intent}</span>;
}

function Score({ value, label }: { value: number; label: string }) {
  return (
    <div className="score-item">
      <div className="score-track"><span style={{ width: value + "%" }} /></div>
      <div className="score-label"><strong>{value}</strong><span>{label}</span></div>
    </div>
  );
}

function LeadCard({ lead }: { lead: Lead }) {
  return (
    <article className="lead-card">
      <div className="lead-topline">
        <span className={"service-chip service-" + SERVICE_COLORS[lead.service]}>{SERVICE_LABELS[lead.service]}</span>
        <IntentBadge intent={lead.intent} />
        <span className="lead-age"><Clock3 size={13} />{timeAgo(lead.published_at)}</span>
      </div>
      <h3>{lead.title}</h3>
      <p className="lead-excerpt">{lead.excerpt}</p>
      {lead.requirements.length > 0 && (
        <div className="tag-row">{lead.requirements.slice(0, 4).map((item) => <span className="requirement-tag" key={item}>{item}</span>)}</div>
      )}
      <div className="lead-meta">
        <span><Globe2 size={13} />{lead.source_name}</span>
        {lead.location && <span><MapPin size={13} />{lead.location}</span>}
        {lead.budget && <span className="budget-tag">{lead.budget}</span>}
        {lead.author && <span>by {lead.author}</span>}
      </div>
      <div className="lead-bottom">
        <div className="lead-scores">
          <Score value={lead.relevance_score} label="relevance" />
          <Score value={lead.freshness_score} label="freshness" />
          <Score value={lead.confidence} label="confidence" />
        </div>
        <a className="source-link" href={lead.original_url} target="_blank" rel="noopener noreferrer">Original post <ExternalLink size={14} /></a>
      </div>
      <details className="why-details">
        <summary>Why this was identified</summary>
        <ul>{lead.reasons.map((reason, index) => <li key={index}>{reason}</li>)}</ul>
        <div className="published-line">Published: {formatDate(lead.published_at)}</div>
      </details>
    </article>
  );
}

export default function Home() {
  const [activeView, setActiveView] = useState<View>("dashboard");
  const [apiStatus, setApiStatus] = useState<"checking" | "online" | "offline">("checking");
  const [sources, setSources] = useState<Source[]>([]);
  const [leads, setLeads] = useState<Lead[]>([]);
  const [services, setServices] = useState<Service[]>(["graphic", "web", "ai"]);
  const [region, setRegion] = useState<"south-africa-remote" | "global">("south-africa-remote");
  const [freshnessDays, setFreshnessDays] = useState(14);
  const [intentFilter, setIntentFilter] = useState<"ALL" | Intent>("ALL");
  const [serviceFilter, setServiceFilter] = useState<"ALL" | Service>("ALL");
  const [running, setRunning] = useState(false);
  const [progress, setProgress] = useState(0);
  const [totalTasks, setTotalTasks] = useState(0);
  const [sourceProgress, setSourceProgress] = useState<SourceProgress[]>([]);
  const [runSummary, setRunSummary] = useState<{ duplicates_removed: number; sources_failed: number; sources_succeeded: number } | null>(null);
  const [message, setMessage] = useState("");
  const [lastRun, setLastRun] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    fetch(apiUrl("/api/health"))
      .then((response) => { if (!response.ok) throw new Error("Offline"); return response.json(); })
      .then(() => { if (active) setApiStatus("online"); })
      .catch(() => { if (active) setApiStatus("offline"); });
    fetch(apiUrl("/api/v1/sources"))
      .then((response) => { if (!response.ok) throw new Error("Unavailable"); return response.json(); })
      .then((data) => { if (active) setSources(data.sources || []); })
      .catch(() => undefined);
    if ("serviceWorker" in navigator) {
      navigator.serviceWorker.register("/sw.js").catch(() => undefined);
    }
    return () => { active = false; };
  }, []);

  const visibleLeads = useMemo(() => leads
    .filter((lead) => serviceFilter === "ALL" || lead.service === serviceFilter)
    .filter((lead) => intentFilter === "ALL" || lead.intent === intentFilter)
    .sort((a, b) => (b.relevance_score * 0.55 + b.freshness_score * 0.45) - (a.relevance_score * 0.55 + a.freshness_score * 0.45)),
  [leads, serviceFilter, intentFilter]);

  const hotCount = leads.filter((lead) => lead.intent === "HOT").length;
  const graphicCount = leads.filter((lead) => lead.service === "graphic").length;
  const webCount = leads.filter((lead) => lead.service === "web").length;
  const aiCount = leads.filter((lead) => lead.service === "ai").length;

  const pageCopy: Record<View, [string, string, string]> = {
    dashboard: ["YOUR DISCOVERY WORKSPACE", "Find your next client.", "Search public conversations for people who are already asking for help."],
    discover: ["DISCOVERY ENGINE", "Search with intent.", "Choose what to search, then launch a fresh discovery run."],
    opportunities: ["CURRENT SESSION", "Your opportunities.", "Results from this search session only. Nothing is saved to a database."],
    settings: ["SOURCE DIRECTORY", "Connected discovery sources.", "See where ClientFinder searches and how each connection accesses public information."],
  };
  const copy = pageCopy[activeView];

  async function startSearch() {
    if (running) return;
    setRunning(true);
    setActiveView("discover");
    setLeads([]);
    setSourceProgress([]);
    setRunSummary(null);
    setProgress(0);
    setTotalTasks(0);
    setMessage("Connecting to the discovery engine. A sleeping Render service may take a little while to wake.");
    try {
      const response = await fetch(apiUrl("/api/v1/discover"), {
        method: "POST",
        headers: { "Content-Type": "application/json", "Accept": "text/event-stream" },
        body: JSON.stringify({ services, region, freshness_days: freshnessDays, limit_per_source: 8 }),
      });
      if (!response.ok || !response.body) throw new Error("Discovery request failed (" + response.status + ").");
      setMessage("Connected. Searching public sources…");
      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";

      function handleEvent(block: string) {
        const line = block.split("\n").find((item) => item.startsWith("data: "));
        if (!line) return;
        const event = JSON.parse(line.slice(6));
        if (event.type === "started") {
          setTotalTasks(event.total_tasks);
          setMessage(event.message);
        } else if (event.type === "lead") {
          setLeads((current) => current.some((item) => item.id === event.lead.id) ? current : [...current, event.lead]);
        } else if (event.type === "source_progress") {
          setProgress(event.completed);
          setSourceProgress((current) => [...current.filter((item) => !(item.source_id === event.source_id && item.service === event.service)), event]);
        } else if (event.type === "complete") {
          setProgress(event.completed_tasks);
          setRunSummary({
            duplicates_removed: event.duplicates_removed,
            sources_failed: event.sources_failed,
            sources_succeeded: event.sources_succeeded,
          });
          setLastRun(new Date().toISOString());
          setMessage(event.message);
        }
      }

      while (true) {
        const result = await reader.read();
        if (result.done) break;
        buffer += decoder.decode(result.value, { stream: true });
        const blocks = buffer.split("\n\n");
        buffer = blocks.pop() || "";
        blocks.forEach(handleEvent);
      }
      if (buffer.trim()) handleEvent(buffer);
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "An unexpected discovery error occurred.");
    } finally {
      setRunning(false);
    }
  }

  function toggleService(service: Service) {
    setServices((current) => current.includes(service)
      ? (current.length === 1 ? current : current.filter((item) => item !== service))
      : [...current, service]);
  }

  return (
    <main className="app-shell">
      <aside className="sidebar">
        <div className="brand-lockup">
          <div className="brand-mark"><Radar size={22} strokeWidth={1.8} /></div>
          <div><div className="brand-name">Client<span>Finder</span></div><div className="brand-caption">PUBLIC OPPORTUNITY INTELLIGENCE</div></div>
        </div>
        <div className="sidebar-section-label">WORKSPACE</div>
        <nav className="side-nav" aria-label="Main navigation">
          {NAV.map(({ id, label, icon: Icon }) => (
            <button key={id} className={"nav-link " + (activeView === id ? "active" : "")} onClick={() => setActiveView(id)}>
              <Icon size={18} strokeWidth={1.8} /><span>{label}</span>
              {id === "opportunities" && leads.length > 0 && <b className="nav-count">{leads.length}</b>}
            </button>
          ))}
        </nav>
        <div className="sidebar-bottom">
          <div className="privacy-note"><ShieldCheck size={18} /><div><strong>Session-only results</strong><span>No database. No accounts. No saved leads.</span></div></div>
          <div className="api-status"><span className={"status-dot " + apiStatus} /><span>API {apiStatus}</span><span className="app-version">v0.1.0</span></div>
        </div>
      </aside>

      <section className="main-column">
        <header className="topbar">
          <div className="breadcrumbs"><span>CLIENTFINDER</span><ChevronRight size={13} /><b>{activeView.toUpperCase()}</b></div>
          <div className="topbar-right">
            <span className="system-label"><span className={"status-dot " + apiStatus} />{apiStatus === "online" ? "Discovery engine online" : apiStatus === "offline" ? "Engine unavailable" : "Connecting"}</span>
            <div className="profile-mark">CF</div>
          </div>
        </header>

        <div className="page-content">
          <div className="page-heading">
            <div><div className="eyebrow">{copy[0]}</div><h1>{copy[1]}</h1><p>{copy[2]}</p></div>
            <div className="session-indicator"><span className="pulse-dot" /> LIVE SESSION</div>
          </div>

          {activeView === "dashboard" && (
            <>
              <section className="hero-panel">
                <div className="hero-grid" />
                <div className="hero-copy">
                  <div className="hero-eyebrow"><Sparkles size={14} /> FIND PEOPLE WHO NEED YOUR SKILLS</div>
                  <h2>Real demand.<br /><em>Not random leads.</em></h2>
                  <p>Search public conversations for genuine requests for graphic design, web development and AI solutions.</p>
                  <button className="primary-button" onClick={startSearch} disabled={running}>
                    {running ? <LoaderCircle className="spin" size={17} /> : <Search size={17} />}
                    {running ? "Searching…" : "Search now"} <ArrowUpRight size={16} />
                  </button>
                  <div className="hero-footnote"><ShieldCheck size={13} /> Public sources only <span>·</span> No paid APIs <span>·</span> No stored leads</div>
                </div>
                <div className="hero-radar" aria-hidden="true">
                  <div className="radar-ring ring-a" /><div className="radar-ring ring-b" /><div className="radar-ring ring-c" />
                  <div className="radar-sweep" /><div className="radar-center"><Radar size={43} strokeWidth={1.25} /></div>
                  <div className="radar-point point-a" /><div className="radar-point point-b" /><div className="radar-point point-c" />
                  <div className="radar-caption">SIGNAL DETECTION <span>●</span></div>
                </div>
              </section>
              <section className="stats-grid">
                <Stat icon={<BriefcaseBusiness size={18} />} label="Found this session" value={leads.length} note="Live discoveries" />
                <Stat icon={<Zap size={18} />} label="HOT opportunities" value={hotCount} note="Active buying signals" accent />
                <Stat icon={<Globe2 size={18} />} label="Sources connected" value={sources.length} note="Public integrations" />
                <Stat icon={<Target size={18} />} label="Duplicates removed" value={runSummary?.duplicates_removed ?? 0} note="Within this search run" />
              </section>
              <section className="lower-grid">
                <div className="panel service-panel">
                  <PanelHeading title="Your service categories" sub="Three discovery lanes, one focused engine" />
                  <ServiceLine icon="✳" name="Graphic design" details="Logos, branding, print, marketing & UI/UX" count={graphicCount} />
                  <ServiceLine icon="⌘" name="Web development" details="WordPress, ecommerce, redesigns & custom builds" count={webCount} />
                  <ServiceLine icon="✧" name="AI & automation" details="AI agents, chatbots, trading tools & workflows" count={aiCount} />
                  <div className="panel-foot"><Activity size={14} /> Counts reset when this page session ends.</div>
                </div>
                <div className="panel recent-panel">
                  <PanelHeading title="Latest opportunities" sub="Fresh matches from this session" />
                  {leads.length === 0 ? (
                    <div className="empty-state compact"><div className="empty-symbol"><Radar size={21} /></div><strong>Nothing discovered yet</strong><span>Press Search now to scan connected sources.</span></div>
                  ) : leads.slice(0, 3).map((lead) => <div className="mini-lead" key={lead.id}><IntentBadge intent={lead.intent} /><div><strong>{lead.title}</strong><span>{lead.source_name} · {timeAgo(lead.published_at)}</span></div><ChevronRight size={15} /></div>)}
                </div>
              </section>
            </>
          )}

          {activeView === "discover" && (
            <section className="panel discover-panel">
              <div className="panel-heading discover-heading"><div><div className="panel-title">Configure your search</div><div className="panel-subtitle">Search starts only when you press the button.</div></div><span className="manual-chip"><Wifi size={13} /> MANUAL RUN</span></div>
              <div className="form-block">
                <div className="field-label">SERVICE CATEGORIES</div>
                <div className="service-select-grid">
                  {(["graphic", "web", "ai"] as Service[]).map((service) => (
                    <button key={service} className={"service-select " + (services.includes(service) ? "selected" : "")} onClick={() => toggleService(service)} aria-pressed={services.includes(service)}>
                      <span className="service-check">{services.includes(service) && <Check size={13} />}</span>
                      <span className={"service-select-icon icon-" + SERVICE_COLORS[service]}>{service === "graphic" ? "✳" : service === "web" ? "⌘" : "✧"}</span>
                      <span><strong>{SERVICE_LABELS[service]}</strong><small>{service === "graphic" ? "Brand, print & creative" : service === "web" ? "Websites & ecommerce" : "Agents & automation"}</small></span>
                    </button>
                  ))}
                </div>
              </div>
              <div className="filter-grid">
                <label className="form-field"><span>LOCATION FOCUS</span><select value={region} onChange={(event) => setRegion(event.target.value as typeof region)}><option value="south-africa-remote">South Africa + remote</option><option value="global">Worldwide</option></select></label>
                <label className="form-field"><span>FRESHNESS WINDOW</span><select value={freshnessDays} onChange={(event) => setFreshnessDays(Number(event.target.value))}><option value={1}>Last 24 hours</option><option value={3}>Last 3 days</option><option value={7}>Last 7 days</option><option value={14}>Last 14 days</option><option value={30}>Last 30 days</option></select></label>
              </div>
              <div className="search-action-row">
                <button className="primary-button search-wide" onClick={startSearch} disabled={running}>
                  {running ? <LoaderCircle className="spin" size={17} /> : <Search size={17} />}
                  {running ? "Searching public sources…" : "Search now"} <ArrowUpRight size={16} />
                </button>
                <span className="search-limit-note">A fresh search each time. No history is stored.</span>
              </div>
              {(running || message) && (
                <div className="run-status">
                  <div className="run-status-top"><div><span className={"run-pulse " + (running ? "active" : "")} />{running ? "DISCOVERY IN PROGRESS" : "LATEST RUN"}</div><strong>{totalTasks ? String(progress) + "/" + String(totalTasks) + " tasks" : "Starting…"}</strong></div>
                  <div className="progress-bar"><span style={{ width: totalTasks ? ((progress / totalTasks) * 100) + "%" : running ? "6%" : "0%" }} /></div>
                  <p>{message}</p>
                  {sourceProgress.length > 0 && <div className="progress-sources">{sourceProgress.slice(-6).map((item, index) => <div key={item.source_id + item.service + index}><span className={"small-status " + item.status} />{item.source_id.replaceAll("_", " ")}<em>{item.service}</em><b>{item.status === "complete" ? "+" + String(item.qualified ?? 0) : "Unavailable"}</b></div>)}</div>}
                  {runSummary && !running && <div className="run-summary"><span><CheckCircle2 size={14} /> {runSummary.sources_succeeded} tasks completed</span><span><XCircle size={14} /> {runSummary.sources_failed} failed</span><span>{runSummary.duplicates_removed} duplicates removed</span></div>}
                </div>
              )}
              <div className="compliance-note"><ShieldCheck size={16} /><span>ClientFinder only queries public endpoints and permitted sources. A source may be skipped when it rate-limits or blocks automated access.</span></div>
            </section>
          )}

          {activeView === "opportunities" && (
            <>
              <div className="results-toolbar">
                <div><strong>{visibleLeads.length}</strong><span> opportunities in this session</span></div>
                <div className="result-filters">
                  <label><Filter size={14} /><select value={serviceFilter} onChange={(event) => setServiceFilter(event.target.value as typeof serviceFilter)}><option value="ALL">All services</option><option value="graphic">Graphic design</option><option value="web">Web development</option><option value="ai">AI & automation</option></select></label>
                  <label><Target size={14} /><select value={intentFilter} onChange={(event) => setIntentFilter(event.target.value as typeof intentFilter)}><option value="ALL">All intent</option><option value="HOT">HOT</option><option value="WARM">WARM</option><option value="POTENTIAL">POTENTIAL</option></select></label>
                </div>
              </div>
              {visibleLeads.length === 0 ?
                <EmptyState title="No opportunities in this session" text={leads.length === 0 ? "Run a search to discover public requests. Results appear here as sources return them." : "No results match these filters. Adjust the filters to see the rest of your results."} action={() => setActiveView("discover")} /> :
                <div className="lead-list">{visibleLeads.map((lead) => <LeadCard key={lead.id} lead={lead} />)}</div>}
              {lastRun && <p className="results-disclaimer">Last run: {formatDate(lastRun)} · Results are temporary and disappear when this page is refreshed or closed.</p>}
            </>
          )}

          {activeView === "settings" && (
            <>
            <section className="panel source-directory">
              <PanelHeading title="Public source integrations" sub="Connected sources are listed separately from future candidates." />
              {sources.length === 0 ? <div className="empty-state"><div className="empty-symbol"><Globe2 size={22} /></div><strong>Source status unavailable</strong><span>Connect to the API to view configured integrations.</span></div> :
                sources.map((source) => (
                  <div className="source-row" key={source.id}>
                    <div className="source-icon"><Globe2 size={18} /></div>
                    <div className="source-info"><strong>{source.name}</strong><span>{source.description}</span><small>{source.access_method}</small><small>{source.restrictions}</small></div>
                    <div className="source-state"><span className="source-connected-dot" />Configured</div>
                    <a href={source.homepage} target="_blank" rel="noopener noreferrer" aria-label={"Open " + source.name}><ExternalLink size={15} /></a>
                  </div>
                ))}
              <div className="source-note"><ShieldCheck size={16} /><span>“Configured” means a source adapter exists in code. It does not guarantee that the source is currently reachable or returns matches.</span></div>
            </section>
              <section className="panel source-directory manual-directory">
                <PanelHeading title="More ways to find South African clients" sub="These channels do not rely on an API. Open the public search or source and review the original post yourself." />
                <div className="source-note"><ShieldCheck size={16} /><span>Social platform links and search-engine links cover public posts only. Some platforms require sign-in or restrict search; those results must be reviewed manually. ClientFinder does not access private groups, login-restricted content, or bypass platform controls.</span></div>
                {MANUAL_CHANNELS.map((channel) => (
                  <div className="source-row" key={channel.name}>
                    <div className="source-icon"><Globe2 size={18} /></div>
                    <div className="source-info"><strong>{channel.name}</strong><span>{channel.description}</span><small>{channel.label}</small></div>
                    <a href={channel.url} target="_blank" rel="noopener noreferrer" aria-label={"Open " + channel.name}><ExternalLink size={15} /></a>
                  </div>
                ))}
              </section>
            </>
          )}
        </div>
        <footer className="app-footer"><span>CLIENTFINDER <b>0.1.0</b></span><span>Public discovery · Session-only · Zero paid APIs</span></footer>
      </section>

      <nav className="mobile-nav" aria-label="Mobile navigation">
        {NAV.map(({ id, label, icon: Icon }) => <button key={id} className={activeView === id ? "active" : ""} onClick={() => setActiveView(id)}><Icon size={19} /><span>{label === "Sources" ? "Sources" : id}</span></button>)}
      </nav>
    </main>
  );
}

function Stat({ icon, label, value, note, accent = false }: { icon: ReactNode; label: string; value: number; note: string; accent?: boolean }) {
  return <div className={"stat-card " + (accent ? "accent" : "")}><div className="stat-top"><span>{label}</span><i>{icon}</i></div><strong>{value}</strong><small>{note}</small></div>;
}

function PanelHeading({ title, sub }: { title: string; sub: string }) {
  return <div className="panel-heading"><div><div className="panel-title">{title}</div><div className="panel-subtitle">{sub}</div></div></div>;
}

function ServiceLine({ icon, name, details, count }: { icon: string; name: string; details: string; count: number }) {
  return <div className="service-line"><span className="service-line-icon">{icon}</span><div><strong>{name}</strong><small>{details}</small></div><b>{count}</b></div>;
}

function EmptyState({ title, text, action }: { title: string; text: string; action: () => void }) {
  return <div className="empty-state results-empty"><div className="empty-symbol"><Radar size={24} /></div><strong>{title}</strong><span>{text}</span><button className="secondary-button" onClick={action}>Go to Discover <ChevronRight size={15} /></button></div>;
}
