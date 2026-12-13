"use client";

/**
 * Maç-içi Karar Paneli — orkestra şefi (context_engine) çıktısı.
 *
 * Backend: GET /admin/matches/{id}/live-decision?my_team_id=X&current_minute=Y
 *   → 10 engine birleşik panel + context_engine "ŞİMDİ şunu yap" primary aksiyonu.
 *
 * Kabuk (`frame`) dışarıdan verilebilir: /decisions/live kendi başlığıyla,
 * Maç Günü'nün Canlı aşaması aşama şeridiyle sarar. Panel ve koç işareti
 * (Uyguladım / Uygulamadım → karar defteri) ikisinde de aynıdır.
 *
 * Bu panel:
 * 1. Top: ŞİMDİ aksiyonu (büyük başlık + güven + tema)
 * 2. Card grid: 7 engine (momentum, sub_timing, tactical, risk, closing, star_feed, foul_pressure)
 * 3. Match select + dakika slider (60-95)
 * 4. Yıldız oyuncu input — star_feed engine'i için
 *
 * DEMO_MODE: sentetik dolu veri.
 * Canlı: SWR ile /admin/matches/{id}/live-decision çağırır.
 */

import { useEffect, useRef, useState } from "react";
import useSWR from "swr";
import { apiFetch } from "@/lib/api";
import { DEMO_MODE } from "@/lib/demo-mode";
import { SquadEntry } from "./squad-entry";
import type { TrackingFrame } from "@/lib/tracking-geometry";
import { DEMO_TRACKING_HOME_TEAM_ID, demoTrackingWindow } from "@/lib/tracking-demo";
import { ConsoleShell } from "./shell";
import { TrackingOverlayCard } from "./tracking-pitch";
import { SpaceMapCard, type SpaceMapOut } from "./space-map-card";
import { LiveEventsCard } from "../decisions/live/live-events";
import { LiveTelestrationCard } from "../decisions/live/live-telestration";

// Barcelona 1-1 Sevilla (La Liga 2020/21) — StatsBomb 360 freeze-frame'i olan
// demo maçı; saha overlay'i canlı modda bununla açılır (scripts.ingest_statsbomb_360).
const DEFAULT_MATCH_ID = 3773672;
const DEFAULT_TEAM_ID = 217;
const DEFAULT_STAR_ID = 5503;
const REPLAY_TICK_MS = 900;
const REPLAY_MINUTE_STEP = 5;
const TIMELINE_MAX = 6;
// CANLI mod auto-refresh aralığı (SWR refresh)
const LIVE_REFRESH_MS = 5000;
// Kritik urgency için notification cooldown — aynı dakika için spam etme
const NOTIFY_COOLDOWN_MS = 30000;

// --------------------------------------------------------------------------- //
// Tipler — backend live-decision response shape (loose, hata-toleranslı)
// --------------------------------------------------------------------------- //

interface RecipeDetail {
  tempo?: string; positioning?: string; sub_priority?: string;
  set_pieces?: string; extra_note?: string;
}
interface RiskReward {
  take_risk?: boolean; rationale?: string; threshold_breached?: string;
}
interface ClosingStrategy {
  score_state?: string; closing_phase?: string; urgency_level?: string;
  key_message?: string; recipe?: RecipeDetail; risk_reward?: RiskReward;
}
// Demo şekli (score/holder) ve backend engine şekli (momentum_score/momentum_holder).
interface MomentumOut {
  score?: number; holder?: string;
  momentum_score?: number; momentum_holder?: string;
  press_breaking?: boolean; xg_swing_alert?: boolean; alert_text?: string | null;
}
const HOLDER_TR: Record<string, string> = { us: "biz", opponent: "rakip", neutral: "dengeli" };
// Demo şekli (player_id/verdict/impact) ve backend engine şekli
// (player_external_id/timing_verdict/impact_estimate) birlikte kabul edilir.
interface SubTimingAdvice {
  player_id?: number; player_external_id?: number;
  verdict?: string; timing_verdict?: string;
  impact?: number; impact_estimate?: number;
}
interface SubTimingOut {
  package?: string[]; package_recommendation?: string[];
  rationale?: string; package_rationale?: string;
  advices?: SubTimingAdvice[];
}
interface StarFeed {
  involvement_state?: string; suggested_action?: string;
  pass_share_pct?: number; tactical_advice?: string;
}
interface FoulPressure {
  tactical_fouling_alert?: boolean; our_high_foul_alert?: boolean;
  escalation_alert?: boolean; referee_card_pressure?: string;
  tactical_advice?: string;
}
interface RiskMonitor {
  card_flags?: { player_external_id: number; message: string; severity: string }[];
  injury_flags?: { player_external_id: number; message: string; severity: string }[];
  time_management?: string;
}
interface ContextPrimary {
  headline?: string; theme_label?: string;
  urgency?: number; confidence?: number; confidence_label?: string;
  rationale?: string;
  drivers?: string[];   // confidence engine açıklamaları: sample, magnitude, history vb.
  // Kalibrasyondan ÖNCEKİ ham kanıt gücü. `confidence` kalibrasyon sonrası
  // olasılık olabildiği için ikisi farklı sorulardır: "elimde ne kadar kanıt
  // var" ile "bu karar tutar mı".
  evidence?: number;
  // Kalibrasyonun kendi hükmü. Eşleme ayırt etmiyorsa burada bunu söyler ve
  // arayüz kesin bir yüzde GÖSTERMEMELİDİR — ölçüldü (n=513): kanıt seviyesi
  // sonucu ayırt etmiyor, gösterilen sayı takımın taban oranı.
  calibration_note?: string;
  // Kararla birlikte SAKLANIR (context_json): ince kırılımlı isabet oranı
  // sinyal tipine göre öğrenir (momentum_opp %44 / momentum_us %21 farkı tek
  // kovada kaybolmasın); sürücü karnesi güven terimlerini ister.
  signal_type?: string | null;
  confidence_terms?: Record<string, number> | null;
}
interface ContextDecision {
  one_liner?: string;
  primary?: ContextPrimary | null;
  secondary?: ContextPrimary[];
}
interface LiveDecisionResponse {
  match_id: number;
  current_minute: number;
  score?: string;
  momentum?: MomentumOut;
  sub_timing?: SubTimingOut;
  tactical_triggers?: TacticalTriggerItem[] | { triggers?: TacticalTriggerItem[] };
  risk_monitor?: RiskMonitor;
  closing_strategy?: ClosingStrategy;
  star_feed?: StarFeed;
  foul_pressure?: FoulPressure;
  active_concepts?: ActiveConceptOut;
  context?: ContextDecision;
  /** engine.space_map — yalnız pozisyon karesi olan maçlarda gelir */
  space_map?: SpaceMapOut;
  /** Kadro farkındalığı: hangi önsel tablosunun konuştuğu ve kullanılan hak. */
  kadro?: KadroOut;
}

interface KadroOut {
  girildi: boolean;
  kullanilmis_hak: number | null;
  degisiklik_hakki: number;
  sahadaki: number | null;
  uyari: string | null;
  /** "kiracının kendi geçmişi" | "genel elit tablo" */
  onsel_kaynagi?: string;
  onsel_fit_hamle?: number | null;
  onsel_taban_mac?: number;
  onsel_sebep_kapsamasi?: {
    cikis: number; sebepli: number; sebepsiz: number; kapsama: number;
    taktik: number; sakatlik: number; kirmizi_kart: number;
  } | null;
}

// --------------------------------------------------------------------------- //
// Demo veri (DEMO_MODE on)
// --------------------------------------------------------------------------- //

function demoLiveBrief(minute: number, primaryHeadline: string | null): string {
  if (!primaryHeadline) {
    return (
      `[demo] ${Math.floor(minute)}. dakika · skor 1-1. İzleme modunda — `
      + "net bir aksiyon yok, planı koruyup momentumu izlemeye devam et."
    );
  }
  return (
    `[demo] ${Math.floor(minute)}. dakika · skor 1-1 · ${primaryHeadline}. `
    + "Karar 3 farklı sinyalin aynı anda işaret etmesinden geliyor; "
    + "güven yüksek (~%78). Uygulamadan önce sahaya bak: fiziksel "
    + "uyarısı veya pozisyon çakışması var mı kontrol et."
  );
}

