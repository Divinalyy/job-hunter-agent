"use client";

import { Search } from "lucide-react";

interface SourceFilterBarProps {
  source: string;
  setSource: (value: string) => void;
  contract: string;
  setContract: (value: string) => void;
  minScore: number;
  setMinScore: (value: number) => void;
  search: string;
  setSearch: (value: string) => void;
}

export function SourceFilterBar({
  source,
  setSource,
  contract,
  setContract,
  minScore,
  setMinScore,
  search,
  setSearch,
}: SourceFilterBarProps) {
  return (
    <div className="glass-panel rounded-2xl p-4 flex flex-col md:flex-row gap-3 items-stretch md:items-center">
      <div className="relative flex-1">
        <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
        <input
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Rechercher poste, entreprise, Montgeron, TVA, Office Manager..."
          className="w-full bg-slate-900/70 border border-slate-700/70 rounded-xl pl-10 pr-4 py-2 text-sm text-white placeholder:text-slate-400 focus:outline-none focus:border-emerald-400/60"
        />
      </div>

      <select
        value={source}
        onChange={(e) => setSource(e.target.value)}
        className="bg-slate-900/70 border border-slate-700/70 rounded-xl px-3 py-2 text-sm text-slate-200 focus:outline-none"
      >
        <option value="all">Toutes sources (5)</option>
        <option value="france_travail">France Travail API</option>
        <option value="wttj">Welcome to the Jungle</option>
        <option value="indeed">Indeed France</option>
        <option value="hellowork">HelloWork</option>
        <option value="meteojob">Meteojob</option>
      </select>

      <select
        value={contract}
        onChange={(e) => setContract(e.target.value)}
        className="bg-slate-900/70 border border-slate-700/70 rounded-xl px-3 py-2 text-sm text-slate-200 focus:outline-none"
      >
        <option value="all">Tous contrats</option>
        <option value="alternance">Alternance</option>
        <option value="stage">Stage</option>
        <option value="junior">Junior / CDI / CDD</option>
      </select>

      <select
        value={minScore}
        onChange={(e) => setMinScore(Number(e.target.value))}
        className="bg-slate-900/70 border border-slate-700/70 rounded-xl px-3 py-2 text-sm text-slate-200 focus:outline-none"
      >
        <option value={1}>Score ≥ 1/10</option>
        <option value={6}>Score ≥ 6/10</option>
        <option value={7}>Score ≥ 7/10</option>
        <option value={8}>Top Fit (≥ 8/10)</option>
      </select>
    </div>
  );
}
