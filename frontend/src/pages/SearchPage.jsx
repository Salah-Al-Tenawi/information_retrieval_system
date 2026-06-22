import { useState, useRef } from "react";
import SearchBar from "../components/SearchBar";
import SettingsPanel from "../components/SettingsPanel";
import ResultsView from "../components/ResultsView";
import QueryHistory from "../components/QueryHistory";
import CompareView from "../components/CompareView";
import { useQueryHistory } from "../hooks/useQueryHistory";
import { api } from "../api";

const DEFAULT_SETTINGS = {
  dataset: "demo",
  model: "tfidf",
  topK: 10,
  bm25_k1: 1.5,
  bm25_b: 0.75,
  fusion: "rrf",                 // hybrid_parallel: "rrf" | "linear"
  fusionWeights: [1, 1, 1, 1],   // linear weights: [tfidf, bm25, bert, word2vec]
  useRefinement: false,
  spellCorrect: true,
  expandSynonyms: false,
  useLTR: false,
};

const TABS = [
  { id: "search",  label: "Search" },
  { id: "compare", label: "Compare Models" },
];

export default function SearchPage() {
  const [settings, setSettings]       = useState(DEFAULT_SETTINGS);
  const [results, setResults]         = useState(null);
  const [loading, setLoading]         = useState(false);
  const [error, setError]             = useState(null);
  const [latency, setLatency]         = useState(null);
  const [tab, setTab]                 = useState("search");
  const [availableModels, setAvailableModels] = useState([]);
  const { history, push, clear }      = useQueryHistory();
  const searchBarRef                  = useRef();

  const handleSearch = async (query) => {
    setLoading(true);
    setError(null);
    setLatency(null);
    const t0 = performance.now();
    try {
      const data = await api.search({
        query,
        dataset:              settings.dataset,
        model:                settings.model,
        top_k:                settings.topK,
        bm25_k1:              settings.bm25_k1,
        bm25_b:               settings.bm25_b,
        fusion:               settings.fusion,
        fusion_weights:       settings.fusion === "linear" ? settings.fusionWeights : null,
        use_query_refinement: settings.useRefinement,
        correct_spelling:     settings.spellCorrect,
        expand_synonyms:      settings.expandSynonyms,
      });
      let finalData = data;

      // Optional: LTR re-ranking
      if (settings.useLTR && data.results?.length > 0) {
        try {
          const ltrData = await api.ltrRank(query, settings.dataset, data.results);
          if (ltrData.ltr_applied) finalData = { ...data, results: ltrData.results };
        } catch { /* silently skip if no model trained */ }
      }

      setResults(finalData);
      setLatency(Math.round(performance.now() - t0));
      push(query, settings.dataset, settings.model);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  const handleHistorySelect = (entry) => {
    setSettings(prev => ({ ...prev, dataset: entry.dataset, model: entry.model }));
    handleSearch(entry.query);
  };

  return (
    <div className="flex gap-6">
      {/* ── Sidebar ─────────────────────────────────────── */}
      <aside className="w-64 flex-shrink-0 space-y-4">
        <div className="bg-white border border-gray-200 rounded-2xl p-5 shadow-sm">
          <h2 className="text-xs font-bold text-gray-700 uppercase tracking-wider mb-4 flex items-center gap-2">
            <svg className="w-3.5 h-3.5 text-blue-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                d="M12 6V4m0 2a2 2 0 100 4m0-4a2 2 0 110 4m-6 8a2 2 0 100-4m0 4a2 2 0 110-4m0 4v2m0-6V4m6 6v10m6-2a2 2 0 100-4m0 4a2 2 0 110-4m0 4v2m0-6V4"/>
            </svg>
            Settings
          </h2>
          <SettingsPanel
            settings={settings}
            onChange={setSettings}
            onModelsLoaded={setAvailableModels}
          />
        </div>

        {/* Query History */}
        {history.length > 0 && (
          <div className="bg-white border border-gray-200 rounded-2xl p-4 shadow-sm">
            <QueryHistory
              history={history}
              onSelect={handleHistorySelect}
              onClear={clear}
            />
          </div>
        )}
      </aside>

      {/* ── Main ────────────────────────────────────────── */}
      <main className="flex-1 min-w-0 space-y-4">
        {/* Tabs */}
        <div className="flex items-center gap-1 border-b border-gray-200 pb-0">
          {TABS.map(t => (
            <button key={t.id} onClick={() => setTab(t.id)}
              className={`px-4 py-2.5 text-sm font-semibold rounded-t-lg transition-colors border-b-2 -mb-px
                ${tab === t.id
                  ? "border-blue-600 text-blue-600 bg-white"
                  : "border-transparent text-gray-500 hover:text-gray-700 hover:bg-gray-50"}`}>
              {t.label}
            </button>
          ))}
        </div>

        {/* Search tab */}
        {tab === "search" && (
          <>
            <div className="flex items-center gap-3">
              <div className="flex-1">
                <SearchBar onSearch={handleSearch} loading={loading} />
              </div>
            </div>

            {/* Latency badge */}
            {latency !== null && !loading && (
              <div className="flex items-center gap-2">
                <span className="inline-flex items-center gap-1.5 px-2.5 py-1 bg-green-50
                                 border border-green-200 rounded-full text-xs font-medium text-green-700">
                  <svg className="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                      d="M13 10V3L4 14h7v7l9-11h-7z"/>
                  </svg>
                  {latency} ms
                </span>
                {results && (
                  <span className="text-xs text-gray-400">
                    {results.results?.length || 0} results returned
                  </span>
                )}
              </div>
            )}

            <ResultsView data={results} loading={loading} error={error} />
          </>
        )}

        {/* Compare tab */}
        {tab === "compare" && (
          <CompareView
            dataset={settings.dataset}
            availableModels={availableModels}
          />
        )}
      </main>
    </div>
  );
}
