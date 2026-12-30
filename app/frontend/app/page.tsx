"use client";
import { useState, useEffect, useCallback } from "react";
import { Button } from "@/components/ui/button";
import { ResultFigure } from "@/components/result";
import { QuestionPanel } from "@/components/question";
type Json = Record<string, any>;
const navigation = [
  { label: "Getting started", pages: ["Overview"] },
  { label: "Elicitation", pages: ["Elicitation"] },
  {
    label: "Operations",
    pages: ["Operation", "Policies", "Buildings / Zones", "Data ingest"],
  },
  {
    label: "Analytics & admin",
    pages: ["Analytics", "Research / Quality", "Settings / Roles"],
  },
];
const pageNames: Record<string, string> = {
  Operation: "Setpoint recommendations",
  Policies: "Policies",
  "Buildings / Zones": "Zones",
  "Data ingest": "Occupancy & preferences",
  Analytics: "Operations analytics",
  "Research / Quality": "Research & quality",
  "Settings / Roles": "Settings & roles",
};
function DemoEntry({
  busy,
  admin,
  onDemo,
}: {
  busy: boolean;
  admin: boolean;
  onDemo: () => void;
}) {
  return (
    <div className="notice demo-entry">
      <strong>Demo · Try a recommendation with simulated data</strong>
      <p>
        The console creates simulated occupants and preferred temperatures,
        then recommends a setpoint using the example policy (ε = 1).
      </p>
      {admin ? (
        <Button disabled={busy} onClick={onDemo}>
          Approve sample policy and run demo
        </Button>
      ) : (
        <p>
          An administrator must approve the sample policy. If a policy is already approved,
          open Setpoint recommendations, choose a zone and select DEMO.
          Generate simulated data, then calculate a recommendation.
        </p>
      )}
    </div>
  );
}
function Detail({ data }: { data: unknown }) {
  return (
    <details>
      <summary>View evidence and source data</summary>
      <pre>{JSON.stringify(data, null, 2)}</pre>
    </details>
  );
}
export default function Home() {
  const [token, setToken] = useState("");
  const [entry, setEntry] = useState("");
  const [user, setUser] = useState<Json | null>(null);
  const [tab, setTab] = useState("Overview");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [zones, setZones] = useState<Json[]>([]);
  const [zone, setZone] = useState("");
  const [policies, setPolicies] = useState<Json[]>([]);
  const [policy, setPolicy] = useState("");
  const [mode, setMode] = useState("DEMO");
  const [session, setSession] = useState("");
  const [sessionInput, setSessionInput] = useState("");
  const [state, setState] = useState<Json | null>(null);
  const [result, setResult] = useState<Json | null>(null);
  const [decision, setDecision] = useState<Json | null>(null);
  const [history, setHistory] = useState<Json[]>([]);
  const [report, setReport] = useState<Json | null>(null);
  const [settings, setSettings] = useState<Json | null>(null);
  const [budget, setBudget] = useState("0");
  const [now, setNow] = useState(() => Date.now());
  const [period, setPeriod] = useState("daily");
  const [weightMode, setWeightMode] = useState("uniform_grid");
  const [weightJson, setWeightJson] = useState("{}");
  const [epsilon, setEpsilon] = useState("1");
  const [kind, setKind] = useState("COMMON_FIXED");
  const [gridEps, setGridEps] = useState("{}");
  const [fallback, setFallback] = useState("");
  const [name, setName] = useState("Shared laboratory");
  const [site, setSite] = useState("Research building");
  const [domain, setDomain] = useState("preferences");
  const [payload, setPayload] = useState("[]");
  const [format, setFormat] = useState("JSON");
  const [actionValue, setActionValue] = useState("");
  const [note, setNote] = useState("");
  const [at, setAt] = useState("");
  const [message, setMessage] = useState("");
  const api = useCallback(
    async (path: string, method = "GET", body?: unknown, raw = false) => {
      const response = await fetch(`/api/v1${path}`, {
        method,
        headers: {
          Authorization: `Bearer ${token}`,
          "Content-Type": raw ? "text/plain" : "application/json",
        },
        body:
          body === undefined
            ? undefined
            : raw
              ? String(body)
              : JSON.stringify(body),
      });
      if (!response.ok) {
        const e = await response
          .json()
          .catch(() => ({ detail: response.statusText }));
        throw Error(
          typeof e.detail === "string" ? e.detail : JSON.stringify(e.detail),
        );
      }
      return response.json();
    },
    [token],
  );
  async function run(fn: () => Promise<void>) {
    setBusy(true);
    setError("");
    setMessage("");
    try {
      await fn();
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  }
  async function refresh() {
    const z = await api("/sites/zones");
    setZones(z);
    if (!zone && z.length) setZone(z[0].id);
    const p = await api("/policies");
    setPolicies(p);
    if (!policy && p.length) setPolicy(p[0].id);
    setHistory(await api("/operations/history"));
  }
  useEffect(() => {
    if (token)
      run(async () => {
        setUser(await api("/me"));
        await refresh();
        setSettings(await api("/settings"));
      });
  }, [token]);
  useEffect(() => {
    if (!session || !["COMPUTING", "READY"].includes(state?.status ?? ""))
      return;
    const timer = setInterval(() => {
      api(`/elicitation/${session}/next-or-response`)
        .then(setState)
        .catch((e) => setError(e.message));
    }, 2500);
    return () => clearInterval(timer);
  }, [session, state?.status, api]);
  const activeSession = ["READY", "IDLE", "COMPUTING"].includes(state?.status);
  const deadline = state?.time_budget_seconds
    ? Date.parse(state.created_at) + state.time_budget_seconds * 1000
    : null;
  const remaining =
    deadline === null ? null : Math.max(0, Math.ceil((deadline - now) / 1000));
  useEffect(() => {
    if (!activeSession || deadline === null) return;
    setNow(Date.now());
    const tick = window.setInterval(() => setNow(Date.now()), 250);
    return () => window.clearInterval(tick);
  }, [activeSession, deadline]);
  async function next() {
    setState(await api(`/elicitation/${session}/next-or-response`));
  }
  async function answer(response: number | string) {
    try {
      await api(`/elicitation/${session}/next-or-response`, "POST", {
        question_id: state?.question.id,
        response,
        request_id: crypto.randomUUID(),
      });
    } catch (error) {
      await next();
      throw error;
    }
    setResult(await api(`/elicitation/${session}/results`));
    await next();
  }
  async function startDemo() {
    const z = await api("/sites/zones", "POST", {
      site_name: "Demo building",
      name: "Demo zone",
    });
    const p = await api("/policies/draft", "POST", {
      zone_id: z.id,
      kind: "COMMON_FIXED",
      epsilon: 1,
      fallback_epsilon: 1,
      rationale:
        "The operator explicitly approved the demo policy. It uses a preset value for demonstration.",
    });
    await api(`/policies/${p.id}/approve`, "POST");
    const data = await api(`/demo/seed?zone_id=${z.id}`, "POST");
    const d = await api("/operations/decide", "POST", {
      zone_id: z.id,
      policy_id: p.id,
      operation_mode: "DEMO",
      at: data.at,
    });
    await refresh();
    setZone(z.id);
    setPolicy(p.id);
    setMode("DEMO");
    setAt(data.at);
    setDecision(d);
    setTab("Operation");
    setMessage(
      "Demo ready. Review the recommendation below, then record approval and application separately.",
    );
  }
  async function exportRun() {
    const r = await fetch(`/api/v1/exports/${session}`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    if (!r.ok) throw Error("Export failed");
    const url = URL.createObjectURL(await r.blob());
    const a = document.createElement("a");
    a.href = url;
    a.download = `npsdm-${session}.zip`;
    a.click();
    URL.revokeObjectURL(url);
  }
  if (!user)
    return (
      <main className="login card">
        <div className="eyebrow">NORMATIVE DECISION SUPPORT</div>
        <h1>NPSDM Console</h1>
        <a className="paper-link" href="/fig11.html" target="_blank" rel="noreferrer">
          Fig. 11 · Open the worked example ↗
        </a>
        <p className="muted">
            The two choices in the paper are an example. Select{" "}
            <strong>Continue comparing</strong> to try more groups after the second choice.
            For an adaptive survey, sign in and open Elicitation.
          </p>
        <p>Review shared setpoints and track how each decision was made.</p>
        <label htmlFor="access">Local access token</label>
        <input
          id="access"
          type="password"
          value={entry}
          onChange={(e) => setEntry(e.target.value)}
          autoComplete="off"
        />
        <p className="muted">
          Use the token provided by your administrator. The console holds it
          in memory while you are signed in.
        </p>
        {error && (
          <p role="alert" className="error">
            {error}
          </p>
        )}
        <Button disabled={busy || !entry} onClick={() => setToken(entry)}>
          Connect to console
        </Button>
      </main>
    );
  const q = state?.question;
  return (
    <div className="shell">
      <aside className="sidebar">
        <div className="brand">NPSDM</div>
        <div className="subtitle">OPERATOR CONSOLE / 01</div>
        <nav className="nav" aria-label="Main navigation">
          {navigation.map(({ label, pages }) => (
            <button
              key={label}
              className={pages.includes(tab) ? "active" : ""}
              aria-current={pages.includes(tab) ? "true" : undefined}
              onClick={() => setTab(pages[0])}
            >
              {label}
            </button>
          ))}
        </nav>
        <footer>
          Human-approved decisions
          <br />
          No autonomous HVAC actuation
          <br />
          {user.role} · {user.tenant}
        </footer>
      </aside>
      <main className="main">
        <header className="topbar">
          <div>
            <div className="eyebrow">SHARED SETPOINT DECISION MODEL</div>
            <h1>{tab}</h1>
              <a className="paper-link" href="/fig11.html" target="_blank" rel="noreferrer">
                Fig. 11 · Open the worked example ↗
              </a>
          </div>
          <div>
            <span className={`badge ${mode === "DEMO" ? "demo" : ""}`}>
              {mode} · {mode === "DEMO" ? "SIMULATED" : "ACTUAL"}
            </span>
            <Button
              variant="outline"
              onClick={() => {
                setUser(null);
                setToken("");
                setEntry("");
              }}
            >
              Sign out
            </Button>
          </div>
        </header>
        {error && (
          <div role="alert" className="error">
            {error}
          </div>
        )}
        {message && (
          <div role="status" className="notice">
            {message}
          </div>
        )}
        {navigation
          .filter(
            (group) => group.pages.length > 1 && group.pages.includes(tab),
          )
          .map((group) => (
            <nav
              key={group.label}
              className="workspace-nav actions"
              aria-label={group.label + " submenu"}
            >
              {group.pages.map((page) => (
                <Button
                  key={page}
                  variant={tab === page ? "default" : "outline"}
                  aria-current={tab === page ? "page" : undefined}
                  onClick={() => setTab(page)}
                >
                  {pageNames[page]}
                </Button>
              ))}
            </nav>
          ))}
        {tab === "Overview" && (
          <>
            <section className="card welcome">
              <span className="eyebrow">Getting started</span>
              <h2>Different preferences, one shared setpoint</h2>
              <p>
                One occupant prefers 22 °C and another prefers 26 °C.
                The room has one thermostat. Your choices show us{" "}
                <strong>whose discomfort to prioritize</strong> and how much weight
                to give it when setting the room temperature.
              </p>
              <p>
                An operator reviews the recommendation and approves or rejects it.
                Record separately whether anyone applied the setpoint.
              </p>
              <div className="actions">
                <Button
                  onClick={() =>
                    run(async () => {
                      const s = await api("/elicitation/sessions", "POST", {
                        time_budget_seconds: 300,
                        seed: 17,
                      });
                      setSession(s.id);
                      setState(s);
                      setResult(null);
                      setTab("Elicitation");
                    })
                  }
                >
                  Try the first question without data
                </Button>
                <Button
                  variant="outline"
                  disabled={busy || user.role !== "Admin"}
                  onClick={() => run(startDemo)}
                >
                  Approve sample policy and run demo
                </Button>
              </div>
              <p className="muted">
                The demo approves a sample policy (ε = 1) and runs it once with synthetic inputs.
                It uses a preset value and leaves equipment and actual observations untouched.
                Only an administrator can start it.
              </p>
            </section>
            <div className="grid">
              <section className="card">
                <h2>What you get</h2>
                <p>
                  <strong>1. Your decision parameter, ε</strong>
                  <br />
                  Your choices indicate the weight you give to average utility and to occupants
                  with the lowest utility. The estimate depends on the model.
                </p>
                <p>
                  <strong>2. A recommended setpoint</strong>
                  <br />
                  The console combines current preferences with the approved policy.
                </p>
                <p>
                  <strong>3. A decision history</strong>
                  <br />
                  Compare recommendations, approvals, reported actions and measured temperatures.
                </p>
              </section>
              <section className="card">
                <h2>What you need</h2>
                <p>
                  You can try a comparison immediately. For operations, enter a zone,
                  its current occupants and their recent preferred temperatures.
                </p>
                <p className="notice">
                  Practice in DEMO mode before entering actual data.
                  Indoor temperature alone cannot tell you what occupants prefer.
                </p>
                <p className="muted">
                  Zones: {zones.length} · Policies: {policies.length} ·
                  Decisions: {history.length}
                </p>
              </section>
            </div>
            <section className="card">
              <h2>From the first choice to daily operation</h2>
              <ol className="onboarding">
                {[
                  [
                    "1",
                    "Compare setpoints",
                    "Elicitation",
                    "Choose between two setpoints for each synthetic group. The console estimates a common ε and checks whether it varies across contexts.",
                  ],
                  [
                    "2",
                    "Create a zone",
                    "Buildings / Zones",
                    "Enter the building, zone and permitted temperature range. This zone links your data to the policy.",
                  ],
                  [
                    "3",
                    "Enter occupancy and preferences",
                    "Data ingest",
                    "Upload occupancy and preferred temperatures as CSV or JSON. DEMO generates simulated inputs for you.",
                  ],
                  [
                    "4",
                    "Review and approve a policy",
                    "Policies",
                    "Review the estimate or specify a policy. Choose a fallback for groups with insufficient evidence.",
                  ],
                  [
                    "5",
                    "Calculate and record a decision",
                    "Operation",
                    "Choose the zone, mode and approved policy. Record approval and actual application separately.",
                  ],
                  [
                    "6",
                    "Review changes and export records",
                    "Analytics",
                    "Compare recommended, applied and measured temperatures with observation coverage. Export a ZIP file from the survey session.",
                  ],
                ].map(([num, title, target, description]) => (
                  <li key={num}>
                    <span className="step-number">{num}</span>
                    <div>
                      <h3>{title}</h3>
                      <p>{description}</p>
                      <Button variant="outline" onClick={() => setTab(target)}>
                        Open {title}
                      </Button>
                    </div>
                  </li>
                ))}
              </ol>
            </section>
            <section className="card">
              <h2>Choose an operating mode</h2>
              <table>
                <thead>
                  <tr>
                    <th>Mode</th>
                    <th>When to use it</th>
                    <th>Data</th>
                  </tr>
                </thead>
                <tbody>
                  <tr>
                    <td>DEMO</td>
                    <td>Practice without site data</td>
                    <td>Simulated</td>
                  </tr>
                  <tr>
                    <td>REPLAY</td>
                    <td>Recalculate decisions using past observations</td>
                    <td>Recorded inputs</td>
                  </tr>
                  <tr>
                    <td>SHADOW</td>
                    <td>Compare recommendations with current conditions</td>
                    <td>Recorded inputs</td>
                  </tr>
                  <tr>
                    <td>ASSISTED_LIVE</td>
                    <td>Review recommendations and record application and confirmation</td>
                    <td>Recorded inputs</td>
                  </tr>
                </tbody>
              </table>
            </section>
          </>
        )}
        {tab === "Buildings / Zones" && (
          <div className="grid">
            <section className="card">
              <h2>Register a zone</h2>
              <label htmlFor="site">Building name</label>
              <input
                id="site"
                value={site}
                onChange={(e) => setSite(e.target.value)}
              />
              <label htmlFor="zone-name">Zone name</label>
              <input
                id="zone-name"
                value={name}
                onChange={(e) => setName(e.target.value)}
              />
              <p className="muted">
                Defaults: 18–28 °C, Asia/Seoul, a 60-minute observation window and
                15-minute decisions. Use the API to configure other settings.
              </p>
              <Button
                disabled={busy}
                onClick={() =>
                  run(async () => {
                    const z = await api("/sites/zones", "POST", {
                      site_name: site,
                      name,
                    });
                    setZone(z.id);
                    await refresh();
                    setMessage("Zone registered.");
                  })
                }
              >
                Register zone
              </Button>
            </section>
            <section className="card">
              <h2>Registered zones</h2>
              {zones.map((z) => (
                <div key={z.id}>
                  <h3>{z.name}</h3>
                  <p className="muted">
                    {z.min_c}–{z.max_c}°C · {z.timezone}
                  </p>
                  <Detail data={z} />
                </div>
              ))}
            </section>
          </div>
        )}
        {tab === "Elicitation" && (
          <>
            <section className="card">
              <h2>How do you choose a shared setpoint?</h2>
              <p className="muted">
                Choose one of two setpoints for each synthetic group. Your answers
                help estimate how you balance average utility against the lowest utility.
                The first question is ready immediately.
              </p>
              <div className="grid">
                <div>
                  <p className="muted" id="choice-guide">
                    The two questions in Fig. 11 illustrate the method.
                    The console uses your answers to choose further comparisons.
                    Choose Unlimited to remove the time limit. The survey can still end
                    when another question would provide little information.
                  </p>
                  <label htmlFor="budget">Survey time limit</label>
                  <select
                    id="budget"
                    aria-describedby="choice-guide"
                    value={budget}
                    onChange={(e) => setBudget(e.target.value)}
                  >
                    <option value="0">Unlimited</option>
                    <option value="300">5 minutes</option>
                    <option value="600">10 minutes</option>
                    <option value="1800">30 minutes</option>
                  </select>
                  <div className="actions">
                    <Button
                      disabled={busy}
                      onClick={() =>
                        run(async () => {
                          const s = await api("/elicitation/sessions", "POST", {
                            time_budget_seconds: Number(budget),
                            seed: 17,
                          });
                          setSession(s.id);
                          setState(s);
                          setResult(null);
                        })
                      }
                    >
                      Create session
                    </Button>
                  </div>
                </div>
                <div>
                  <label htmlFor="session">Existing session ID</label>
                  <input
                    id="session"
                    value={sessionInput}
                    onChange={(e) => setSessionInput(e.target.value)}
                  />
                  <div className="actions">
                    <Button
                      variant="outline"
                      onClick={() =>
                        run(async () => {
                          const r = await api(
                            `/elicitation/${sessionInput}/results`,
                          );
                          setSession(sessionInput);
                          setResult(r);
                          setState(
                            await api(
                              `/elicitation/${sessionInput}/next-or-response`,
                            ),
                          );
                        })
                      }
                    >
                      Continue session
                    </Button>
                  </div>
                </div>
              </div>
              {session && (
                <>
                  {activeSession && (
                    <p
                      className="survey-clock"
                      role="timer"
                      aria-label="Survey time remaining"
                    >
                      Time remaining{" "}
                      <strong>
                        {remaining === null
                          ? "Unlimited"
                          : `${String(Math.floor(remaining / 60)).padStart(2, "0")}:${String(remaining % 60).padStart(2, "0")}`}
                      </strong>
                      <small>
                        {remaining === 0
                          ? "Time is up. Select View results to see previous responses."
                          : "The timer includes time spent computing the next question."}
                      </small>
                    </p>
                  )}
                  <p className="muted">Session {session}</p>
                  <div className="actions">
                    <Button
                      disabled={busy || state?.status === "COMPUTING"}
                      onClick={() => run(next)}
                    >
                      Get next question
                    </Button>
                    <Button
                      variant="outline"
                      onClick={() =>
                        run(async () =>
                          setResult(
                            await api(`/elicitation/${session}/results`),
                          ),
                        )
                      }
                    >
                      View results
                    </Button>
                    <Button
                      variant="outline"
                      onClick={() =>
                        run(async () => {
                          await api(`/elicitation/${session}/resume`, "POST");
                          await next();
                        })
                      }
                    >
                      Resume paused session
                    </Button>
                    <Button variant="outline" onClick={() => run(exportRun)}>
                      Export records
                    </Button>
                    <Button
                      variant="outline"
                      onClick={() =>
                        run(async () => {
                          await api(`/elicitation/${session}/stop`, "POST");
                          setState({ ...state, status: "STOPPED" });
                        })
                      }
                    >
                      End session
                    </Button>
                  </div>
                </>
              )}
            </section>
            {state?.status === "COMPUTING" && (
              <section className="card" role="status">
                <h2>Preparing the next question based on your answer</h2>
                <p>
                  The console is evaluating both response paths. It displays the next
                  question when the calculation is complete and reuses the result
                  when a later session follows the same path.
                </p>
                <progress
                  aria-label="Candidate evaluation progress"
                  max={1}
                  value={state.progress}
                />
                <p>
                  {Math.round(state.progress * 100)}% · The server keeps working
                  if you close this page.
                </p>
              </section>
            )}
            {state &&
              !["IDLE", "READY", "COMPUTING"].includes(state.status) && (
                <div className="notice">
                  Session status:{" "}
                  {state.status === "TIME_BUDGET_ENDED"
                    ? "Time is up · 00:00"
                    : state.status}
                  <Detail data={state} />
                </div>
              )}
            {q && state?.status === "READY" && (
              <QuestionPanel
                key={q.id}
                question={q}
                busy={busy || remaining === 0}
                onAnswer={(value) => run(() => answer(value))}
              />
            )}
            {result && (
              <>
                <p className="muted">
                    The Bayesian estimate uses your responses so far. You can return
                    to the survey to compare more groups. The paper illustrates
                    how two choices can identify a representative policy.
                  </p>
                  <ResultFigure result={result} count={result.response_count} />
                <section className="card">
                  <h2>{result.stage} · Common ε benchmark</h2>
                  <Detail data={result.common} />
                  <div className="notice">
                    {result.deterministic.status} · The strict consistency interval and
                    the Bayesian credible set answer different questions. Conflicting intervals
                    alone cannot establish that moral preferences vary by context.
                  </div>
                  {result.stage === "COMMON" && (
                    <p className="muted">
                      The console switches to context-specific estimates if each of two
                      contexts has a nonempty set of consistent ε values and the two
                      sets have no values in common.
                    </p>
                  )}
                  <Detail data={result.deterministic} />
                  <h3>Sensitivity to priors, response models and grid resolution</h3>
                  <table>
                    <thead>
                      <tr>
                        <th>Assumption</th>
                        <th>Median ε</th>
                        <th>credible set</th>
                      </tr>
                    </thead>
                    <tbody>
                      {result.sensitivity?.map((v: Json) => (
                        <tr key={v.name}>
                          <td>{v.name}</td>
                          <td>{v.posterior.median.toFixed(3)}</td>
                          <td>{JSON.stringify(v.posterior.credible_set)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </section>
                {result.stage === "CONTEXTUAL" && (
                  <section className="card">
                    <h2>Context-specific ε and fixed-policy comparison</h2>
                    <div className="heatmap">
                      {Object.entries(result.grids).map(([g, v]) => {
                        const s = v as Json;
                        return (
                          <div
                            key={g}
                            className={`cell ${s.status !== "UNIDENTIFIED" ? "estimated" : ""}`}
                          >
                            {g}
                            <strong>
                              {s.status === "UNIDENTIFIED"
                                ? "Unidentified"
                                : s.median.toFixed(2)}
                            </strong>
                            {s.status === "UNIDENTIFIED"
                              ? "Prior-dependent"
                              : "Uncalibrated estimate"}
                          </div>
                        );
                      })}
                    </div>
                    <div className="notice">
                      The fixed policy minimizes expected regret across contexts.
                      Its ε represents an operational choice across different objectives.
                    </div>
                    <label htmlFor="weight-mode">Target distribution for the fixed policy</label>
                    <select
                      id="weight-mode"
                      value={weightMode}
                      onChange={(e) => setWeightMode(e.target.value)}
                    >
                      <option value="uniform_grid">Equal weights across 40 contexts</option>
                      <option value="observed_frequency">
                        Enter observed frequencies
                      </option>
                    </select>
                    {weightMode !== "uniform_grid" && (
                      <>
                        <label htmlFor="weights">
                          Weights for all contexts (JSON, sum = 1). Record the observation
                          period and data source in the policy rationale.
                        </label>
                        <textarea
                          id="weights"
                          value={weightJson}
                          onChange={(e) => setWeightJson(e.target.value)}
                        />
                        <Button
                          variant="outline"
                          disabled={!zone || busy}
                          onClick={() =>
                            run(async () => {
                              const w = await api(
                                `/analytics/grid-weights?zone_id=${zone}&mode=${mode}&lookback_days=30&smoothing=0`,
                              );
                              setWeightJson(JSON.stringify(w.weights, null, 2));
                              setMessage(
                                `Calculated weights from ${w.coverage_seconds} seconds of observation over the past 30 days.`,
                              );
                            })
                          }
                        >
                          Load observed frequencies
                        </Button>
                      </>
                    )}
                    <ZoneSelect zones={zones} zone={zone} setZone={setZone} />
                    <Button
                      disabled={busy}
                      onClick={() =>
                        run(async () => {
                          const f = await api(
                            `/elicitation/${session}/fixed-regret${zone ? `?zone_id=${zone}` : ""}`,
                            "POST",
                            weightMode === "uniform_grid"
                              ? null
                              : JSON.parse(weightJson),
                          );
                          setResult({ ...result, fixed_policy: f });
                        })
                      }
                    >
                      Calculate fixed-policy regret
                    </Button>
                    <p className="muted">
                      Fixed policy: {result.fixed_policy?.status ?? "Pending"} ·
                      Representative ε:{" "}
                      {String(result.fixed_policy?.epsilon ?? "Computing")} · Expected
                      regret:{" "}
                      {result.fixed_policy?.expected_regret?.toFixed(6) ?? "—"}
                    </p>
                    <Button
                      variant="outline"
                      onClick={() =>
                        run(async () =>
                          setResult(
                            await api(`/elicitation/${session}/results`),
                          ),
                        )
                      }
                    >
                      Refresh fixed-policy results
                    </Button>
                    <div className="actions">
                      <Button
                        variant="secondary"
                        onClick={() => {
                          setKind("CONTEXTUAL_BY_GRID");
                          setGridEps(
                            JSON.stringify(
                              Object.fromEntries(
                                Object.entries(result.grids)
                                  .filter(
                                    ([, v]) =>
                                      (v as Json).status !== "UNIDENTIFIED",
                                  )
                                  .map(([g, v]) => [g, (v as Json).median]),
                              ),
                              null,
                              2,
                            ),
                          );
                          setTab("Policies");
                        }}
                      >
                        Review identified policies by context
                      </Button>
                      <Button
                        disabled={!result.fixed_policy?.numerical_global_search}
                        variant="secondary"
                        onClick={() => {
                          setKind("REGRET_OPTIMAL_FIXED");
                          setEpsilon(String(result.fixed_policy.epsilon));
                          setTab("Policies");
                        }}
                      >
                        Review fixed ε policy
                      </Button>
                    </div>
                    <Detail data={result.fixed_policy} />
                  </section>
                )}
              </>
            )}
          </>
        )}
        {tab === "Policies" && (
          <div className="grid">
            <section className="card">
              <h2>Draft policy</h2>
              <ZoneSelect zones={zones} zone={zone} setZone={setZone} />
              <label htmlFor="kind">Policy type</label>
              <select
                id="kind"
                value={kind}
                onChange={(e) => setKind(e.target.value)}
              >
                <option>COMMON_FIXED</option>
                <option>CONTEXTUAL_BY_GRID</option>
                <option>REGRET_OPTIMAL_FIXED</option>
              </select>
              <label htmlFor="epsilon">ε (or infinity)</label>
              <input
                id="epsilon"
                value={epsilon}
                onChange={(e) => setEpsilon(e.target.value)}
              />
              <label htmlFor="grid-eps">ε by context (JSON)</label>
              <textarea
                id="grid-eps"
                value={gridEps}
                onChange={(e) => setGridEps(e.target.value)}
              />
              <label htmlFor="fallback">Fallback ε for unidentified or out-of-range groups (optional)</label>
              <input
                id="fallback"
                value={fallback}
                onChange={(e) => setFallback(e.target.value)}
              />
              <p className="muted">
                An unidentified group cannot receive an estimated policy value.
                An operator can choose a fallback explicitly.
              </p>
              <Button
                disabled={busy || !zone}
                onClick={() =>
                  run(async () => {
                    const parse = (s: string) =>
                      s === "infinity" ? s : Number(s);
                    await api("/policies/draft", "POST", {
                      zone_id: zone,
                      kind,
                      epsilon: parse(epsilon),
                      grid_epsilons: JSON.parse(gridEps),
                      fallback_epsilon: fallback ? parse(fallback) : null,
                      session_id: session || null,
                      rationale: "Operator-reviewed explicit policy",
                    });
                    await refresh();
                  })
                }
              >
                Save draft for review
              </Button>
            </section>
            <section className="card">
              <h2>Approve a policy version</h2>
              {policies.map((p) => (
                <div className="card" key={p.id}>
                  <h3>{p.kind}</h3>
                  <p>
                    ε {String(p.epsilon)} ·{" "}
                    <span className="badge">{p.status}</span>
                  </p>
                  <Detail data={p} />
                  {p.status !== "APPROVED" && (
                    <Button
                      disabled={busy}
                      onClick={() =>
                        run(async () => {
                          await api(`/policies/${p.id}/approve`, "POST");
                          await refresh();
                        })
                      }
                    >
                      Approve this policy
                    </Button>
                  )}
                </div>
              ))}
            </section>
          </div>
        )}
        {tab === "Operation" && (
          <>
            <section className="card">
              <h2>Operating inputs</h2>
              <DemoEntry
                busy={busy}
                admin={user.role === "Admin"}
                onDemo={() => run(startDemo)}
              />
              <div className="grid">
                <div>
                  <ZoneSelect zones={zones} zone={zone} setZone={setZone} />
                  <label htmlFor="mode">Operating mode</label>
                  <select
                    id="mode"
                    value={mode}
                    onChange={(e) => setMode(e.target.value)}
                  >
                    {["DEMO", "REPLAY", "SHADOW", "ASSISTED_LIVE"].map((m) => (
                      <option key={m}>{m}</option>
                    ))}
                  </select>
                </div>
                <div>
                  <label htmlFor="policy">Approved policy</label>
                  <select
                    id="policy"
                    value={policy}
                    onChange={(e) => setPolicy(e.target.value)}
                  >
                    <option value="">Select a policy</option>
                    {policies
                      .filter(
                        (p) => p.status === "APPROVED" && p.zone_id === zone,
                      )
                      .map((p) => (
                        <option key={p.id} value={p.id}>
                          {p.kind} · ε {String(p.epsilon)}
                        </option>
                      ))}
                  </select>
                  <label htmlFor="at">Decision time (ISO 8601, defaults to now)</label>
                  <input
                    id="at"
                    value={at}
                    onChange={(e) => setAt(e.target.value)}
                    placeholder="2026-11-17T12:00:00+09:00"
                  />
                </div>
              </div>
              <div className="actions">
                <Button
                  variant="secondary"
                  disabled={busy || !zone || mode !== "DEMO"}
                  onClick={() =>
                    run(async () => {
                      const r = await api(`/demo/seed?zone_id=${zone}`, "POST");
                      setAt(r.at);
                      setMessage(
                        `Generated ${r.count} simulated observations. The console keeps them separate from actual data.`,
                      );
                    })
                  }
                >
                  Generate simulated data
                </Button>
                <Button
                  disabled={busy || !zone || !policy}
                  onClick={() =>
                    run(async () => {
                      setDecision(
                        await api("/operations/decide", "POST", {
                          zone_id: zone,
                          policy_id: policy,
                          operation_mode: mode,
                          at: at || new Date().toISOString(),
                        }),
                      );
                      await refresh();
                    })
                  }
                >
                  Calculate setpoint
                </Button>
              </div>
            </section>
            {decision && (
              <section className="card">
                <h2>Review recommendation · Pending action</h2>
                {decision.mode === "DEMO" && (
                  <p className="notice">
                    DEMO · The recommendation uses simulated occupants, preferred
                    temperatures and indoor temperatures.
                  </p>
                )}
                <div className="stats">
                  <div className="stat">
                    Recommended setpoint<strong>{decision.recommended_c.toFixed(1)}°C</strong>
                  </div>
                  <div className="stat">
                    <span>
                      {decision.mode === "DEMO"
                        ? "Simulated indoor temperature"
                        : "Measured indoor temperature"}
                    </span>
                    <strong>
                      {decision.measured_environment?.indoor_temperature_c?.toFixed(
                        1,
                      ) ?? "Unavailable"}
                      {decision.measured_environment?.indoor_temperature_c !=
                        null && "°C"}
                    </strong>
                  </div>
                  <div className="stat">
                    Mean modeled utility
                    <strong>
                      {decision.modeled_metrics.efficiency.toFixed(3)}
                    </strong>
                  </div>
                  <div className="stat">
                    Minimum modeled utility
                    <strong>
                      {decision.modeled_metrics.equity.toFixed(3)}
                    </strong>
                  </div>
                </div>
                <p className="muted">
                  {decision.n} occupants · {decision.grid ?? "Outside grid"} ·{" "}
                  {decision.quality.join(", ") || "Input checks passed"}
                </p>
                <label htmlFor="action-value">Override, applied or confirmed setpoint (°C)</label>
                <input
                  id="action-value"
                  type="number"
                  step="0.1"
                  value={actionValue}
                  onChange={(e) => setActionValue(e.target.value)}
                />
                <label htmlFor="note">Reason for action</label>
                <input
                  id="note"
                  value={note}
                  onChange={(e) => setNote(e.target.value)}
                />
                <div className="actions">
                  {[
                    ["APPROVED", "Approve"],
                    ["REJECTED", "Reject"],
                    ["OVERRIDE", "Override"],
                    ["MANUALLY_APPLIED", "Record manual application"],
                    ["INDEPENDENTLY_CONFIRMED", "Record independent confirmation"],
                  ].map(([kind, label]) => (
                    <Button
                      key={kind}
                      variant="outline"
                      disabled={busy || !note}
                      onClick={() =>
                        run(async () => {
                          await api(
                            `/operations/${decision.id}/actions`,
                            "POST",
                            {
                              kind,
                              setpoint_c: actionValue
                                ? Number(actionValue)
                                : null,
                              note,
                              request_id: crypto.randomUUID(),
                            },
                          );
                          setMessage(
                            `Saved action: ${label}. No equipment command was sent.`,
                          );
                        })
                      }
                    >
                      {label}
                    </Button>
                  ))}
                </div>
                <Detail data={decision} />
              </section>
            )}
            <section className="card">
              <h2>Decision history</h2>
              <History
                zones={zones}
                rows={history
                  .filter((d) => d.mode === mode && d.zone_id === zone)
                  .slice(-20)
                  .reverse()}
              />
            </section>
          </>
        )}
        {tab === "Data ingest" && (
          <section className="card">
            <h2>Enter occupancy and preferences</h2>
            <DemoEntry
              busy={busy}
              admin={user.role === "Admin"}
              onDemo={() => run(startDemo)}
            />
            <h3>Upload a file or enter records</h3>
            <p className="muted">
              Include observed_at with a time zone, zone_id, data_origin (ACTUAL or SIMULATED)
              and the source field. The console validates the entire request
              before saving any records.
            </p>
            <div className="grid">
              <div>
                <label htmlFor="domain">Observation type</label>
                <select
                  id="domain"
                  value={domain}
                  onChange={(e) => setDomain(e.target.value)}
                >
                  {[
                    "preferences",
                    "occupancy",
                    "environment",
                    "feedback",
                    "metering",
                  ].map((d) => (
                    <option key={d}>{d}</option>
                  ))}
                </select>
              </div>
              <div>
                <label htmlFor="format">Input format</label>
                <select
                  id="format"
                  value={format}
                  onChange={(e) => setFormat(e.target.value)}
                >
                  <option>JSON</option>
                  <option>CSV</option>
                </select>
              </div>
            </div>
            <label htmlFor="file">Load file</label>
            <input
              id="file"
              type="file"
              accept=".csv,.json"
              onChange={(e) => {
                const f = e.target.files?.[0];
                if (f) f.text().then(setPayload);
              }}
            />
            <label htmlFor="payload">Records</label>
            <textarea
              id="payload"
              value={payload}
              onChange={(e) => setPayload(e.target.value)}
            />
            <div className="actions">
              <Button
                variant="outline"
                onClick={() => {
                  setFormat("JSON");
                  setPayload(
                    JSON.stringify(
                      [
                        {
                          zone_id: zone,
                          observed_at: new Date().toISOString(),
                          data_origin: "ACTUAL",
                          source: "actual_report",
                          occupant_id: "opaque-001",
                          desired_setpoint_c: 23,
                        },
                      ],
                      null,
                      2,
                    ),
                  );
                }}
              >
                Load preference example
              </Button>
              <Button
                disabled={busy}
                onClick={() =>
                  run(async () => {
                    const r = await api(
                      `/ingest/${domain}${format === "CSV" ? "/csv" : ""}`,
                      "POST",
                      format === "CSV" ? payload : JSON.parse(payload),
                      format === "CSV",
                    );
                    setMessage(`Saved ${r.count} observations.`);
                  })
                }
              >
                Validate and save
              </Button>
            </div>
          </section>
        )}
        {tab === "Analytics" && (
          <>
            <section className="card">
              <h2>Operations by exposure time</h2>
              <ZoneSelect zones={zones} zone={zone} setZone={setZone} />
              <label htmlFor="analysis-mode">Data mode</label>
              <select
                id="analysis-mode"
                value={mode}
                onChange={(e) => setMode(e.target.value)}
              >
                {["DEMO", "REPLAY", "SHADOW", "ASSISTED_LIVE"].map((m) => (
                  <option key={m}>{m}</option>
                ))}
              </select>
              <label htmlFor="period">Reporting period</label>
              <select
                id="period"
                value={period}
                onChange={(e) => setPeriod(e.target.value)}
              >
                {["daily", "weekly", "monthly"].map((p) => (
                  <option key={p}>{p}</option>
                ))}
              </select>
              <div className="actions">
                <Button
                  disabled={busy || !zone}
                  onClick={() =>
                    run(async () =>
                      setReport(
                        await api(
                          `/analytics/summary?zone_id=${zone}&mode=${mode}&period=${period}`,
                        ),
                      ),
                    )
                  }
                >
                  Run analysis
                </Button>
              </div>
            </section>
            {report && (
              <section className="card">
                <h2>
                  {report.timezone} · {mode}
                </h2>
                <p className="muted">
                  The utility scores use recommended setpoints. They estimate thermal utility
                  and cannot establish measured comfort or energy savings.
                </p>
                <table>
                  <thead>
                    <tr>
                      <th>Period</th>
                      <th>Valid seconds</th>
                      <th>Person-seconds</th>
                      <th>Mean modeled utility</th>
                      <th>Seconds without indoor data</th>
                    </tr>
                  </thead>
                  <tbody>
                    {report.buckets.map((b: Json) => (
                      <tr key={b.period}>
                        <td>{b.period}</td>
                        <td>{b.coverage_seconds.toFixed(0)}</td>
                        <td>{b.person_seconds.toFixed(0)}</td>
                        <td>
                          {b.exposure_weighted_modeled_utility?.toFixed(3)}
                        </td>
                        <td>{b.missing_environment_seconds.toFixed(0)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
                <TemperatureChart
                  rows={report.series}
                  actions={report.actions}
                />
                <History zones={zones} rows={report.series} />
                <h3>Approval and application log</h3>
                <table>
                  <thead>
                    <tr>
                      <th>Time</th>
                      <th>Action</th>
                      <th>Temperature</th>
                      <th>Reason</th>
                    </tr>
                  </thead>
                  <tbody>
                    {report.actions.map((a: Json) => (
                      <tr key={a.id}>
                        <td>{a.recorded_at}</td>
                        <td>{a.kind}</td>
                        <td>{a.setpoint_c ?? "—"}</td>
                        <td>{a.note}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
                <Detail data={report} />
              </section>
            )}
          </>
        )}
        {tab === "Research / Quality" && (
          <section className="card">
            <h2>Study scope and modeling assumptions</h2>
            <p>
              The console samples 2,400 groups from 62 participants.
              Repeated draws can include some of the same people.
            </p>
            <p>
              The response model uses κ = 30 and a lapse probability of 0.05, with a uniform prior on q.
              These are uncalibrated assumptions. Estimate accuracy and field performance can vary.
            </p>
            <p>
              The full search evaluates 53,172,000 candidates at 64 integration nodes
              using float64. The first recorded run took 377 seconds.
            </p>
            <Button
              onClick={() =>
                run(async () =>
                  setReport(await api("/question-bank/provenance")),
                )
              }
            >
              View sources and context boundaries
            </Button>
            <Detail data={report} />
            <div className="notice">
              For technical validation results and remaining limitations, see
              app/validation/TEST_REPORT.md.
            </div>
          </section>
        )}
        {tab === "Settings / Roles" && (
          <section className="card">
            <h2>Model settings and access</h2>
            <p>
              {user.id} · {user.role} · tenant {user.tenant}
            </p>
            <p className="muted">
              Admins manage zones and settings. Researchers estimate preferences and analyze data.
              Operators approve policies and review decisions. Viewers can inspect results. The server enforces roles.
            </p>
            <p>
              Version the settings in SETTINGS.yaml, validate them and restart the server.
              Existing sessions keep the settings they started with.
            </p>
            <p className="notice">
              For M candidate temperatures, the question bank contains 2,400 × M(M−1)/2 pairs.
              Halving the step roughly quadruples the search. A new range or step requires
              a new bank version and new performance tests.
            </p>
            <Detail data={settings} />
          </section>
        )}
      </main>
    </div>
  );
}
function ZoneSelect({
  zones,
  zone,
  setZone,
}: {
  zones: Json[];
  zone: string;
  setZone: (s: string) => void;
}) {
  return (
    <>
      <label htmlFor="zone-select">Operating zone</label>
      <select
        id="zone-select"
        value={zone}
        onChange={(e) => setZone(e.target.value)}
      >
        <option value="">Select a zone</option>
        {zones.map((z) => (
          <option key={z.id} value={z.id}>
            {z.name}
          </option>
        ))}
      </select>
    </>
  );
}
function History({ rows, zones = [] }: { rows: Json[]; zones?: Json[] }) {
  return rows.length ? (
    <div style={{ overflowX: "auto" }}>
      <table>
        <thead>
          <tr>
            <th>Time</th>
            <th>Mode</th>
            <th>Recommended °C</th>
            <th>Measured °C</th>
            <th>N / Context</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.id}>
              <td>
                {new Date(r.observed_at).toLocaleString("en-US", {
                  timeZone:
                    zones.find((z) => z.id === r.zone_id)?.timezone || "UTC",
                })}
                <br />
                <small>
                  {zones.find((z) => z.id === r.zone_id)?.timezone || "UTC"}
                </small>
              </td>
              <td>{r.mode}</td>
              <td>{r.recommended_c.toFixed(1)}</td>
              <td>
                {r.measured_environment?.indoor_temperature_c?.toFixed(1) ??
                  "Unobserved"}
              </td>
              <td>
                {r.n} / {r.grid ?? "Outside grid"}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  ) : (
    <div className="empty">No decisions yet.</div>
  );
}

function TemperatureChart({
  rows,
  actions,
}: {
  rows: Json[];
  actions: Json[];
}) {
  const series = rows.map((r) => ({
    id: r.id,
    time: Date.parse(r.observed_at),
    recommended: r.recommended_c,
    measured: r.measured_environment?.indoor_temperature_c,
    applied: actions
      .filter((a) => a.decision_id === r.id && a.kind === "MANUALLY_APPLIED")
      .at(-1)?.setpoint_c,
  }));
  if (!series.length) return null;
  const values = series
    .flatMap((r) => [r.recommended, r.measured, r.applied])
    .filter((v) => typeof v === "number");
  const low = Math.floor(Math.min(...values)) - 1,
    high = Math.ceil(Math.max(...values)) + 1;
  const t0 = Math.min(...series.map((r) => r.time)),
    t1 = Math.max(...series.map((r) => r.time));
  const coords = (r: (typeof series)[number], v: number) =>
    `${40 + ((r.time - t0) / Math.max(1, t1 - t0)) * 580},${130 - ((v - low) / (high - low)) * 110}`;
  return (
    <>
      <h3>Recommended, manually applied and measured temperatures</h3>
      <svg
        className="chart"
        viewBox="0 0 640 155"
        role="img"
        aria-label="Recommended, manually applied and measured temperatures over time"
      >
        <text x="0" y="22" fontSize="11">
          {high}°C
        </text>
        <text x="0" y="132" fontSize="11">
          {low}°C
        </text>
        {(
          [
            ["recommended", "#08786a"],
            ["measured", "#a45d12"],
            ["applied", "#4159b1"],
          ] as const
        ).map(([key, color]) => (
          <g key={key}>
            {series.map((r, i) =>
              r[key] === undefined ? null : (
                <circle
                  key={i}
                  cx={coords(r, r[key]).split(",")[0]}
                  cy={coords(r, r[key]).split(",")[1]}
                  r="3"
                  fill={color}
                />
              ),
            )}
            <polyline
              points={series
                .filter((r) => r[key] !== undefined)
                .map((r) => coords(r, r[key]))
                .join(" ")}
              fill="none"
              stroke={color}
              strokeWidth="1.5"
            />
          </g>
        ))}
      </svg>
      <p className="muted">
        Green shows recommendations, brown shows measurements and blue shows reported manual applications.
        Lines connect the observations. Temperatures between them are unknown.
      </p>
    </>
  );
}
