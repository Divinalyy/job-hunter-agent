"use client";

import { JobListing } from "@/types/job";
import {
  Building2,
  ExternalLink,
  FileSignature,
  MapPin,
  RefreshCw,
  Trash2,
} from "lucide-react";

interface JobCardProps {
  job: JobListing;
  onGenerateDraft: (job: JobListing) => void;
  onReEvaluate: (jobId: string) => void;
  onDismiss: (jobId: string) => void;
  busyJobId: string | null;
}

const SOURCE_BADGES: Record<string, string> = {
  france_travail: "bg-sky-500/15 text-sky-300 border-sky-400/30",
  wttj: "bg-amber-500/15 text-amber-300 border-amber-400/30",
  indeed: "bg-indigo-500/15 text-indigo-300 border-indigo-400/30",
  hellowork: "bg-rose-500/15 text-rose-300 border-rose-400/30",
  meteojob: "bg-teal-500/15 text-teal-300 border-teal-400/30",
};

export function JobCard({
  job,
  onGenerateDraft,
  onReEvaluate,
  onDismiss,
  busyJobId,
}: JobCardProps) {
  const score = job.evaluation?.score ?? 0;
  const scoreTone =
    score >= 8
      ? "from-emerald-400 to-teal-300 text-slate-950"
      : score >= 6
      ? "from-amber-400 to-orange-300 text-slate-950"
      : "from-slate-600 to-slate-500 text-white";

  const isBusy = busyJobId === job.job_id;

  return (
    <article className="glass-panel rounded-2xl p-5 flex flex-col justify-between gap-4 hover:border-emerald-400/40 transition">
      <div className="space-y-3">
        <div className="flex items-start justify-between gap-3">
          <div className="space-y-1.5 min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <span
                className={`text-[11px] font-semibold px-2.5 py-0.5 rounded-full border uppercase tracking-wide ${
                  SOURCE_BADGES[job.source] || "bg-slate-700 text-slate-200"
                }`}
              >
                {job.source.replace("_", " ")}
              </span>
              {job.contract_type && (
                <span className="text-[11px] px-2.5 py-0.5 rounded-full bg-slate-800/80 border border-slate-700 text-slate-300">
                  {job.contract_type}
                </span>
              )}
              {job.status === "applied" && (
                <span className="text-[11px] px-2.5 py-0.5 rounded-full bg-emerald-500/20 border border-emerald-400/40 text-emerald-300 font-semibold">
                  Envoyée Gmail ✓
                </span>
              )}
              {job.status === "pending_approval" && (
                <span className="text-[11px] px-2.5 py-0.5 rounded-full bg-amber-500/20 border border-amber-400/40 text-amber-300 font-semibold">
                  Brouillon prêt
                </span>
              )}
            </div>

            <h3 className="text-lg font-semibold text-white leading-snug">
              {job.title}
            </h3>

            <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-slate-300">
              <span className="inline-flex items-center gap-1.5">
                <Building2 className="w-3.5 h-3.5 text-slate-400" />
                {job.company}
              </span>
              <span className="inline-flex items-center gap-1.5">
                <MapPin className="w-3.5 h-3.5 text-slate-400" />
                {job.location}
              </span>
            </div>
          </div>

          <div className="shrink-0 text-center">
            <div
              className={`w-14 h-14 rounded-2xl bg-gradient-to-br ${scoreTone} flex flex-col items-center justify-center shadow-lg`}
            >
              <span className="text-xl font-extrabold leading-none">
                {score || "—"}
              </span>
              <span className="text-[10px] font-semibold opacity-80">/ 10</span>
            </div>
            <div className="text-[10px] text-slate-400 mt-1">
              {job.evaluation?.scored_by === "gemini-3.8-flash"
                ? "Gemini 2.5"
                : "Local"}
            </div>
          </div>
        </div>

        {job.evaluation && (
          <div className="glass-subtle rounded-xl p-3 space-y-2 text-xs">
            <p className="text-slate-200 leading-relaxed">{job.evaluation.summary}</p>
            <div className="flex flex-wrap gap-1.5">
              {job.evaluation.matching_strengths.slice(0, 3).map((item, idx) => (
                <span
                  key={idx}
                  className="px-2 py-0.5 rounded-md bg-emerald-500/10 border border-emerald-400/20 text-emerald-200 text-[11px]"
                >
                  + {item}
                </span>
              ))}
              {job.evaluation.gaps_or_risks.slice(0, 2).map((item, idx) => (
                <span
                  key={idx}
                  className="px-2 py-0.5 rounded-md bg-amber-500/10 border border-amber-400/20 text-amber-200 text-[11px]"
                >
                  ! {item}
                </span>
              ))}
            </div>
          </div>
        )}
      </div>

      <div className="flex flex-wrap items-center justify-between gap-2 pt-2 border-t border-slate-800/80">
        <div className="flex items-center gap-2">
          <a
            href={job.url}
            target="_blank"
            rel="noreferrer"
            className="glass-subtle hover:bg-slate-700/60 px-3 py-1.5 rounded-xl text-xs text-slate-200 inline-flex items-center gap-1.5"
          >
            Voir l&apos;offre <ExternalLink className="w-3.5 h-3.5" />
          </a>

          <button
            onClick={() => onReEvaluate(job.job_id)}
            disabled={isBusy}
            className="glass-subtle hover:bg-slate-700/60 p-1.5 rounded-xl text-slate-300 disabled:opacity-50"
            title="Ré-évaluer avec Gemini"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${isBusy ? "animate-spin" : ""}`} />
          </button>

          <button
            onClick={() => onDismiss(job.job_id)}
            disabled={isBusy}
            className="glass-subtle hover:bg-rose-500/20 p-1.5 rounded-xl text-slate-400 hover:text-rose-300 disabled:opacity-50"
            title="Ignorer cette offre"
          >
            <Trash2 className="w-3.5 h-3.5" />
          </button>
        </div>

        <button
          onClick={() => onGenerateDraft(job)}
          disabled={isBusy}
          className="bg-gradient-to-r from-indigo-500 to-sky-500 hover:brightness-110 text-white text-xs font-semibold px-4 py-2 rounded-xl inline-flex items-center gap-1.5 shadow-md shadow-indigo-500/20 disabled:opacity-50"
        >
          <FileSignature className="w-3.5 h-3.5" />
          {job.draft ? "Revoir & Envoyer Gmail" : "Préparer candidature"}
        </button>
      </div>
    </article>
  );
}