function demoSnapshot(minute: number): LiveDecisionResponse {
  // Replay senaryo: 60'a kadar normal → 70+ momentum opp + pres breaking
  // → 75+ closing high urgency + foul tactical → 85+ critical + take_risk
  const phase = minute < 65 ? "early"
    : minute < 75 ? "mid"
    : minute < 90 ? "late" : "stoppage";
  const earlyMid = phase === "early" || phase === "mid";
  const lateOrStop = phase === "late" || phase === "stoppage";
  const momentumScore = phase === "early" ? 0.1
    : phase === "mid" ? -0.15 : phase === "late" ? -0.42 : -0.55;
  return {
    match_id: 9300, current_minute: minute, score: "1-1",
    momentum: {
      score: momentumScore,
      holder: momentumScore > 0.2 ? "us"
        : momentumScore < -0.2 ? "opponent" : "balanced",
      press_breaking: lateOrStop,
      xg_swing_alert: phase === "stoppage",
      alert_text: phase === "early"
        ? "Açılış denge — momentum izleme"
        : phase === "mid"
        ? "Rakip orta sahada baskı kuruyor"
        : phase === "late"
        ? "Rakip son 10 dk'da baskıyı kurdu — pres kırılıyor"
        : "Rakip uzatma baskısı + xG patlaması",
    },
    sub_timing: {
      package: ["box_to_box_mid", "wide_winger"],
      rationale: "Berabere + son 15 dk → orta saha tazele + kanat genişlet",
      advices: [
        { player_id: 7, verdict: "now", impact: 0.42 },
        { player_id: 14, verdict: "wait_10", impact: 0.28 },
      ],
    },
    tactical_triggers: [
      { type: "formation", urgency: "high",
        recommendation: "Berabere + son 15 dk → hücum dizilim 4-2-3-1 → 4-3-3" },
    ],
    risk_monitor: {
      card_flags: [{
        player_external_id: 5, severity: "high",
        message: "Player 5 sarı + 4 düello — ikinci sarı riski",
      }],
      injury_flags: [{
        player_external_id: 9, severity: "medium",
        message: "Player 9 fatigue 0.72 — sakatlık riski",
      }],
      time_management: lateOrStop
        ? "Berabere + son dakikalar → dengeli; kazanma fırsatı kolla"
        : "Normal tempo — henüz zaman yönetimi devreye girmedi",
    },
    closing_strategy: phase === "early" ? {
      score_state: "level", closing_phase: "early", urgency_level: "low",
      key_message: "Berabere · erken evre → standart oyun",
      recipe: { tempo: "normal", positioning: "normal", sub_priority: "yok",
        set_pieces: "alma", extra_note: "Kapanış evresi değil — plan koru" },
      risk_reward: { take_risk: false, rationale: "Risk eşiği yok",
        threshold_breached: "none" },
    } : phase === "mid" ? {
      score_state: "level", closing_phase: "mid", urgency_level: "moderate",
      key_message: "Berabere · orta evre → tempo: normal",
      recipe: { tempo: "normal", positioning: "normal", sub_priority: "taze koşucu",
        set_pieces: "alma", extra_note: "Dengeli — momentum izle" },
      risk_reward: { take_risk: false, rationale: "Risk eşiği fırlamadı",
        threshold_breached: "none" },
    } : phase === "late" ? {
      score_state: "level", closing_phase: "late", urgency_level: "high",
      key_message: "Berabere · son 15 dk → tempo: yükselt, ikame: hücumcu",
      recipe: {
        tempo: "yükselt", positioning: "yüksel", sub_priority: "hücumcu",
        set_pieces: "risk-al", extra_note: "3 puan kovalamanın zamanı — kanat genişlet",
      },
      risk_reward: { take_risk: false,
        rationale: "Berabere + dk 80 — risk eşiği henüz fırlamamış",
        threshold_breached: "none" },
    } : {
      score_state: "level", closing_phase: "stoppage", urgency_level: "critical",
      key_message: "Berabere · uzatma → acil tempo, all-out, hücumcu",
      recipe: {
        tempo: "acil", positioning: "all-out", sub_priority: "hücumcu",
        set_pieces: "risk-al",
        extra_note: "Berabere kabul mu? Kazanmak için tam risk",
      },
      risk_reward: { take_risk: true,
        rationale: "Berabere + son 5 dk — kazanmak için risk al",
        threshold_breached: "diff==0 ve dk>=85" },
    },
    star_feed: {
      involvement_state: earlyMid ? "balanced" : "starved",
      suggested_action: earlyMid ? "OK" : "ON",
      pass_share_pct: earlyMid ? 14.2 : 3.4,
      tactical_advice: earlyMid
        ? "Yıldız dengeli besleniyor, tempo standart"
        : "Yıldız top almıyor — kanat oyuncuları içe çek, dik pas hattı yarat",
    },
    foul_pressure: lateOrStop ? {
      tactical_fouling_alert: true, our_high_foul_alert: false,
      escalation_alert: true,
      referee_card_pressure: phase === "stoppage" ? "high" : "moderate",
      tactical_advice: phase === "stoppage"
        ? "Rakip ritim kırma fauluyor — hızlı restart · Hakem kart eşiğinde — temaslı pres düşür"
        : "Rakip ofansif bölgemizde fauluyor — duran top fırsatına dön",
    } : {
      tactical_fouling_alert: false, our_high_foul_alert: false,
      escalation_alert: false, referee_card_pressure: "low",
      tactical_advice: "Faul ritmi normal — standart oyun planına devam",
    },
    context: {
      one_liner: phase === "early"
        ? "İzleme modu — net karar yok, plan koru"
        : phase === "mid"
        ? "ŞİMDİ: Dengeli — momentum izle (güven: orta)"
        : phase === "late"
        ? "ŞİMDİ: Berabere · son 15 dk → tempo: yükselt (güven: yüksek)"
        : "ŞİMDİ: Uzatma → acil tempo, all-out (güven: yüksek)",
      primary: phase === "early" ? null : {
        headline: phase === "mid"
          ? "Dengeli — momentum izle, fırsat kolla"
          : phase === "late"
          ? "Berabere · son 15 dk → tempo: yükselt, ikame: hücumcu"
          : "Berabere · uzatma → acil tempo, all-out",
        theme_label: "oyun yönetimi",
        urgency: phase === "mid" ? 0.45
          : phase === "late" ? 0.8 : 0.95,
        confidence: phase === "mid" ? 0.6
          : phase === "late" ? 0.78 : 0.88,
        confidence_label: phase === "mid" ? "orta" : "yüksek",
        rationale: phase === "mid"
          ? "Momentum hafif negatif; closing reçetesi henüz normal"
          : phase === "late"
          ? `${minute}. dk, berabere — closing_strategy primary; aynı anda: `
            + "foul_pressure (rakip ritim kırıyor), star_feed (yıldız aç) → karar net"
          : `${minute}. dk uzatma, berabere — kazanmak için tam risk; `
            + "foul_pressure (hakem eşiği), star_feed (starved) eşzamanlı",
      },
      secondary: lateOrStop ? [
        { headline: "Yıldız top almıyor — kanat içe çek",
          theme_label: "taktiksel ayar",
          urgency: 0.75, confidence: 0.72, confidence_label: "yüksek",
          rationale: "star_feed: %3.4 pas (starved)" },
      ] : [],
    },
  };
}

// --------------------------------------------------------------------------- //
// Kart bileşenleri
// --------------------------------------------------------------------------- //

function Scoreboard({
  minute, score, urgency, momentum,
}: { minute: number; score: string;
     urgency: number; momentum: number }) {
  const [home, away] = score.split("-").map((s) => parseInt(s.trim()) || 0);
  const tone = urgency >= 0.8 ? "var(--crit)"
    : urgency >= 0.55 ? "var(--high)"
    : urgency >= 0.35 ? "var(--mid)" : "var(--low)";
  // Momentum tilt bar: -1 (rakip) .. +1 (biz). Görsel olarak 0-100% bar.
  const tiltPct = Math.max(0, Math.min(100, 50 + momentum * 50));
  const phaseLabel = minute < 45 ? "1. Yarı"
    : minute < 50 ? "Devre Arası"
    : minute < 90 ? "2. Yarı" : "Uzatma";
  return (
    <div className="rc" style={{
      marginBottom: 16, padding: 0, overflow: "hidden",
      borderTop: `3px solid ${tone}`,
    }}>
      <div style={{
        display: "grid", gridTemplateColumns: "1fr auto 1fr",
        alignItems: "center", padding: "16px 18px",
        background: "linear-gradient(180deg, var(--panel) 0%, var(--panel2) 100%)",
        gap: 16,
      }}>
        <div style={{ textAlign: "right" }}>
          <div style={{ fontSize: 10, textTransform: "uppercase",
            color: "var(--muted)", letterSpacing: 0.7, fontWeight: 700,
            marginBottom: 2 }}>BİZ</div>
          <div style={{ fontSize: 36, fontWeight: 900, color: "var(--ink)",
            lineHeight: 1, fontFamily: "JetBrains Mono, monospace" }}>{home}</div>
        </div>
        <div style={{ textAlign: "center", padding: "0 12px" }}>
          <div style={{ fontSize: 11, color: "var(--muted)", fontWeight: 700,
            letterSpacing: 0.5, marginBottom: 4 }}>{phaseLabel}</div>
          <div style={{ fontSize: 28, fontWeight: 800, color: tone,
            fontFamily: "JetBrains Mono, monospace", lineHeight: 1 }}>
            {minute}&apos;
          </div>
        </div>
        <div>
          <div style={{ fontSize: 10, textTransform: "uppercase",
            color: "var(--muted)", letterSpacing: 0.7, fontWeight: 700,
            marginBottom: 2 }}>RAKİP</div>
          <div style={{ fontSize: 36, fontWeight: 900, color: "var(--ink)",
            lineHeight: 1, fontFamily: "JetBrains Mono, monospace" }}>{away}</div>
        </div>
      </div>
      {/* Momentum tilt mini-bar — saha boyutu görsel proxy */}
      <div style={{ height: 6, background: "var(--panel2)",
        position: "relative", borderTop: "1px solid var(--line)" }}>
        <div style={{
          position: "absolute", left: 0, top: 0, height: "100%",
          width: `${tiltPct}%`,
          background: tiltPct > 60 ? "var(--low)"
            : tiltPct < 40 ? "var(--high)" : "var(--mid)",
          transition: "width 600ms ease",
        }} />
        <div style={{ position: "absolute", left: "50%", top: -2, bottom: -2,
          width: 1, background: "var(--ink)", opacity: 0.4 }} />
      </div>
      <div style={{ display: "flex", justifyContent: "space-between",
        padding: "4px 18px", fontSize: 9.5, color: "var(--muted)",
        textTransform: "uppercase", letterSpacing: 0.5 }}>
        <span>Biz baskın</span><span>Momentum</span><span>Rakip baskın</span>
      </div>
    </div>
  );
}

