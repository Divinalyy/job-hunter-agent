"use client";

import { JobListing, SourceStatusInfo } from "@/types/job";
import { Award, CheckCircle2, MailCheck, Radio } from "lucide-react";

interface StatsRowProps {
  jobs: JobListing[];
  sources: Record<string, SourceStatusInfo>;
  franceTravailConfigured: boolean;
}

const SOURCE_LABELS: Record<string, string> = {
  wttj: "WTTJ (MV3)",
  indeed: "Indeed (MV3)",
  hellowork: "HelloWork (MV3)",
  meteojob: "Meteojob (MV3)",
  france_travail: "France Travail (Opt.)",
};

export function StatsRow({
  jobs,
  sources,
  franceTravailConfigured,
}: StatsRowProps) {
  const scoredJobs = jobs.filter((j) => j.evaluation);
  const avgScore = scoredJobs.length
    ? (
        scoredJobs.reduce((acc, j) => acc + (j.evaluation?.score || 0), 0) /
        scoredJobs.length
      ).toFixed(1)
    : "—";
  const highFit = jobs.filter((j) => (j.evaluation?.score || 0) >= 8).length;
  const pendingApproval = jobs.filter(
    (j) => j.status === "pending_approval" || j.status === "draft_ready"
  ).length;
  const appliedCount = jobs.filter((j) => j.status === "applied").length;

  return (
    <section className="space-y-4">
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="glass-panel rounded-2xl p-4">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>Offres collectées</span>
            <Radio className="w-4 h-4 text-sky-400" />
          </div>
          <div className="mt-2 text-2xl font-bold text-white">{jobs.length}</div>
          <div className="text-xs text-slate-400 mt-1">
            4 sources Chrome MV3 {franceTravailConfigured ? "+ France Travail" : "(FT optionnel)"}
          </div>
        </div>

        <div className="glass-panel rounded-2xl p-4">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>Score moyen Gemini</span>
            <Award className="w-4 h-4 text-emerald-400" />
          </div>
          <div className="mt-2 text-2xl font-bold text-emerald-300">
            {avgScore} <span className="text-sm text-slate-400 font-normal">/ 10</span>
          </div>
          <div className="text-xs text-slate-400 mt-1">
            {highFit} offres haute pertinence (≥ 8)
          </div>
        </div>

        <div className="glass-panel rounded-2xl p-4">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>Brouillons / À valider</span>
            <CheckCircle2 className="w-4 h-4 text-amber-400" />
          </div>
          <div className="mt-2 text-2xl font-bold text-amber-300">
            {pendingApproval}
          </div>
          <div className="text-xs text-slate-400 mt-1">Validation humaine requise</div>
        </div>

        <div className="glass-panel rounded-2xl p-4">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>Envoyées via Gmail</span>
            <MailCheck className="w-4 h-4 text-indigo-400" />
          </div>
          <div className="mt-2 text-2xl font-bold text-indigo-300">{appliedCount}</div>
          <div className="text-xs text-slate-400 mt-1">Traçabilité complète</div>
        </div>
      </div>

      <div className="glass-panel rounded-2xl p-3.5 grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-2.5">
        {Object.entries(SOURCE_LABELS).map(([key, label]) => {
          const info = sources[key];
          const ok = info?.status === "ok";
          const isOptionalDisabled =
            key === "france_travail" && !franceTravailConfigured;
          return (
            <div
              key={key}
              className="glass-subtle rounded-xl px-3 py-2 flex items-center justify-between gap-2"
            >
              <div className="min-w-0">
                <div className="text-xs font-semibold text-white truncate">{label}</div>
                <div className="text-[11px] text-slate-400">
                  {isOptionalDisabled
                    ? "Ignoré (optionnel)"
                    : `${info?.last_count ?? 0} offres`}
                </div>
              </div>
              <span
                className={`w-2.5 h-2.5 rounded-full shrink-0 ${
                  ok
                    ? "bg-emerald-400 shadow-[0_0_10px_#34d399]"
                    : isOptionalDisabled
                    ? "bg-slate-600"
                    : info?.status === "error"
                    ? "bg-rose-400"
                    : "bg-slate-500"
                }`}
                title={info?.error || info?.status || "idle"}
              />
            </div>
          );
        })}
      </div>
    </section>
  );
}
