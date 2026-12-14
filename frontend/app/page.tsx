'use client';

import { useEffect, useState } from "react";
import { Download, Globe, LoaderCircle, Search, Facebook, Mail, ExternalLink } from "lucide-react";
import "./facebook-discovery.css";

type BusinessContact = {
  business_name: string;
  facebook_url: string;
  website: string;
  emails: string[];
};

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? (process.env.NODE_ENV === "development" ? "http://127.0.0.1:8000" : "");

export default function Home() {
  const [searchTerm, setSearchTerm] = useState("Beauty Salon");
  const [results, setResults] = useState<BusinessContact[]>([]);
  const [txt, setTxt] = useState("");
  const [running, setRunning] = useState(false);
  const [progress, setProgress] = useState("Ready to search");
  const [stage, setStage] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    if ("serviceWorker" in navigator) {
      navigator.serviceWorker.register("/sw.js").catch(() => undefined);
    }
  }, []);

  async function startSearch() {
    if (running || searchTerm.trim().length < 2) return;
    setRunning(true);
    setResults([]);
    setTxt("");
    setError("");
    setStage("");
    setProgress("Starting silent discovery…");

    try {
      const response = await fetch(API_BASE + "/api/v1/facebook-discover", {
        method: "POST",
        headers: { "Content-Type": "application/json", "Accept": "text/event-stream" },
        body: JSON.stringify({
          search_term: searchTerm.trim(),
          pages_per_minute: 3,
          google_pages: 2,
          max_facebook_pages: 8,
        }),
      });
      if (!response.ok || !response.body) {
        throw new Error("Discovery request failed (" + response.status + ").");
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";

      function handleBlock(block: string) {
        const line = block.split("\n").find((item) => item.startsWith("data: "));
        if (!line) return;
        const event = JSON.parse(line.slice(6));
        if (event.type === "started") {
          setProgress(event.message);
        } else if (event.type === "progress") {
          setStage(event.stage === "google" ? "Google results page" : "Facebook business page");
          setProgress(event.stage + " · " + event.completed + " / " + event.total);
        } else if (event.type === "complete") {
          setResults(event.results || []);
          setTxt(event.txt || "");
          setProgress("Finished · " + String(event.count) + " businesses found");
        } else if (event.type === "error") {
          throw new Error(event.message || "Discovery stopped.");
        }
      }

      while (true) {
        const chunk = await reader.read();
        if (chunk.done) break;
        buffer += decoder.decode(chunk.value, { stream: true });
        const blocks = buffer.split("\n\n");
        buffer = blocks.pop() || "";
        blocks.forEach(handleBlock);
      }
      if (buffer.trim()) handleBlock(buffer);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "An unexpected error occurred.");
      setProgress("Search stopped");
    } finally {
      setRunning(false);
    }
  }

  function downloadTxt() {
    if (!txt) return;
    const blob = new Blob([txt], { type: "text/plain;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = "clientfinder-" + searchTerm.toLowerCase().replace(/[^a-z0-9]+/g, "-") + ".txt";
    document.body.appendChild(anchor);
    anchor.click();
    anchor.remove();
    URL.revokeObjectURL(url);
  }

  return (
    <main className="cf-shell">
      <div className="cf-wrap">
        <header className="cf-brand">
          <div className="cf-logo"><Search size={22} /></div>
          <div><h1>ClientFinder</h1><p>FACEBOOK BUSINESS DISCOVERY</p></div>
        </header>

        <section className="cf-panel">
          <div className="cf-eyebrow">SOUTH AFRICA FIRST</div>
          <h2 className="cf-heading">Find businesses with websites.</h2>
          <p className="cf-sub">Search Google for Facebook business pages, inspect each accessible page silently, and collect only the contact details Facebook displays.</p>

          <label className="cf-label" htmlFor="search-term">BUSINESS SEARCH TERM</label>
          <input
            id="search-term"
            className="cf-input"
            value={searchTerm}
            onChange={(event) => setSearchTerm(event.target.value)}
            placeholder="e.g. Beauty Salon, Plumber, Guest House"
            maxLength={120}
          />

          <button className="cf-button" onClick={startSearch} disabled={running || searchTerm.trim().length < 2}>
            {running ? <LoaderCircle className="cf-spin" size={18} /> : <Search size={18} />}
            {running ? "Searching silently…" : "Start discovery"}
          </button>

          <div className="cf-meta">
            <span><Globe size={13} /> 3 page loads per minute</span>
            <span><Facebook size={13} /> Public pages only</span>
            <span><Mail size={13} /> Business-domain emails only</span>
          </div>

          <div className="cf-status" aria-live="polite">
            <strong>{stage || "Discovery status"}</strong>
            {progress}
          </div>
          {error && <div className="cf-error">{error}</div>}
        </section>

        <div className="cf-results-head">
          <div><h2>Discovered businesses</h2><div className="cf-count">{results.length} results this session</div></div>
          <button className="cf-download" onClick={downloadTxt} disabled={!txt || running}>
            <Download size={15} /> Export TXT
          </button>
        </div>

        {results.length === 0 ? (
          <div className="cf-empty">{running ? "The discovery engine is processing Google and Facebook results." : "Your discovered businesses will appear here. No results are stored after the session."}</div>
        ) : results.map((item, index) => (
          <article className="cf-result" key={item.facebook_url + index}>
            <h3 className="cf-name">{item.business_name}</h3>
            <div className="cf-row"><Facebook size={15} /><a href={item.facebook_url} target="_blank" rel="noreferrer">{item.facebook_url} <ExternalLink size={11} /></a></div>
            {item.website && <div className="cf-row"><Globe size={15} /><a href={item.website} target="_blank" rel="noreferrer">{item.website} <ExternalLink size={11} /></a></div>}
            {item.emails?.map((email) => <div className="cf-row" key={email}><Mail size={15} /><span>{email}</span></div>)}
          </article>
        ))}

        <footer className="cf-footer">
          CLIENTFINDER · NO DATABASE · TXT EXPORT · MOBILE FIRST
        </footer>
      </div>
    </main>
  );
}