function AiBriefPanel({ brief }: { brief: string | null | undefined }) {
  if (!brief) return null;
  const isStub = brief.startsWith("[stub:") || brief.startsWith("[demo]");
  return (
    <div className="rc" style={{
      marginBottom: 16, padding: "12px 16px",
      borderLeft: "3px solid var(--accent)",
      background: "var(--panel)",
    }}>
      <div style={{ display: "flex", alignItems: "center", gap: 8,
        marginBottom: 8 }}>
        <span style={{ fontSize: 14 }}>🤖</span>
        <h3 style={{ fontSize: 11.5, textTransform: "uppercase",
          letterSpacing: 0.7, color: "var(--muted)", margin: 0,
          fontWeight: 700 }}>AI maç-içi brief</h3>
        {isStub && (
          <span style={{ marginLeft: "auto", fontSize: 10, color: "var(--dim)",
            textTransform: "uppercase", letterSpacing: 0.5 }}>
            stub
          </span>
        )}
      </div>
      <div style={{ fontSize: 13, color: "var(--ink)", lineHeight: 1.6,
        fontStyle: isStub ? "italic" : "normal",
        opacity: isStub ? 0.85 : 1 }}>
        {brief}
      </div>
    </div>
  );
}

function ClipModal({
  meta, onClose,
}: { meta: ClipMeta; onClose: () => void }) {
  return (
    <div
      onClick={onClose}
      style={{
        position: "fixed", inset: 0, zIndex: 100,
        background: "rgba(0,0,0,0.55)",
        display: "flex", alignItems: "center", justifyContent: "center",
        padding: 20,
      }}
    >
      <div
        onClick={(e) => e.stopPropagation()}
        className="rc"
        style={{
          maxWidth: 560, width: "100%", padding: 0, overflow: "hidden",
          background: "var(--panel)",
        }}
      >
        <div style={{
          display: "flex", alignItems: "center", gap: 10,
          padding: "12px 16px", borderBottom: "1px solid var(--line)",
          background: "var(--panel2)",
        }}>
          <span style={{ fontSize: 16 }}>▶</span>
          <div>
            <div style={{ fontWeight: 700, color: "var(--ink)",
              fontSize: 13 }}>Karar anı klibi</div>
            <div style={{ fontSize: 11, color: "var(--muted)",
              fontFamily: "JetBrains Mono, monospace" }}>
              {meta.poster_minute_label} · {meta.duration_seconds}sn ·
              {" "}{meta.clip_id}
            </div>
          </div>
          <button
            type="button" onClick={onClose}
            aria-label="Kapat"
            style={{
              marginLeft: "auto", padding: "4px 10px",
              border: "1px solid var(--line)", borderRadius: 4,
              background: "transparent", cursor: "pointer", fontSize: 14,
              color: "var(--muted)",
            }}
          >✕</button>
        </div>
        <div style={{
          aspectRatio: "16/9", background: "var(--ink)",
          display: "flex", alignItems: "center", justifyContent: "center",
          color: "var(--panel)", padding: 20, textAlign: "center",
          backgroundImage: meta.thumbnail_url
            ? `url(${meta.thumbnail_url})` : undefined,
          backgroundSize: "cover", backgroundPosition: "center",
        }}>
          {!meta.available && (
            <div>
              <div style={{ fontSize: 28, marginBottom: 8 }}>🎬</div>
              <div style={{ fontSize: 13, fontWeight: 700, marginBottom: 4 }}>
                Video kaynağı bağlanmadı
              </div>
              <div style={{ fontSize: 11, opacity: 0.7, lineHeight: 1.5,
                maxWidth: 360, margin: "0 auto" }}>
                Broadcast / CMS bağlandığında bu pencerede {meta.duration_seconds}
                sn'lik karar anı oynar (kaynak: {meta.source}).
                <br />Backend: CLIP_BASE_URL env.
              </div>
            </div>
          )}
          {meta.available && meta.video_url && (
            <video
              src={meta.video_url} controls autoPlay
              style={{ width: "100%", height: "100%" }}
            >
              Video desteklenmiyor — <a href={meta.video_url}>indir</a>.
            </video>
          )}
        </div>
      </div>
    </div>
  );
}

/** Güven rozeti — ölçülmüş gerçeğe göre davranır.
 *
 * NEDEN BÖYLE: Backend'in kalibrasyonu kendi geçmişinden öğreniyor ve
 * 513 ölçülmüş kararda ŞUNU BULDU — kanıt seviyesi sonucu ayırt etmiyor
 * (AUC 0.51), izotonik regresyon tüm binleri taban orana çöktürüyor. Yani
 * "güven: yüksek (%88)" yazmak, kendi ölçümümüzün yalanladığı bir kesinlik
 * satmaktır. Koç sisteme bir kez yalan söylettiyse bir daha açmaz.
 *
 * Bu yüzden `calibration_note` "AYIRT ETMİYOR" diyorsa yüzde GÖSTERİLMEZ;
 * yerine kanıt gücü (elimizde ne kadar bilgi var) ve uyarı gösterilir.
 * Kalibrasyon gerçekten ayırt ediyorsa yüzde hak edilmiştir, gösterilir.
 */
function ConfidenceBadge({ primary }: { primary: ContextPrimary }) {
  const not = primary.calibration_note ?? "";
  const kanit = primary.evidence ?? primary.confidence ?? 0;

  // ÜÇ DURUM — üçü de farklı şey söyler, karıştırılmamalı:
  //  (a) kalibrasyon hiç kurulmadı (yetersiz geçmiş) → elimizde yalnız KANIT var
  //  (b) kuruldu ama ayırt etmiyor → yüzde takımın taban oranı, karara özel değil
  //  (c) kuruldu ve ayırt ediyor → yüzde hak edilmiş, İSABET olarak gösterilir
  const kalibreEdilmedi = not === "";
  const ayirtEtmiyor = not.includes("AYIRT ETMİYOR");

  if (kalibreEdilmedi || ayirtEtmiyor) {
    return (
      <span
        data-testid="confidence-badge"
        // Durum metinden DEĞİL bu nitelikten okunur: Türkçe "İ" küçültülünce
        // birleşik noktalı karaktere dönüşüyor ("İSABET".toLowerCase() →
        // "i̇sabet") ve metin eşleştirmesi sessizce tutmuyor.
        data-state={kalibreEdilmedi ? "kalibrasyon-yok" : "ayirt-etmiyor"}
        title={kalibreEdilmedi
          ? "Bu takım için henüz yeterli ölçülmüş karar yok; gösterilen değer kanıt gücüdür, isabet olasılığı değil."
          : not}
        style={{ fontSize: 11, color: "var(--muted)", display: "flex",
          alignItems: "center", gap: 5 }}
      >
        kanıt: <b style={{ color: "var(--ink)" }}>{primary.confidence_label}</b>
        <span style={{ fontSize: 9.5, fontWeight: 700, color: "var(--mid)",
          border: "1px solid var(--mid)", borderRadius: 4, padding: "1px 5px",
          letterSpacing: 0.3 }}>
          {kalibreEdilmedi ? "İSABET HENÜZ BİLİNMİYOR" : "İSABET ÖLÇÜLEMEDİ"}
        </span>
      </span>
    );
  }
  return (
    <span data-testid="confidence-badge" data-state="kalibre" title={not}
      style={{ fontSize: 11, color: "var(--muted)" }}>
      isabet: <b style={{ color: "var(--ink)" }}>
        {primary.confidence_label} (%{Math.round((primary.confidence ?? 0) * 100)})
      </b>
      <span style={{ color: "var(--dim)" }}>
        {" · kanıt %"}{Math.round(kanit * 100)}
      </span>
    </span>
  );
}

/**
 * Koç işareti — iki buton, ikisi de KAYDEDER.
 *
 * "Uygulamadım" kaydı boş bir tık değil, karşı-olgudur: aynı durumda öneri
 * uygulanmayınca ne olduğu ancak bu kayıtla ölçülür (`decisions/uplift`).
 * Ölçüldü (502 öneri, hiçbiri uygulanmamış): karşı-olgu olmadan hiçbir sinyal
 * öneri kalitesini ayırt edemiyor. Bu yüzden tek "uygula" butonu yetmez.
 */
