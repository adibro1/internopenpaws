import React, { useEffect, useMemo, useState } from "react";
import { DonorDetail, MessageResponse, RiskScore, generateMessage, getDonor, listDonors } from "./api";

function pct(x: number | null): string {
  if (x === null) return "—";
  return `${Math.round(x * 100)}%`;
}

function riskPill(band: RiskScore["risk_band"]) {
  const cls = band === "high" ? "pill pillHigh" : band === "medium" ? "pill pillMed" : "pill pillLow";
  return <span className={cls}>{band.toUpperCase()}</span>;
}

export function App() {
  const [donors, setDonors] = useState<RiskScore[] | null>(null);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [detail, setDetail] = useState<DonorDetail | null>(null);
  const [message, setMessage] = useState<MessageResponse | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    listDonors()
      .then((d) => {
        setDonors(d);
        setSelectedId(d[0]?.donor.id ?? null);
      })
      .catch((e) => setErr(String(e)));
  }, []);

  useEffect(() => {
    if (!selectedId) return;
    setBusy(true);
    setMessage(null);
    getDonor(selectedId)
      .then((d) => setDetail(d))
      .catch((e) => setErr(String(e)))
      .finally(() => setBusy(false));
  }, [selectedId]);

  const rows = useMemo(() => donors ?? [], [donors]);

  return (
    <div className="page">
      <header className="header">
        <div>
          <div className="title">Donor Retention Predictor</div>
          <div className="subtitle">Prioritize re-engagement before donors silently churn.</div>
        </div>
        <div className="meta">
          <div className="metaLabel">Data</div>
          <div className="metaValue">seeded demo donors</div>
        </div>
      </header>

      {err ? (
        <div className="card error">
          <div className="cardTitle">Error</div>
          <pre className="pre">{err}</pre>
        </div>
      ) : null}

      <div className="grid">
        <div className="card">
          <div className="cardTitle">At-risk donors</div>
          <div className="cardHint">Sorted by churn risk (highest first).</div>
          <div className="tableWrap">
            <table className="table">
              <thead>
                <tr>
                  <th>Donor</th>
                  <th>Risk</th>
                  <th>Signals</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((r) => {
                  const active = r.donor.id === selectedId;
                  return (
                    <tr key={r.donor.id} className={active ? "activeRow" : ""} onClick={() => setSelectedId(r.donor.id)}>
                      <td>
                        <div className="donorName">{r.donor.full_name}</div>
                        <div className="donorEmail">{r.donor.email}</div>
                      </td>
                      <td>
                        <div className="riskCol">
                          <div className="riskPct">{Math.round(r.churn_risk * 100)}%</div>
                          {riskPill(r.risk_band)}
                        </div>
                      </td>
                      <td className="signals">{r.top_signals.join(" · ") || "—"}</td>
                    </tr>
                  );
                })}
                {!rows.length ? (
                  <tr>
                    <td colSpan={3} className="empty">
                      No donors yet. Run the seed script.
                    </td>
                  </tr>
                ) : null}
              </tbody>
            </table>
          </div>
        </div>

        <div className="card">
          <div className="cardTitle">Donor detail</div>
          {!detail ? (
            <div className="cardHint">{busy ? "Loading…" : "Select a donor to view details."}</div>
          ) : (
            <>
              <div className="detailTop">
                <div>
                  <div className="detailName">{detail.donor.full_name}</div>
                  <div className="detailEmail">{detail.donor.email}</div>
                </div>
                <div className="detailRisk">
                  <div className="riskPctBig">{Math.round(detail.churn_risk * 100)}%</div>
                  {riskPill(detail.risk_band)}
                </div>
              </div>

              <div className="kv">
                <div className="k">Last donation</div>
                <div className="v">{detail.last_donation_on ?? "—"}</div>
                <div className="k">Lifetime total</div>
                <div className="v">${Math.round(detail.lifetime_total_usd).toLocaleString()}</div>
                <div className="k">Email open rate (8w)</div>
                <div className="v">{pct(detail.email_open_rate_8w)}</div>
                <div className="k">Events (6m)</div>
                <div className="v">{detail.events_last_6m}</div>
              </div>

              <div className="signalsBlock">
                <div className="signalsTitle">Top signals</div>
                <ul className="signalsList">
                  {(detail.top_signals.length ? detail.top_signals : ["—"]).map((s, idx) => (
                    <li key={idx}>{s}</li>
                  ))}
                </ul>
              </div>

              <div className="actions">
                <button
                  className="btn"
                  disabled={busy}
                  onClick={async () => {
                    if (!detail) return;
                    setBusy(true);
                    try {
                      const msg = await generateMessage(detail.donor.id);
                      setMessage(msg);
                    } catch (e) {
                      setErr(String(e));
                    } finally {
                      setBusy(false);
                    }
                  }}
                >
                  Generate re‑engagement message
                </button>
                <div className="smallHint">
                  Uses Anthropic if configured; otherwise uses a safe template.
                </div>
              </div>

              {message ? (
                <div className="message">
                  <div className="messageHeader">
                    <div className="messageTitle">Draft message</div>
                    <div className="messageMeta">{message.used_llm ? "LLM" : "Template"}</div>
                  </div>
                  <div className="messageSubject">{message.subject}</div>
                  <pre className="pre messageBody">{message.body}</pre>
                </div>
              ) : null}
            </>
          )}
        </div>
      </div>

      <footer className="footer">
        Prototype: scoring + dashboard + human-in-the-loop messaging.{" "}
        <span className="muted">Not production-ready.</span>
      </footer>
    </div>
  );
}

