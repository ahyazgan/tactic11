"use client";

import { useState } from "react";
import useSWR from "swr";
import { ApiError, apiFetch } from "@/lib/api";

// /tracking/live/{id}/events — operatör olayları (telestrasyonda alt yazı olur)
interface LiveEvents {
  events: { minute: number; team: number; kind: string; number: number | null; caption: string }[];
  kinds: string[];
  teams: string[];
  players: { number: number; name: string }[][];
  clock_minute: number | null;
}

// Sık kullanılanlar önce; geri kalanı API'nin listesinden
const KIND_ORDER = ["pas", "orta", "şut", "gol", "top kazandı", "top kaybetti", "faul", "kurtarış", "korner", "çalım"];

function mmss(minute: number): string {
  const total = Math.round(minute * 60);
  return `${String(Math.floor(total / 60)).padStart(2, "0")}:${String(total % 60).padStart(2, "0")}`;
}

const chip = (active: boolean): React.CSSProperties => ({
  padding: "10px 14px", minWidth: 44, borderRadius: 6, cursor: "pointer", fontSize: 13, fontWeight: 600,
  border: `1px solid ${active ? "var(--accent, var(--ink))" : "var(--line)"}`,
  background: active ? "var(--accent, var(--ink))" : "var(--panel2)",
  color: active ? "var(--panel)" : "var(--ink)",
});

/**
 * Operatör olay düğmeleri: takım → (oyuncu) → olay. Olay, canlı akışın saatinden
 * (operatör gecikmesi düşülerek) `olaylar.jsonl`'a yazılır; telestrasyon sonraki
 * segmentte videonun altına "Beşiktaş · 7 Rafa Silva · orta" diye basar.
 * Otomatik değildir: videodan olay tespiti ölçümde güvenilir çıkmadı.
 */
export function LiveEventsCard({ matchId, live }: { matchId: number; live: boolean }) {
  const key = `/tracking/live/${matchId}/events`;
  const { data, mutate } = useSWR<LiveEvents>(key, apiFetch, {
    revalidateOnFocus: false, shouldRetryOnError: false, refreshInterval: live ? 5000 : 0,
  });
  const [team, setTeam] = useState(0);
  const [number, setNumber] = useState<number | null>(null);
  const [typed, setTyped] = useState("");
  const [manual, setManual] = useState("");
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<string | null>(null);

  const players = data?.players[team] ?? [];
  const kinds = [...KIND_ORDER.filter((k) => data?.kinds.includes(k)),
    ...(data?.kinds ?? []).filter((k) => !KIND_ORDER.includes(k))];
  const noClock = data != null && data.clock_minute == null;

  async function send(path: string, body?: object) {
    setBusy(true);
    setMessage(null);
    try {
      const next = await apiFetch<LiveEvents>(path, { method: "POST", body: body ? JSON.stringify(body) : undefined });
      await mutate(next, { revalidate: false });
      return next;
    } catch (e) {
      setMessage(e instanceof ApiError ? e.message : "kaydedilemedi");
      return null;
    } finally {
      setBusy(false);
    }
  }

  async function mark(kind: string) {
    const typedNumber = typed.trim() === "" ? null : Number(typed);
    const num = number ?? (typedNumber != null && Number.isInteger(typedNumber) ? typedNumber : null);
    let minute: number | undefined;
    if (manual.trim()) {
      const m = /^(\d{1,3}):([0-5]\d)$/.exec(manual.trim());
      if (!m) { setMessage("dakika mm:ss olmalı (ör. 23:10)"); return; }
      minute = Number(m[1]) + Number(m[2]) / 60;
    }
    const next = await send(key, { team, kind, number: num, minute });
    if (next) { setNumber(null); setTyped(""); setManual(""); }
  }

  return (
    <div className="rc" style={{ marginBottom: 12 }} data-testid="live-events">
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", gap: 12, flexWrap: "wrap" }}>
        <h3 style={{ margin: 0 }}>Olay İşaretle</h3>
        <span style={{ fontSize: 10.5, color: "var(--muted)" }}>
          {data?.clock_minute != null ? `maç saati ${mmss(data.clock_minute)}` : "maç saati yok — dakikayı yazın"}
          {" · videonun altında 4 sn görünür"}
        </span>
      </div>

      <div style={{ display: "flex", gap: 8, marginTop: 10, flexWrap: "wrap" }}>
        {(data?.teams ?? ["Ev sahibi", "Deplasman"]).map((name, i) => (
          <button key={name} type="button" style={chip(team === i)} onClick={() => { setTeam(i); setNumber(null); }}>
            {name}
          </button>
        ))}
      </div>

      <div style={{ display: "flex", gap: 6, marginTop: 10, flexWrap: "wrap", alignItems: "center" }}>
        {players.map((p) => (
          <button key={p.number} type="button" style={chip(number === p.number)} title={p.name}
                  onClick={() => setNumber(number === p.number ? null : p.number)}>
            {p.number} <span style={{ fontWeight: 400 }}>{p.name}</span>
          </button>
        ))}
        <input
          aria-label="Forma numarası"
          inputMode="numeric"
          placeholder={players.length ? "başka no" : "forma no (isteğe bağlı)"}
          value={typed}
          onChange={(e) => { setTyped(e.target.value.replace(/\D/g, "").slice(0, 2)); setNumber(null); }}
          style={{ width: players.length ? 80 : 160, padding: "9px 10px", borderRadius: 6,
                   border: "1px solid var(--line)", background: "var(--panel2)", color: "var(--ink)" }}
        />
        <input
          aria-label="Dakika"
          placeholder={noClock ? "dakika mm:ss" : "dk (boş = şimdi)"}
          value={manual}
          onChange={(e) => setManual(e.target.value)}
          style={{ width: 130, padding: "9px 10px", borderRadius: 6,
                   border: `1px solid ${noClock ? "var(--mid, #d97706)" : "var(--line)"}`,
                   background: "var(--panel2)", color: "var(--ink)" }}
        />
      </div>

      <div style={{ display: "flex", gap: 6, marginTop: 10, flexWrap: "wrap" }}>
        {kinds.map((k) => (
          <button key={k} type="button" disabled={busy || (noClock && !manual.trim())} onClick={() => void mark(k)}
                  style={{ ...chip(false), opacity: busy || (noClock && !manual.trim()) ? 0.5 : 1 }}>
            {k}
          </button>
        ))}
      </div>

      {message && <div style={{ fontSize: 11.5, color: "var(--crit, #dc2626)", marginTop: 8 }}>{message}</div>}

      {data && data.events.length > 0 && (
        <div style={{ marginTop: 12 }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
            <span style={{ fontSize: 11, color: "var(--muted)" }}>Son olaylar</span>
            <button type="button" disabled={busy} onClick={() => void send(`${key}/undo`)}
                    style={{ ...chip(false), padding: "4px 10px", fontSize: 11.5 }}>
              ↶ Sonuncuyu sil
            </button>
          </div>
          <ul style={{ listStyle: "none", padding: 0, margin: "6px 0 0", fontSize: 12.5 }}>
            {data.events.slice(0, 6).map((e, i) => (
              <li key={`${e.minute}-${i}`} style={{ padding: "3px 0", color: i === 0 ? "var(--ink)" : "var(--muted)" }}>
                <span style={{ fontVariantNumeric: "tabular-nums" }}>{mmss(e.minute)}</span> · {e.caption}
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