function PrimaryBanner({
  ctx, onApply, applyState, appliedChoice, onWatchClip,
}: { ctx: ContextDecision | undefined;
     onApply?: (applied: boolean) => void;
     applyState?: "idle" | "saving" | "saved" | "error";
     appliedChoice?: boolean | null;
     onWatchClip?: () => void }) {
  const p = ctx?.primary;
  const urgency = p?.urgency ?? 0;
  const isCritical = urgency >= 0.85;
  const tone = urgency >= 0.8 ? "var(--crit)"
    : urgency >= 0.55 ? "var(--high)" : "var(--mid)";
  if (!p) {
    return (
      <div className="rc" style={{
        marginBottom: 16, borderLeft: "3px solid var(--dim)",
        padding: "16px 18px", display: "flex", alignItems: "center", gap: 12,
      }}>
        <span style={{ fontSize: 22 }}>👀</span>
        <div style={{ fontSize: 13, color: "var(--muted)" }}>
          <b style={{ color: "var(--ink)", display: "block", marginBottom: 2 }}>
            İzleme modu
          </b>
          {ctx?.one_liner || "Henüz net bir aksiyon yok — planı koru, izlemeye devam"}
        </div>
      </div>
    );
  }
  return (
    // data-testid: "ŞİMDİ ŞUNU YAP" / "son 15 dk" gibi ifadeler sayfadaki
    // birden çok kartta geçiyor; E2E'nin BİRİNCİL AFİŞİ kastettiği açık olmalı.
    <div className="rc" data-testid="primary-action" style={{
      marginBottom: 16, padding: 0, overflow: "hidden",
      borderLeft: `4px solid ${tone}`,
      animation: isCritical ? "decisionPulse 1.6s ease-in-out infinite" : undefined,
    }}>
      <style>{`
        @keyframes decisionPulse {
          0%, 100% { box-shadow: 0 0 0 0 ${tone}33; }
          50% { box-shadow: 0 0 0 8px ${tone}00; }
        }
      `}</style>
      <div style={{
        padding: "10px 16px", borderBottom: "1px solid var(--line)",
        background: "var(--panel2)", display: "flex", alignItems: "center", gap: 10,
      }}>
        <span style={{ fontSize: 14, lineHeight: 1 }}>
          {isCritical ? "⚠" : urgency >= 0.55 ? "🔔" : "💡"}
        </span>
        <span style={{ fontSize: 11, textTransform: "uppercase",
          letterSpacing: 0.8, color: tone, fontWeight: 800 }}>
          {isCritical ? "ŞİMDİ — KRİTİK" : "ŞİMDİ ŞUNU YAP"}
        </span>
        <span style={{ marginLeft: "auto", fontSize: 10, textTransform: "uppercase",
          color: tone, border: `1px solid ${tone}`, borderRadius: 999,
          padding: "2px 9px", fontWeight: 700, letterSpacing: 0.6 }}>
          {p.theme_label}
        </span>
        <ConfidenceBadge primary={p} />
      </div>
      <div style={{ padding: "18px" }}>
        <div style={{ fontSize: 19, fontWeight: 800, color: "var(--ink)",
          lineHeight: 1.35, marginBottom: 10, letterSpacing: -0.2 }}>
          {p.headline}
        </div>
        <div style={{ fontSize: 12.5, color: "var(--muted)", lineHeight: 1.65 }}>
          {p.rationale}
        </div>
        {p.drivers && p.drivers.length > 0 && (
          <div style={{ marginTop: 10, display: "flex", flexWrap: "wrap",
            gap: 6 }}>
            {p.drivers.slice(0, 5).map((d, i) => {
              const isHistory = d.toLowerCase().includes("geçmiş")
                || d.toLowerCase().includes("doğru çıktı");
              return (
                <span key={i} style={{
                  fontSize: 10.5, padding: "2px 8px", borderRadius: 999,
                  background: isHistory
                    ? "color-mix(in srgb, var(--accent) 12%, transparent)"
                    : "var(--panel2)",
                  color: isHistory ? "var(--accent)" : "var(--muted)",
                  border: `1px solid ${isHistory ? "var(--accent)" : "var(--line)"}`,
                  fontWeight: isHistory ? 700 : 500,
                }}>
                  {isHistory ? "📊 " : ""}{d}
                </span>
              );
            })}
          </div>
        )}
        {(onApply || onWatchClip) && (
          <div style={{ marginTop: 14, display: "flex",
            alignItems: "center", gap: 8, flexWrap: "wrap" }}>
            {onApply && applyState === "saved" && (
              <span data-testid="applied-saved" style={{
                padding: "8px 14px", borderRadius: 4, fontWeight: 700,
                fontSize: 12.5, letterSpacing: 0.3,
                background: appliedChoice ? "var(--low)" : "var(--panel2)",
                color: appliedChoice ? "var(--panel)" : "var(--ink)",
                border: appliedChoice ? "none" : "1px solid var(--line)",
              }}>
                {appliedChoice ? "✓ Uyguladım · kaydedildi" : "✗ Uygulamadım · kaydedildi"}
              </span>
            )}
            {onApply && applyState !== "saved" && (
              <>
                <button
                  type="button"
                  data-testid="apply-yes"
                  onClick={() => onApply(true)}
                  disabled={applyState === "saving"}
                  style={{
                    padding: "8px 16px", background: tone,
                    color: "var(--panel)", border: "none", borderRadius: 4,
                    cursor: "pointer", fontWeight: 700, fontSize: 12.5,
                    letterSpacing: 0.3, opacity: applyState === "saving" ? 0.6 : 1,
                  }}
                >
                  {applyState === "saving" && appliedChoice === true ? "Kaydediliyor…"
                    : applyState === "error" && appliedChoice === true ? "⚠ Hata · Tekrar dene"
                    : "✓ Uyguladım"}
                </button>
                <button
                  type="button"
                  data-testid="apply-no"
                  onClick={() => onApply(false)}
                  disabled={applyState === "saving"}
                  title="Öneriyi uygulamadıysan da kaydet — karşı-olgu olarak ölçülür"
                  style={{
                    padding: "8px 14px", background: "var(--panel2)",
                    color: "var(--ink)", border: "1px solid var(--line)",
                    borderRadius: 4, cursor: "pointer", fontWeight: 600,
                    fontSize: 12.5, opacity: applyState === "saving" ? 0.6 : 1,
                  }}
                >
                  {applyState === "saving" && appliedChoice === false ? "Kaydediliyor…"
                    : applyState === "error" && appliedChoice === false ? "⚠ Hata · Tekrar dene"
                    : "✗ Uygulamadım"}
                </button>
              </>
            )}
            {onWatchClip && (
              <button
                type="button"
                onClick={onWatchClip}
                style={{
                  padding: "8px 14px", background: "var(--panel2)",
                  color: "var(--ink)", border: "1px solid var(--line)",
                  borderRadius: 4, cursor: "pointer",
                  fontWeight: 600, fontSize: 12.5,
                  display: "inline-flex", alignItems: "center", gap: 6,
                }}
                title="Karar anının video kesidini aç"
              >
                <span style={{ fontSize: 14 }}>▶</span> İzle
              </button>
            )}
            {applyState !== "saved" && (
              <span style={{ fontSize: 11, color: "var(--muted)" }}>
                ikisi de kaydedilir · uygulanmayan öneri karşı-olgu olur · sonuç maç sonunda ölçülür
              </span>
            )}
          </div>
        )}
      </div>
    </div>
  );
}

function EngineCard({
  title, icon, accent, tooltip, testId, children,
}: { title: string; icon?: string; accent?: string;
     tooltip?: string; testId?: string; children: React.ReactNode }) {
  const [hover, setHover] = useState(false);
  return (
    <div className="rc" data-testid={testId} style={{
      marginBottom: 12, position: "relative",
      borderLeft: accent ? `3px solid ${accent}` : undefined,
      transition: "transform 120ms ease, box-shadow 120ms ease",
    }}
      onMouseEnter={(e) => {
        (e.currentTarget as HTMLDivElement).style.transform = "translateY(-1px)";
      }}
      onMouseLeave={(e) => {
        (e.currentTarget as HTMLDivElement).style.transform = "translateY(0)";
      }}
    >
      <div style={{ display: "flex", alignItems: "center", gap: 8,
        margin: "0 0 10px" }}>
        {icon && (
          <span style={{ fontSize: 14, lineHeight: 1 }}>{icon}</span>
        )}
        <h3 style={{ fontSize: 11.5, textTransform: "uppercase",
          letterSpacing: 0.7, color: "var(--muted)", margin: 0,
          fontWeight: 700 }}>{title}</h3>
        {tooltip && (
          <span
            onMouseEnter={() => setHover(true)}
            onMouseLeave={() => setHover(false)}
            style={{
              marginLeft: "auto", fontSize: 12, color: "var(--dim)",
              cursor: "help", border: "1px solid var(--line)",
              borderRadius: 999, width: 18, height: 18, lineHeight: "16px",
              textAlign: "center", fontWeight: 700,
            }}
            aria-label={tooltip}
          >?</span>
        )}
        {hover && tooltip && (
          <div style={{
            position: "absolute", top: 36, right: 8, zIndex: 10,
            maxWidth: 260, padding: "8px 10px",
            background: "var(--ink)", color: "var(--panel)",
            fontSize: 11, lineHeight: 1.5, borderRadius: 4,
            boxShadow: "0 4px 12px rgba(0,0,0,0.18)",
          }}>{tooltip}</div>
        )}
      </div>
      <div style={{ fontSize: 12.5, color: "var(--ink)", lineHeight: 1.6 }}>
        {children}
      </div>
    </div>
  );
}

function MomentumCard({ data }: { data?: MomentumOut }) {
  if (!data) return null;
  const score = data.score ?? data.momentum_score ?? 0;
  const holderRaw = data.holder ?? data.momentum_holder;
  const holder = holderRaw ? (HOLDER_TR[holderRaw] ?? holderRaw) : "—";
  const tone = score > 0.2 ? "var(--low)" : score < -0.2 ? "var(--high)" : "var(--mid)";
  return (
    <EngineCard title="Momentum" icon="📈" accent={tone} testId="momentum-card"
      tooltip="Son 10 dakikada hangi takım xT + şut + possession dalgasında baskın. Pres kırılma = bizim defansif aksiyonumuz aniden düştü mü.">
      <div><b>Sahip:</b> {holder} ({score >= 0 ? "+" : ""}{score.toFixed(2)})</div>
      {data.press_breaking && <div style={{ color: "var(--high)" }}>⚠ Pres kırılıyor</div>}
      {data.xg_swing_alert && <div style={{ color: "var(--crit)" }}>⚠ xG swing</div>}
      {data.alert_text && (
        <div style={{ marginTop: 6, color: "var(--muted)", fontSize: 11.5 }}>
          {data.alert_text}
        </div>
      )}
    </EngineCard>
  );
}

function ClosingCard({ data }: { data?: ClosingStrategy }) {
  if (!data) return null;
  const tone = data.urgency_level === "critical" ? "var(--crit)"
    : data.urgency_level === "high" ? "var(--high)" : "var(--mid)";
  return (
    <EngineCard title="Kapanış reçetesi" icon="⏱" accent={tone} testId="closing-recipe"
      tooltip="(skor_diff, dakika) → tempo + dizilim + ikame + duran top reçetesi. 'Önde 1-0, 80. dk, ne yapayım?' sorusunun pure-compute cevabı.">
      <div style={{ fontWeight: 700, marginBottom: 6 }}>{data.key_message}</div>
      <div style={{ fontSize: 11.5, color: "var(--muted)", lineHeight: 1.7 }}>
        <div data-testid="closing-tempo">tempo: <b style={{ color: "var(--ink)" }}>{data.recipe?.tempo}</b></div>
        <div>dizilim: <b style={{ color: "var(--ink)" }}>{data.recipe?.positioning}</b></div>
        <div>ikame: <b style={{ color: "var(--ink)" }}>{data.recipe?.sub_priority}</b></div>
        <div>duran top: <b style={{ color: "var(--ink)" }}>{data.recipe?.set_pieces}</b></div>
      </div>
      {data.recipe?.extra_note && (
        <div style={{ marginTop: 8, fontSize: 11.5, color: "var(--muted)" }}>
          {data.recipe.extra_note}
        </div>
      )}
      {data.risk_reward?.take_risk && (
        <div style={{ marginTop: 8, fontSize: 11.5, color: "var(--high)" }}>
          ⚠ Risk eşiği fırlamış: {data.risk_reward.rationale}
        </div>
      )}
    </EngineCard>
  );
}

