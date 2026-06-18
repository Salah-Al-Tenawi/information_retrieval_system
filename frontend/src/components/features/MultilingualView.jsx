import { useState, useEffect } from "react";
import { api } from "../../api";

const DATASETS     = ["quora", "fever", "demo"];
const LANG_LABELS  = { en:"English", ar:"Arabic", fr:"French", de:"German", es:"Spanish",
                       zh:"Chinese", ja:"Japanese", ko:"Korean", ru:"Russian", it:"Italian",
                       pt:"Portuguese", tr:"Turkish" };

export default function MultilingualView() {
  const [query, setQuery]     = useState("");
  const [dataset, setDataset] = useState("quora");
  const [topK, setTopK]       = useState(10);
  const [results, setResults] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError]     = useState(null);
  const [langs, setLangs]     = useState(null);

  useEffect(() => {
    api.multilingualLanguages().then(setLangs).catch(() => {});
  }, []);

  const handleSearch = async (e) => {
    e.preventDefault();
    if (!query.trim()) return;
    setLoading(true);
    setError(null);
    try {
      const data = await api.multilingualSearch(query, dataset, topK);
      setResults(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const langLabel = (code) => LANG_LABELS[code] || code?.toUpperCase() || "Unknown";

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-lg font-bold text-gray-900">Multilingual Retrieval</h2>
        <p className="text-sm text-gray-500 mt-1">
          Search in any language — uses multilingual sentence embeddings (50+ languages).
        </p>
      </div>

      {/* Supported languages chip list */}
      {langs && (
        <div className="flex flex-wrap gap-1.5">
          {["en","ar","fr","de","es","zh","ja","ko","ru","it","pt","tr"].map(code => (
            <span key={code}
              className="px-2.5 py-0.5 bg-blue-50 text-blue-700 border border-blue-200 rounded-full text-xs font-medium">
              {langLabel(code)}
            </span>
          ))}
          <span className="px-2.5 py-0.5 bg-gray-100 text-gray-500 rounded-full text-xs">+38 more</span>
        </div>
      )}

      <form onSubmit={handleSearch} className="bg-white border border-gray-200 rounded-2xl p-5 shadow-sm space-y-4">
        <div>
          <label className="block text-xs font-semibold text-gray-500 uppercase tracking-wide mb-1">
            Query (any language)
          </label>
          <input type="text" value={query} onChange={(e) => setQuery(e.target.value)}
            placeholder="Search in English, Arabic, French… ما هو تغير المناخ؟"
            className="w-full border border-gray-300 rounded-xl px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"/>
        </div>

        <div className="flex gap-4 items-end">
          <div>
            <label className="block text-xs font-semibold text-gray-500 uppercase tracking-wide mb-1">Dataset</label>
            <select value={dataset} onChange={(e) => setDataset(e.target.value)}
              className="border border-gray-300 rounded-lg px-3 py-1.5 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500">
              {DATASETS.map(d => <option key={d} value={d}>{d}</option>)}
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold text-gray-500 uppercase tracking-wide mb-1">Top-K</label>
            <select value={topK} onChange={(e) => setTopK(+e.target.value)}
              className="border border-gray-300 rounded-lg px-3 py-1.5 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500">
              {[5,10,20].map(k => <option key={k} value={k}>{k}</option>)}
            </select>
          </div>
          <button type="submit" disabled={loading || !query.trim()}
            className="px-6 py-2 bg-blue-600 text-white rounded-xl text-sm font-semibold hover:bg-blue-700
                       disabled:opacity-50 disabled:cursor-not-allowed transition-colors">
            {loading ? "Searching…" : "Search"}
          </button>
        </div>
      </form>

      {error && <div className="bg-red-50 border border-red-200 rounded-xl p-4 text-sm text-red-700">{error}</div>}

      {results && (
        <div className="bg-white border border-gray-200 rounded-2xl p-5 shadow-sm space-y-4">
          <div className="flex items-center gap-3">
            <span className="text-sm font-semibold text-gray-700">
              Detected Language:
            </span>
            <span className="px-3 py-1 bg-blue-100 text-blue-700 rounded-full text-sm font-bold">
              {langLabel(results.detected_language)} ({results.detected_language})
            </span>
            <span className="ml-auto text-xs text-gray-400">{results.results?.length} results</span>
          </div>

          <div className="divide-y divide-gray-100">
            {results.results?.map((r) => (
              <div key={r.doc_id} className="py-3 flex gap-3">
                <span className="w-6 h-6 bg-gray-100 rounded-full flex items-center justify-center
                                 text-xs font-bold text-gray-500 flex-shrink-0 mt-0.5">{r.rank}</span>
                <div className="min-w-0 flex-1">
                  <p className="text-sm font-medium text-gray-900 truncate">{r.title || r.doc_id}</p>
                  {r.snippet && <p className="text-xs text-gray-500 mt-0.5 line-clamp-2">{r.snippet}</p>}
                  <span className="text-xs text-gray-400 font-mono">ID: {r.doc_id}</span>
                  <span className="text-xs text-gray-400 ml-2">similarity: {r.score?.toFixed(4)}</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
