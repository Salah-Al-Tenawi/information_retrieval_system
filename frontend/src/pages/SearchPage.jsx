import { useState } from "react";
import SearchBar from "../components/SearchBar";
import SettingsPanel from "../components/SettingsPanel";
import ResultsView from "../components/ResultsView";
import { api } from "../api";

const DEFAULT_SETTINGS = {
  dataset: "robust04",
  model: "tfidf",
  topK: 10,
  bm25_k1: 1.5,
  bm25_b: 0.75,
  useRefinement: false,
  spellCorrect: true,
  expandSynonyms: false,
};

export default function SearchPage() {
  const [settings, setSettings] = useState(DEFAULT_SETTINGS);
  const [results, setResults] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const handleSearch = async (query) => {
    setLoading(true);
    setError(null);
    try {
      const data = await api.search({
        query,
        dataset: settings.dataset,
        model: settings.model,
        top_k: settings.topK,
        bm25_k1: settings.bm25_k1,
        bm25_b: settings.bm25_b,
        use_query_refinement: settings.useRefinement,
        correct_spelling: settings.spellCorrect,
        expand_synonyms: settings.expandSynonyms,
      });
      setResults(data);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex gap-6 h-full">
      {/* Sidebar */}
      <aside className="w-64 flex-shrink-0">
        <div className="bg-white border border-gray-200 rounded-2xl p-5 sticky top-6 shadow-sm">
          <h2 className="text-sm font-bold text-gray-800 mb-4 flex items-center gap-2">
            <svg className="w-4 h-4 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                d="M12 6V4m0 2a2 2 0 100 4m0-4a2 2 0 110 4m-6 8a2 2 0 100-4m0 4a2 2 0 110-4m0 4v2m0-6V4m6 6v10m6-2a2 2 0 100-4m0 4a2 2 0 110-4m0 4v2m0-6V4" />
            </svg>
            Settings
          </h2>
          <SettingsPanel settings={settings} onChange={setSettings} />
        </div>
      </aside>

      {/* Main */}
      <main className="flex-1 min-w-0 space-y-5">
        <SearchBar onSearch={handleSearch} loading={loading} />
        <ResultsView data={results} loading={loading} error={error} />
      </main>
    </div>
  );
}