function StarFeedCard({ data }: { data?: StarFeed }) {
  if (!data) return null;
  const state = data.involvement_state ?? "balanced";
  const tone = state === "starved" ? "var(--high)"
    : state === "well-fed" ? "var(--mid)" : "var(--low)";
  return (
    <EngineCard title="Yıldız beslemesi" icon="⭐" accent={tone}
      tooltip="Yıldız oyuncunun takım pasındaki payı + son üçte varlığı + xT katkısı. starved=aç, well-fed=çok besleniyor.">
      <div><b>Durum:</b> {state} ({data.pass_share_pct?.toFixed(1)}% pas)</div>
      <div><b>Aksiyon:</b> {data.suggested_action}</div>
      <div style={{ marginTop: 6, fontSize: 11.5, color: "var(--muted)" }}>
        {data.tactical_advice}
      </div>
    </EngineCard>
  );
}

function FoulPressureCard({ data }: { data?: FoulPressure }) {
  if (!data) return null;
  const ref = data.referee_card_pressure ?? "low";
  const tone = ref === "high" ? "var(--crit)"
    : data.tactical_fouling_alert ? "var(--high)" : "var(--mid)";
  return (
    <EngineCard title="Faul ritmi + hakem" icon="🟨" accent={tone}
      tooltip="Rakip ofansif faul yoğunluğu + bizim faul yığını + hakem kart eşiği. 3+ faul/10dk → ritim kırma sinyali.">
      <div style={{ fontSize: 11.5, color: "var(--muted)", marginBottom: 6 }}>
        Hakem kart eşiği: <b style={{ color: "var(--ink)" }}>{ref}</b>
        {data.tactical_fouling_alert && " · rakip ritim kırıyor"}
        {data.escalation_alert && " · yığılma var"}
      </div>
      <div>{data.tactical_advice}</div>
    </EngineCard>
  );
}

function RiskMonitorCard({ data }: { data?: RiskMonitor }) {
  if (!data) return null;
  const cards = data.card_flags ?? [];
  const inj = data.injury_flags ?? [];
  const tone = (cards.length || inj.length) ? "var(--high)" : "var(--mid)";
  return (
    <EngineCard title="Risk & zaman yönetimi" icon="🩹" accent={tone}
      tooltip="Sarı kart + yüksek düello sayısı = kart riski. fatigue ≥ 0.65 = sakatlık riski. Skor + dakika = zaman yönetimi reçetesi.">
      <div style={{ marginBottom: 8, fontSize: 12 }}>{data.time_management}</div>
      {cards.map((f, i) => (
        <div key={"c" + i} style={{ fontSize: 11.5, color: "var(--high)" }}>
          🟨 {f.message}
        </div>
      ))}
      {inj.map((f, i) => (
        <div key={"i" + i} style={{ fontSize: 11.5, color: "var(--crit)" }}>
          🩹 {f.message}
        </div>
      ))}
      {cards.length + inj.length === 0 && (
        <div style={{ fontSize: 11.5, color: "var(--muted)" }}>Aktif risk flag'i yok</div>
      )}
    </EngineCard>
  );
}

function SubTimingCard({ data }: { data?: SubTimingOut }) {
  if (!data) return null;
  const advices = (data.advices ?? []).map((a) => ({
    playerId: a.player_id ?? a.player_external_id,
    verdict: a.verdict ?? a.timing_verdict ?? "—",
    impact: a.impact ?? a.impact_estimate,
  }));
  const pkg = data.package ?? data.package_recommendation ?? [];
  const nowList = advices.filter((a) => a.verdict === "now");
  const tone = nowList.length ? "var(--high)" : "var(--mid)";
  return (
    <EngineCard title="İkame zamanlaması" icon="🔄" accent={tone}
      tooltip="Oyuncu yorgunluk projeksiyonu × skor durumu → 'şimdi/10dk sonra/bekle' verdict + paket önerisi.">
      <div style={{ fontSize: 11.5, color: "var(--muted)", marginBottom: 6 }}>
        {data.rationale ?? data.package_rationale}
      </div>
      {pkg.length > 0 && (
        <div style={{ marginBottom: 8 }}>
          <b>Paket:</b> {pkg.join(" + ")}
        </div>
      )}
      {advices.slice(0, 3).map((a, i) => (
        <div key={i} style={{ fontSize: 11.5 }}>
          • Oyuncu #{a.playerId} → <b>{a.verdict}</b>
          {a.impact != null && ` (etki: ${a.impact.toFixed(2)})`}
        </div>
      ))}
    </EngineCard>
  );
}

interface ActiveConceptOut {
  opponent_concepts?: { name: string; label: string; family: string }[];
  our_concepts?: { name: string; label: string; family: string }[];
  counter_advice?: string[];
  summary?: string;
}

function ActiveConceptsCard({ data }: { data?: ActiveConceptOut }) {
  if (!data) return null;
  const opp = data.opponent_concepts ?? [];
  const us = data.our_concepts ?? [];
  if (opp.length === 0 && us.length === 0) return null;
  return (
    <EngineCard title="Aktif konseptler" icon="🧠" accent="var(--accent)"
      tooltip="30+ taktiksel konseptin (gegenpressing, low_block, third_man, park_the_bus...) snapshot'a göre aktif hangileri. Counter advice rakibin konseptlerine karşı.">
      {opp.length > 0 && (
        <div style={{ marginBottom: 10 }}>
          <div style={{ fontSize: 10.5, color: "var(--muted)",
            textTransform: "uppercase", letterSpacing: 0.6, fontWeight: 700,
            marginBottom: 4 }}>Rakip ({opp.length})</div>
          <div style={{ display: "flex", flexWrap: "wrap", gap: 4 }}>
            {opp.slice(0, 4).map((c) => (
              <span key={c.name} style={{
                fontSize: 11, padding: "2px 8px", borderRadius: 999,
                background: "color-mix(in srgb, var(--high) 12%, transparent)",
                color: "var(--high)", border: "1px solid var(--high)",
                fontWeight: 600,
              }}>{c.label}</span>
            ))}
          </div>
        </div>
      )}
      {us.length > 0 && (
        <div style={{ marginBottom: 10 }}>
          <div style={{ fontSize: 10.5, color: "var(--muted)",
            textTransform: "uppercase", letterSpacing: 0.6, fontWeight: 700,
            marginBottom: 4 }}>Bizim ({us.length})</div>
          <div style={{ display: "flex", flexWrap: "wrap", gap: 4 }}>
            {us.slice(0, 4).map((c) => (
              <span key={c.name} style={{
                fontSize: 11, padding: "2px 8px", borderRadius: 999,
                background: "color-mix(in srgb, var(--low) 12%, transparent)",
                color: "var(--low)", border: "1px solid var(--low)",
                fontWeight: 600,
              }}>{c.label}</span>
            ))}
          </div>
        </div>
      )}
      {data.counter_advice && data.counter_advice.length > 0 && (
        <div style={{ marginTop: 6, fontSize: 11.5, color: "var(--ink)",
          lineHeight: 1.5 }}>
          {data.counter_advice.slice(0, 2).map((a, i) => (
            <div key={i} style={{ marginBottom: 3 }}>• {a}</div>
          ))}
        </div>
      )}
    </EngineCard>
  );
}

// Demo şekli düz dizi; backend engine `{triggers: [...]}` ve `trigger_type`/`fired` verir.
interface TacticalTriggerItem {
  type?: string; trigger_type?: string; urgency: string; recommendation: string; fired?: boolean;
}

function TacticalTriggersCard({
  data,
}: { data?: TacticalTriggerItem[] | { triggers?: TacticalTriggerItem[] } }) {
  const items = Array.isArray(data) ? data : (data?.triggers ?? []);
  if (items.length === 0) return null;
  return (
    <EngineCard title="Taktiksel trigger'lar" icon="🎯" accent="var(--mid)"
      tooltip="Dizilim değişimi, pres yüksekliği, kanat shift gibi ön-tanımlı kurallar bu dakikada ateşlendi mi.">
      {items.map((t, i) => (
        <div key={i} style={{ marginBottom: 6, opacity: t.fired === false ? 0.6 : 1 }}>
          <span style={{ fontSize: 10, textTransform: "uppercase",
            color: "var(--muted)", letterSpacing: 0.6 }}>
            [{t.type ?? t.trigger_type}/{t.urgency}]{t.fired === false && " · pasif"}
          </span>
          <div style={{ fontSize: 12.5 }}>{t.recommendation}</div>
        </div>
      ))}
    </EngineCard>
  );
}

interface MatchListItem {
  match_id: number;
  league_external_id: number;
  season: number;
  kickoff: string | null;
  home_team_external_id: number;
  away_team_external_id: number;
  home_score: number | null;
  away_score: number | null;
  event_count: number;
  foul_count: number;
}

