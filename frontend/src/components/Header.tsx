"use client";

import { HealthStatus } from "@/types/job";
import { Clock, Database, FlaskConical, Play, Sparkles } from "lucide-react";

interface HeaderProps {
  health: HealthStatus | null;
  onRunSearch: () => void;
  onSeedDemo: () => void;
  onOpenTestAnalyze: () => void;
  runningSearch: boolean;
  seeding: boolean;
}

export function Header({
  health,
  onRunSearch,
  onSeedDemo,
  onOpenTestAnalyze,
  runningSearch,
  seeding,
}: HeaderProps) {
  return (
    <header className="glass-panel rounded-3xl p-6 flex flex-col xl:flex-row xl:items-center xl:justify-between gap-5">
      <div className="space-y-2.5">
        <div className="flex flex-wrap items-center gap-2">
          <span className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-emerald-500/15 border border-emerald-400/30 text-emerald-300 text-xs font-semibold tracking-wide">
            <Sparkles className="w-3.5 h-3.5" />
            GEMINI 2.5 FLASH • CHROME MV3 BRIDGE
          </span>
          <span className="inline-flex items-center px-2.5 py-1 rounded-full bg-slate-800/80 border border-slate-700 text-slate-300 text-[11px] font-medium">
            DB : {health?.database_mode === "postgresql" ? "PostgreSQL" : "Local JSON"}
          </span>
          <span className="inline-flex items-center px-2.5 py-1 rounded-full bg-slate-800/80 border border-slate-700 text-slate-300 text-[11px] font-medium">
            France Travail : {health?.france_travail_configured ? "Actif" : "Optionnel (ignoré)"}
          </span>
          <span className="inline-flex items-center px-2.5 py-1 rounded-full bg-slate-800/80 border border-slate-700 text-slate-300 text-[11px] font-medium">
            Gmail : {health?.gmail_configured ? "OAuth Actif" : "Mode brouillon"}
          </span>
        </div>

        <h1 className="text-2xl sm:text-3xl font-bold tracking-tight text-white">
          Job Hunter Agent for Divina Luyeye
        </h1>
        <p className="text-sm text-slate-300 max-w-2xl">
          Référence : <strong>CV 2026.pdf.pdf</strong> • Assistante administrative, Office Manager,
          Coordinatrice de projet • Stage, Alternance &amp; Junior (Île-de-France / Télétravail)
        </p>
      </div>

      <div className="flex flex-wrap items-center gap-2.5">
        <div className="glass-subtle rounded-2xl px-3.5 py-2 flex items-center gap-2 text-xs text-slate-200">
          <Clock className="w-4 h-4 text-sky-400" />
          <div>
            <div className="font-semibold text-white">Planifié 2x/j</div>
            <div className="text-slate-400">09:00 &amp; 18:00</div>
          </div>
        </div>

        <button
          onClick={onOpenTestAnalyze}
          className="bg-gradient-to-r from-indigo-500 to-violet-500 hover:brightness-110 transition text-white font-semibold text-xs sm:text-sm px-4 py-2.5 rounded-2xl flex items-center gap-2 shadow-lg shadow-indigo-500/20"
        >
          <FlaskConical className="w-4 h-4" />
          Tester une analyse IA
        </button>

        <button
          onClick={onSeedDemo}
          disabled={seeding}
          className="glass-subtle hover:bg-slate-700/50 transition px-3.5 py-2.5 rounded-2xl text-xs font-semibold text-slate-200 flex items-center gap-2 disabled:opacity-50"
        >
          <Database className="w-4 h-4 text-sky-400" />
          {seeding ? "Chargement..." : "Charger démo"}
        </button>

        <button
          onClick={onRunSearch}
          disabled={runningSearch}
          className="bg-gradient-to-r from-emerald-500 to-teal-400 hover:brightness-110 transition text-slate-950 font-semibold text-xs sm:text-sm px-4 py-2.5 rounded-2xl flex items-center gap-2 shadow-lg shadow-emerald-500/20 disabled:opacity-50"
        >
          <Play className="w-4 h-4 fill-current" />
          {runningSearch
            ? "Exécution..."
            : health?.france_travail_configured
            ? "Collecter France Travail"
            : "Sync & Scorer"}
        </button>
      </div>
    </header>
  );
}