function MatchSelector({
  value, onSelect,
}: { value: number; onSelect: (m: MatchListItem) => void }) {
  const { data, error, isLoading } = useSWR<{ matches: MatchListItem[]; total: number }>(
    "/admin/matches/with-events?limit=30", apiFetch,
    { revalidateOnFocus: false, shouldRetryOnError: false },
  );
  const matches = data?.matches ?? [];

  if (isLoading) {
    return (
      <label style={{ fontSize: 11.5 }}>
        Maç:
        <div style={{ marginTop: 2, padding: 6, color: "var(--muted)" }}>
          Yükleniyor…
        </div>
      </label>
    );
  }
  if (error || matches.length === 0) {
    return (
      <label style={{ fontSize: 11.5 }}>
        Maç (manuel):
        <input type="number" value={value}
          onChange={(e) => onSelect({
            match_id: parseInt(e.target.value) || 0,
            league_external_id: 0, season: 0, kickoff: null,
            home_team_external_id: 0, away_team_external_id: 0,
            home_score: null, away_score: null,
            event_count: 0, foul_count: 0,
          })}
          style={{ width: "100%", marginTop: 2, padding: 6,
            background: "var(--panel2)", color: "var(--ink)",
            border: "1px solid var(--line)", borderRadius: 4 }} />
        <div style={{ fontSize: 10, color: "var(--muted)", marginTop: 2 }}>
          Ingest'li maç bulunamadı — manuel id gir
        </div>
      </label>
    );
  }
  return (
    <label style={{ fontSize: 11.5 }}>
      Maç ({matches.length}):
      <select
        value={value}
        onChange={(e) => {
          const m = matches.find((x) => x.match_id === parseInt(e.target.value));
          if (m) onSelect(m);
        }}
        style={{ width: "100%", marginTop: 2, padding: 6,
          background: "var(--panel2)", color: "var(--ink)",
          border: "1px solid var(--line)", borderRadius: 4 }}
      >
        {matches.find((m) => m.match_id === value) === undefined && (
          <option value={value}>#{value} (özel)</option>
        )}
        {matches.map((m) => {
          const date = m.kickoff ? m.kickoff.slice(0, 10) : "—";
          const score = (m.home_score !== null && m.away_score !== null)
            ? `${m.home_score}-${m.away_score}` : "—";
          return (
            <option key={m.match_id} value={m.match_id}>
              {date} · #{m.match_id} · {m.home_team_external_id} vs {m.away_team_external_id}
              {" · "}{score} · {m.event_count} ev · {m.foul_count} foul
            </option>
          );
        })}
      </select>
    </label>
  );
}

function TimelineStrip({
  entries, currentMinute,
}: { entries: { minute: number; headline: string; theme_label: string;
                urgency: number; confidence_label: string }[];
     currentMinute: number }) {
  if (entries.length === 0) return null;
  return (
    <div className="rc" style={{
      marginBottom: 16, padding: "12px 14px",
      borderLeft: "3px solid var(--mid)",
    }}>
      <div style={{ display: "flex", alignItems: "center",
        justifyContent: "space-between", marginBottom: 10 }}>
        <h3 style={{ fontSize: 11.5, textTransform: "uppercase",
          letterSpacing: 0.7, color: "var(--muted)", margin: 0,
          fontWeight: 700 }}>Karar Geçmişi</h3>
        <span style={{ fontSize: 11, color: "var(--muted)" }}>
          {entries.length} tick · {entries[0].minute}&apos; → {entries[entries.length-1].minute}&apos;
        </span>
      </div>
      <div style={{ display: "flex", gap: 8, overflowX: "auto",
        paddingBottom: 4 }}>
        {entries.map((e, i) => {
          const isLast = i === entries.length - 1;
          const tone = e.urgency >= 0.8 ? "var(--crit)"
            : e.urgency >= 0.55 ? "var(--high)" : "var(--mid)";
          return (
            <div key={`${e.minute}-${i}`} style={{
              flex: "0 0 auto", minWidth: 200, maxWidth: 240,
              padding: "10px 12px", borderRadius: 6,
              background: isLast ? "var(--panel2)" : "transparent",
              border: `1px solid ${isLast ? tone : "var(--line)"}`,
              borderLeft: `3px solid ${tone}`,
              opacity: isLast ? 1 : 0.75,
            }}>
              <div style={{ display: "flex", alignItems: "center",
                gap: 6, marginBottom: 6 }}>
                <span style={{ fontFamily: "JetBrains Mono",
                  fontWeight: 800, fontSize: 13, color: "var(--ink)" }}>
                  {e.minute}&apos;
                </span>
                <span style={{ fontSize: 9.5, textTransform: "uppercase",
                  color: "var(--muted)", letterSpacing: 0.5 }}>
                  {e.theme_label}
                </span>
                {currentMinute === e.minute && (
                  <span style={{ marginLeft: "auto", fontSize: 9,
                    color: tone, fontWeight: 700 }}>● ŞİMDİ</span>
                )}
              </div>
              <div style={{ fontSize: 11.5, color: "var(--ink)",
                lineHeight: 1.4, overflow: "hidden",
                display: "-webkit-box", WebkitLineClamp: 2,
                WebkitBoxOrient: "vertical" as const }}>
                {e.headline}
              </div>
              <div style={{ marginTop: 4, fontSize: 10,
                color: "var(--muted)" }}>
                güven: {e.confidence_label}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

// --------------------------------------------------------------------------- //
// Sayfa
// --------------------------------------------------------------------------- //

interface LiveDigest {
  ai_brief: string;
  primary_headline: string | null;
  current_minute: number;
  score: string;
}

interface ClipMeta {
  clip_id: string;
  video_url: string | null;
  thumbnail_url: string | null;
  duration_seconds: number;
  poster_minute_label: string;
  available: boolean;
  source: string;
}

interface TimelineEntry {
  minute: number;
  headline: string;
  theme_label: string;
  urgency: number;
  confidence_label: string;
}

export interface LiveDecisionFrameProps {
  sub?: string;
  desc?: string;
  right: React.ReactNode;
  children: React.ReactNode;
}

function defaultFrame({ sub, desc, right, children }: LiveDecisionFrameProps) {
  return (
    <ConsoleShell active="/decisions/live" title="Maç-içi Karar" sub={sub} desc={desc} right={right}>
      {children}
    </ConsoleShell>
  );
}

export function LiveDecisionPanel({
  frame = defaultFrame,
}: { frame?: (p: LiveDecisionFrameProps) => React.ReactNode }) {
  const [minute, setMinute] = useState(80);
  const [matchId, setMatchId] = useState(DEFAULT_MATCH_ID);
  const [teamId, setTeamId] = useState(DEFAULT_TEAM_ID);
  const [starId, setStarId] = useState(DEFAULT_STAR_ID);
  const [playing, setPlaying] = useState(false);
  const [liveMode, setLiveMode] = useState(false);
  const [notifyEnabled, setNotifyEnabled] = useState(false);
  const [timeline, setTimeline] = useState<TimelineEntry[]>([]);
  const [applyState, setApplyState] = useState<"idle" | "saving" | "saved" | "error">("idle");
  // Koçun son işareti: true = uyguladım, false = uygulamadım (ikisi de kaydedilir)
  const [appliedChoice, setAppliedChoice] = useState<boolean | null>(null);
  const [clipMeta, setClipMeta] = useState<ClipMeta | null>(null);
  const [clipOpen, setClipOpen] = useState(false);
  const lastMinuteRef = useRef<number | null>(null);
  const lastAppliedRef = useRef<{ minute: number; headline: string } | null>(null);
  // Gösterilen önerinin PAYDA kaydı: koç dokunmasa bile bir kez yazılır.
  // Olmazsa "kaç öneri gösterildi" bilinmez ve uplift'in örneği kendi kendini
  // seçmiş olur (bkz. docs/PILOT-KARSI-OLGU-PLANI.md).
  const shownRef = useRef<Set<string>>(new Set());
  const lastNotifyRef = useRef<{ minute: number; at: number }>(
    { minute: -1, at: 0 },
  );

  // DEMO_MODE: yerel veri; CANLI: backend
  const apiPath = !DEMO_MODE
    ? `/admin/matches/${matchId}/live-decision`
      + `?my_team_id=${teamId}&current_minute=${minute}&star_player_id=${starId}`
    : null;
  const { data: liveData, error, isLoading } = useSWR<LiveDecisionResponse>(
    apiPath, apiFetch, {
      revalidateOnFocus: false, shouldRetryOnError: false,
      refreshInterval: liveMode ? LIVE_REFRESH_MS : 0,
    },
  );

  // AI brief (LiveDecisionDigestAgent) — primary değişince yeniden çağrılır
  const digestPath = !DEMO_MODE
    ? `/admin/matches/${matchId}/live-digest`
      + `?my_team_id=${teamId}&current_minute=${minute}&star_player_id=${starId}`
    : null;
  const { data: digestData } = useSWR<{ output: LiveDigest }>(
    digestPath, apiFetch, {
      revalidateOnFocus: false, shouldRetryOnError: false,
      refreshInterval: liveMode ? LIVE_REFRESH_MS : 0,
    },
  );

  const data = DEMO_MODE ? demoSnapshot(minute) : liveData;
  const aiBrief = DEMO_MODE
    ? demoLiveBrief(minute, data?.context?.primary?.headline ?? null)
    : digestData?.output?.ai_brief;

  // Saha overlay — son ~3 dk'nın pozisyon kareleri (StatsBomb 360 freeze-frame).
  // Limit aşılırsa backend en güncel kareleri korur; son kare çizilir, pencere
  // topa sahip olma payına gider.
  const trackingPath = !DEMO_MODE
    ? `/tracking/matches/${matchId}/frames`
      + `?from_minute=${Math.max(0, minute - 3)}&to_minute=${minute}&limit=150`
    : null;
  const { data: trackingData } = useSWR<{ frames: TrackingFrame[] }>(
    trackingPath, apiFetch, {
      revalidateOnFocus: false, shouldRetryOnError: false,
      refreshInterval: liveMode ? LIVE_REFRESH_MS : 0,
    },
  );
  const trackingFrames = DEMO_MODE ? demoTrackingWindow(minute) : (trackingData?.frames ?? []);
  const trackingFrame = trackingFrames.length ? trackingFrames[trackingFrames.length - 1] : null;
  const trackingTeamId = DEMO_MODE ? DEMO_TRACKING_HOME_TEAM_ID : teamId;

  // ▶ Replay otomasyonu — REPLAY_TICK_MS aralıkla dakika ilerletir
  useEffect(() => {
    if (!playing) return undefined;
    const id = setInterval(() => {
      setMinute((m) => {
        const next = m + REPLAY_MINUTE_STEP;
        if (next > 95) {
          setPlaying(false);
          return m;
        }
        return next;
      });
    }, REPLAY_TICK_MS);
    return () => clearInterval(id);
  }, [playing]);

  // Canlı mod (DEMO_MODE): SWR yerine dakikayı yavaşça (LIVE_REFRESH_MS) ilerlet
  useEffect(() => {
    if (!liveMode || !DEMO_MODE) return undefined;
    const id = setInterval(() => {
      setMinute((m) => {
        const next = Math.min(95, m + 1);
        if (next >= 95) setLiveMode(false);
        return next;
      });
    }, LIVE_REFRESH_MS);
    return () => clearInterval(id);
  }, [liveMode]);

  // Browser notification — critical urgency için tek seferlik (cooldown'lu)
  useEffect(() => {
    if (!notifyEnabled) return;
    const p = data?.context?.primary;
    if (!p || (p.urgency ?? 0) < 0.85) return;
    const now = Date.now();
    const last = lastNotifyRef.current;
    if (last.minute === minute && now - last.at < NOTIFY_COOLDOWN_MS) return;
    if (typeof Notification === "undefined" || Notification.permission !== "granted") return;
    new Notification(`⚠ ${minute}' KRİTİK KARAR`, {
      body: p.headline ?? "ŞİMDİ aksiyon gerekli",
      tag: `live-decision-${minute}`,
      icon: "/icon.svg",
    });
    lastNotifyRef.current = { minute, at: now };
  }, [data, minute, notifyEnabled]);

  // Timeline: her yeni dakika kararını biriktir (aynı dakika tekrarlamasın)
  useEffect(() => {
    const p = data?.context?.primary;
    if (!p || lastMinuteRef.current === minute) return;
    lastMinuteRef.current = minute;
    setTimeline((prev) => [
      ...prev.slice(-(TIMELINE_MAX - 1)),
      {
        minute,
        headline: p.headline ?? "—",
        theme_label: p.theme_label ?? "—",
        urgency: p.urgency ?? 0,
        confidence_label: p.confidence_label ?? "—",
      },
    ]);
  }, [minute, data]);

  function resetTimeline() {
    setTimeline([]);
    lastMinuteRef.current = null;
    lastAppliedRef.current = null;
    setApplyState("idle");
    setAppliedChoice(null);
  }

  // Dakika değişince apply state reset (her dakika için yeni karar)
  useEffect(() => {
    const p = data?.context?.primary;
    const last = lastAppliedRef.current;
    if (!last) return;
    if (last.minute !== minute || last.headline !== (p?.headline ?? "")) {
      setApplyState("idle");
      setAppliedChoice(null);
    }
  }, [minute, data]);

  async function handleWatchClip() {
    const p = data?.context?.primary;
    const themeToType: Record<string, string> = {
      "oyuncu değişikliği": "substitution",
      "taktiksel ayar": "tactical_instruction",
      "duran top": "set_piece",
      "oyun yönetimi": "tactical_instruction",
    };
    const decisionType = themeToType[p?.theme_label ?? ""] ?? "other";
    if (DEMO_MODE) {
      // Stub meta — backend yok, deterministic clip_id ile placeholder
      const startSec = Math.max(0, Math.round(minute * 60) - 30);
      const endSec = Math.round(minute * 60) + 5;
      setClipMeta({
        clip_id: `clip-9300-${Math.round(minute * 60)}-${decisionType.slice(0, 3)}`,
        video_url: null, thumbnail_url: null,
        duration_seconds: endSec - startSec,
        poster_minute_label: `${Math.floor(minute)}' ${Math.round((minute % 1) * 60).toString().padStart(2, "0")}"`,
        available: false, source: "stub",
      });
      setClipOpen(true);
      return;
    }
    try {
      const res = await apiFetch<{ value: ClipMeta }>(
        `/admin/matches/${matchId}/clip`
        + `?minute=${minute}&decision_type=${decisionType}`,
      );
      setClipMeta(res.value);
      setClipOpen(true);
    } catch {
      setClipMeta(null);
    }
  }

  // applied=false da KAYDEDİLİR: uygulanmayan öneri, aynı durumda "hiçbir şey
  // yapılmasaydı"nın gözlemi — öneri etkisi ancak onunla ölçülür.
  // Öneri ekranda belirdiği anda applied=null ile kaydedilir. Uç nokta 5 dk
  // penceresinde mükerrerini birleştirdiği için her sorguda satır açılmaz;
  // koç dokununca AYNI satır işaretlenir.
  useEffect(() => {
    const p = data?.context?.primary;
    if (DEMO_MODE || !p) return;
    const key = `${matchId}|${teamId}|${p.theme_label ?? ""}|${Math.floor(minute / 5)}`;
    if (shownRef.current.has(key)) return;
    shownRef.current.add(key);
    const themeToType: Record<string, string> = {
      "oyuncu değişikliği": "substitution",
      "taktiksel ayar": "tactical_instruction",
      "duran top": "tactical_instruction",
      "oyun yönetimi": "tactical_instruction",
    };
    void apiFetch(`/admin/matches/${matchId}/decisions`, {
      method: "POST",
      body: JSON.stringify({
        team_external_id: teamId, minute, period: minute < 45 ? 1 : 2,
        decision_type: themeToType[p.theme_label ?? ""] ?? "other",
        notes: p.headline, recommended: true, applied: null,
        confidence: p.confidence,
      }),
    }).catch(() => {
      // Payda kaydı başarısız olursa öneriyi tekrar denemeye bırak
      shownRef.current.delete(key);
    });
  }, [data?.context?.primary, matchId, teamId, minute]);

  async function handleApply(applied: boolean) {
    const p = data?.context?.primary;
    if (!p) return;
    setAppliedChoice(applied);
    setApplyState("saving");
    // decision_type mapping (theme_label → backend tip)
    const themeToType: Record<string, string> = {
      "oyuncu değişikliği": "substitution",
      "taktiksel ayar": "tactical_instruction",
      "duran top": "tactical_instruction",
      "oyun yönetimi": "tactical_instruction",
    };
    const decisionType = themeToType[p.theme_label ?? ""] ?? "other";
    try {
      if (DEMO_MODE) {
        // Demo: backend yok, sadece UI feedback
        await new Promise((r) => setTimeout(r, 400));
        setApplyState("saved");
      } else {
        // context_json — score_state + closing_phase + theme; geçmiş hit_rate
        // bu state'e göre filtrelenir (context_pipeline _hit_rate state-filter)
        const closing = data?.closing_strategy;
        await apiFetch(`/admin/matches/${matchId}/decisions`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            team_external_id: teamId,
            minute,
            period: minute < 45 ? 1 : 2,
            decision_type: decisionType,
            notes: p.headline,
            recommended: true,
            applied,
            confidence: p.confidence,
            context_json: {
              score_state: closing?.score_state ?? null,
              closing_phase: closing?.closing_phase ?? null,
              theme: p.theme_label ?? null,
              urgency: p.urgency ?? null,
              // Külliyat (`scripts/decision_corpus seed`) ile aynı alanlar:
              // pilot verisi aynı karneden geçebilsin.
              signal_type: p.signal_type ?? null,
              confidence_terms: p.confidence_terms ?? null,
            },
          }),
        });
        setApplyState("saved");
      }
      lastAppliedRef.current = { minute, headline: p.headline ?? "" };
    } catch {
      setApplyState("error");
    }
  }

  const right = (
    <>
      <div className="rc">
        <h3>Kontroller</h3>
        <div style={{ display: "grid", gap: 10 }}>
          <label style={{ fontSize: 11.5 }}>
            Dakika: <b>{minute}&apos;</b>
            <input type="range" min={50} max={95} value={minute}
              onChange={(e) => { setPlaying(false); setMinute(parseInt(e.target.value)); }}
              style={{ width: "100%", marginTop: 4 }} />
          </label>
          <div style={{ display: "flex", gap: 6 }}>
            <button
              type="button"
              onClick={() => {
                if (playing) { setPlaying(false); return; }
                if (minute >= 95) { setMinute(60); resetTimeline(); }
                setPlaying(true);
              }}
              style={{
                flex: 1, padding: "8px 10px",
                background: playing ? "var(--crit)" : "var(--accent, var(--ink))",
                color: playing ? "var(--ink)" : "var(--panel)",
                border: "none", borderRadius: 4, cursor: "pointer",
                fontWeight: 700, fontSize: 12,
              }}
            >
              {playing ? "⏸ Duraklat" : "▶ Replay (60→95)"}
            </button>
            <button
              type="button"
              onClick={() => { resetTimeline(); setMinute(60); }}
              style={{
                padding: "8px 10px", background: "var(--panel2)",
                color: "var(--ink)", border: "1px solid var(--line)",
                borderRadius: 4, cursor: "pointer", fontSize: 12,
              }}
              title="Timeline sıfırla, başa dön"
            >
              ↺
            </button>
          </div>
          <label style={{
            display: "flex", alignItems: "center", gap: 8, fontSize: 11.5,
            padding: "6px 10px", background: liveMode ? "var(--panel2)" : "transparent",
            borderRadius: 4, border: "1px solid var(--line)", cursor: "pointer",
          }}>
            <input
              type="checkbox" checked={liveMode}
              onChange={(e) => {
                setLiveMode(e.target.checked);
                if (e.target.checked) setPlaying(false);
              }}
            />
            <span>
              <b>Canlı mod</b>
              <span style={{ color: "var(--muted)", marginLeft: 6 }}>
                ({DEMO_MODE ? "+1 dk/5sn" : "5sn'de bir yenile"})
              </span>
            </span>
            {liveMode && (
              <span style={{ marginLeft: "auto", fontSize: 9, color: "var(--crit)",
                fontWeight: 700, letterSpacing: 0.5 }}>● LIVE</span>
            )}
          </label>
          <label style={{
            display: "flex", alignItems: "center", gap: 8, fontSize: 11.5,
            padding: "6px 10px", borderRadius: 4,
            border: "1px solid var(--line)", cursor: "pointer",
          }}>
            <input
              type="checkbox" checked={notifyEnabled}
              onChange={async (e) => {
                if (e.target.checked && typeof Notification !== "undefined") {
                  const perm = Notification.permission === "default"
                    ? await Notification.requestPermission()
                    : Notification.permission;
                  setNotifyEnabled(perm === "granted");
                } else {
                  setNotifyEnabled(false);
                }
              }}
            />
            <span>
              <b>Bildirim</b>
              <span style={{ color: "var(--muted)", marginLeft: 6 }}>
                (critical kararlarda)
              </span>
            </span>
          </label>
          {!DEMO_MODE && (
            <>
              <MatchSelector
                value={matchId}
                onSelect={(m) => {
                  setMatchId(m.match_id);
                  setTeamId(m.home_team_external_id);
                  resetTimeline();
                }}
              />
              <label style={{ fontSize: 11.5 }}>Bizim takım external_id:
                <input type="number" value={teamId}
                  onChange={(e) => setTeamId(parseInt(e.target.value) || 0)}
                  style={{ width: "100%", marginTop: 2, padding: 6,
                    background: "var(--panel2)", color: "var(--ink)",
                    border: "1px solid var(--line)", borderRadius: 4 }} />
              </label>
              <label style={{ fontSize: 11.5 }}>Yıldız oyuncu id:
                <input type="number" value={starId}
                  onChange={(e) => setStarId(parseInt(e.target.value) || 0)}
                  style={{ width: "100%", marginTop: 2, padding: 6,
                    background: "var(--panel2)", color: "var(--ink)",
                    border: "1px solid var(--line)", borderRadius: 4 }} />
              </label>
            </>
          )}
        </div>
      </div>
      <div className="rc">
        <h3>Açıklama</h3>
        <div style={{ fontSize: 11.5, color: "var(--muted)", lineHeight: 1.6 }}>
          10 maç-içi engine'in birleşik karar paneli. Üstteki <b>ŞİMDİ ŞUNU YAP</b>
          kutusu, orkestra şefi (context_engine) tarafından çakışan sinyallerden
          tek aksiyona indirgenmiş primary karardır.
        </div>
      </div>
    </>
  );

  if (!DEMO_MODE && isLoading) {
    return frame({
      sub: "GET /admin/matches/{id}/live-decision", right,
      children: <div className="pgdesc">Yükleniyor…</div>,
    });
  }
  if (!DEMO_MODE && error) {
    return frame({
      right,
      children: <div className="pgdesc">Yüklenemedi: {String(error).slice(0, 200)}</div>,
    });
  }

  return frame({
    sub: `Dakika ${minute}' · Skor ${data?.score ?? "—"}`,
    desc: "Orkestra şefi 10 engine'in çakışan sinyallerini tek 'ŞİMDİ şunu yap' kararına indirger. Kartlar her engine'in ham çıktısını gösterir.",
    right,
    children: (
    <>
      <TimelineStrip entries={timeline} currentMinute={minute} />
      <Scoreboard
        minute={minute}
        score={data?.score ?? "0-0"}
        urgency={data?.context?.primary?.urgency ?? 0}
        momentum={data?.momentum?.score ?? 0}
      />
      <PrimaryBanner
        ctx={data?.context}
        onApply={data?.context?.primary ? handleApply : undefined}
        applyState={applyState}
        appliedChoice={appliedChoice}
        onWatchClip={data?.context?.primary ? handleWatchClip : undefined}
      />
      <AiBriefPanel brief={aiBrief} />
      <TrackingOverlayCard
        frame={trackingFrame}
        recent={trackingFrames}
        ourTeamId={trackingTeamId}
        minute={minute}
      />
      <SpaceMapCard data={data?.space_map} />
      {!DEMO_MODE && <LiveTelestrationCard matchId={matchId} live={liveMode} />}
      {!DEMO_MODE && <LiveEventsCard matchId={matchId} live={liveMode} />}
      {clipOpen && clipMeta && (
        <ClipModal
          meta={clipMeta}
          onClose={() => setClipOpen(false)}
        />
      )}

      <div className="st" style={{ marginTop: 8, marginBottom: 8 }}>
        <h2>Engine Çıktıları</h2>
        <span className="ep">7 ham sinyal · context engine bunları birleştirir</span>
      </div>

      {/* dangerouslySetInnerHTML: `>` ve tırnak SSR'da entity'ye çevrilip hydration
          uyuşmazlığı yaratıyordu (style raw-text olduğu için tarayıcı decode etmez). */}
      <style dangerouslySetInnerHTML={{ __html: `
        @media (max-width: 640px) {
          .live-decision-grid { grid-template-columns: 1fr !important; }
          .live-decision-grid > div { min-width: 0 !important; }
          input[type="range"] { height: 32px; }
        }
      ` }} />
      <div className="live-decision-grid" style={{
        display: "grid",
        gridTemplateColumns: "repeat(auto-fit, minmax(310px, 1fr))",
        gap: 12,
      }}>
        <ClosingCard data={data?.closing_strategy} />
        <MomentumCard data={data?.momentum} />
        <SubTimingCard data={data?.sub_timing} />
        <TacticalTriggersCard data={data?.tactical_triggers} />
        <ActiveConceptsCard data={data?.active_concepts} />
        <RiskMonitorCard data={data?.risk_monitor} />
        <StarFeedCard data={data?.star_feed} />
        <FoulPressureCard data={data?.foul_pressure} />
      </div>

      {data?.context?.secondary && data.context.secondary.length > 0 && (
        <>
          <div className="st" style={{ marginTop: 24, marginBottom: 8 }}>
            <h2>İkincil Aksiyonlar</h2>
            <span className="ep">Farklı temalardaki paralel öneriler</span>
          </div>
          {data.context.secondary.map((s, i) => (
            <div key={i} className="rc" style={{
              marginBottom: 10, borderLeft: "3px solid var(--mid)",
            }}>
              <div style={{ display: "flex", gap: 12, alignItems: "center",
                marginBottom: 6 }}>
                <span style={{ fontSize: 10, textTransform: "uppercase",
                  color: "var(--muted)", letterSpacing: 0.6, fontWeight: 700 }}>
                  {s.theme_label}
                </span>
                <span style={{ fontSize: 11, color: "var(--muted)" }}>
                  güven: <b style={{ color: "var(--ink)" }}>{s.confidence_label}</b>
                </span>
              </div>
              <div style={{ fontSize: 13, color: "var(--ink)" }}>{s.headline}</div>
              {s.rationale && (
                <div style={{ fontSize: 11.5, color: "var(--muted)", marginTop: 4 }}>
                  {s.rationale}
                </div>
              )}
            </div>
          ))}
        </>
      )}
      {/*
        Kadro girişi: takip sistemi 22 ANONİM iz görür; kadro girilmezse
        "ne zaman değiştir" ve "kimi çıkar" tabloları sessizce devre dışı kalır
        (docs/CANLI-KADRO-GIRISI.md). DEMO_MODE'da backend yok, gösterilmez.
      */}
      {!DEMO_MODE && (
        <div className="rc" style={{ marginTop: 24 }}>
          {/*
            Hangi tablonun konuştuğu GÖRÜNÜR olsun. Genel tablo kendi verisine
            benzemeyen kulüpte ölçülebilir şekilde kötü (Barcelona, PSG), benzeyen
            kulüpte zaten doğru (Arsenal WFC, Chelsea FCW, Leverkusen) —
            docs/KARNE-KIRACI-ONSELI.md. Panel bunu söylemezse ölçülmüş sınır
            gizlenmiş olur. Sebep kapsaması düşükken kiracı tablosu seyreltilmiştir.
          */}
          {liveData?.kadro && (
            <div style={{ display: "flex", gap: 14, flexWrap: "wrap", fontSize: 12,
                          color: "var(--dim)", marginBottom: 10 }}>
              <span>
                Değişiklik hakkı{" "}
                <b style={{ color: "var(--ink)" }}>
                  {liveData.kadro.kullanilmis_hak ?? 0}/{liveData.kadro.degisiklik_hakki}
                </b>
              </span>
              {liveData.kadro.sahadaki != null && (
                <span>Sahada <b style={{ color: "var(--ink)" }}>{liveData.kadro.sahadaki}</b></span>
              )}
              {liveData.kadro.onsel_kaynagi && (
                <span>
                  &quot;Kim çıkar&quot; önseli:{" "}
                  <b style={{ color: "var(--ink)" }}>{liveData.kadro.onsel_kaynagi}</b>
                  {liveData.kadro.onsel_fit_hamle != null && ` (${liveData.kadro.onsel_fit_hamle} hamleden)`}
                </span>
              )}
              {liveData.kadro.onsel_sebep_kapsamasi && liveData.kadro.onsel_sebep_kapsamasi.cikis > 0 && (
                <span title="Sebebi kaydedilmiş çıkışların payı; düşükse kiracı tablosu sakatlık hamleleriyle seyreltilmiştir">
                  Sebep kapsaması{" "}
                  <b style={{ color: "var(--ink)" }}>
                    %{Math.round(liveData.kadro.onsel_sebep_kapsamasi.kapsama * 100)}
                  </b>
                  {" "}({liveData.kadro.onsel_sebep_kapsamasi.sakatlik} sakatlık,{" "}
                  {liveData.kadro.onsel_sebep_kapsamasi.kirmizi_kart} kırmızı)
                </span>
              )}
            </div>
          )}
          <SquadEntry matchId={matchId} teamId={teamId} minute={minute} />
        </div>
      )}
    </>
    ),
  });
}
