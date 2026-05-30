import { useState } from "react";
import { api } from "../api";

const MODELS = [
  { value: "tfidf",           label: "TF-IDF",   color: "#3b82f6" },
  { value: "bm25",            label: "BM25",     color: "#10b981" },
  { value: "hybrid_serial",   label: "Serial",   color: "#f59e0b" },
  { value: "hybrid_parallel", label: "Parallel", color: "#ef4444" },
];

function ResultColumn({ model, results, loading, error }) {
  const maxScore = results?.[0]?.score || 1;
  return (
    <div className="flex-1 min-w-0">
      <div className="flex items-center gap-2 mb-3">
        <span className="w-3 h-3 rounded-full flex-shrink-0" style={{ backgroundColor: model.color }} />
        <span className="font-semibold text-sm text-gray-800">{model.label}</span>
      </div>

      {loading && (
        <div className="space-y-2">
          {[1,2,3].map(i => (
            <div key={i} className="animate-pulse bg-gray-100 rounded-lg h-16" />
          ))}
        </div>
      )}

      {error && (
        <div className="bg-red-50 text-red-600 text-xs rounded-lg p-3">{error}</div>
      )}

      {results && !loading && (
        <div className="space-y-2">
          {results.length === 0 && (
            <p className="text-gray-400 text-xs italic">No results</p>
          )}
          {results.slice(0, 5).map(r => (
            <div key={r.doc_id}
              className="bg-white border border-gray-200 rounded-lg p-3 text-xs hover:border-gray-300 transition-colors">
              <div className="flex items-start justify-between gap-2">
                <div className="flex items-start gap-2 flex-1 min-w-0">
                  <span className="flex-shrink-0 w-5 h-5 rounded text-white text-xs font-bold
                                   flex items-center justify-center"
                    style={{ backgroundColor: model.color }}>
                    {r.rank}
                  </span>
                  <div className="min-w-0">
                    <p className="text-gray-800 font-medium leading-snug line-clamp-2">
                      {r.title && r.title !== r.doc_id ? r.title : r.snippet || r.doc_id}
                    </p>
                    <p className="text-gray-400 font-mono mt-0.5">{r.doc_id}</p>
                  </div>
                </div>
                <span className="flex-shrink-0 font-bold text-gray-700 tabular-nums">
                  {r.score.toFixed(3)}
                </span>
              </div>
              {/* Relative score bar */}
              <div className="mt-2 w-full bg-gray-100 rounded-full h-1">
                <div className="h-1 rounded-full"
                  style={{ width: `${(r.score / maxScore) * 100}%`, backgroundColor: model.color }} />
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

export default function CompareView({ dataset, availableModels }) {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState({});
  const [loading, setLoading] = useState({});
  const [errors, setErrors]   = useState({});
  const [ran, setRan] = useState(false);

  const runAll = async () => {
    if (!query.trim()) return;
    setRan(true);
    const modelsToRun = MODELS.filter(m =>
      availableModels.length === 0 || availableModels.includes(m.value)
    );

    modelsToRun.forEach(m => {
      setLoading(prev => ({ ...prev, [m.value]: true }));
      setErrors(prev => ({ ...prev, [m.value]: null }));
    });

    await Promise.all(modelsToRun.map(async m => {
      try {
        const data = await api.search({
          query, dataset, model: m.value, top_k: 5,
          use_query_refinement: false,
        });
        setResults(prev => ({ ...prev, [m.value]: data.results }));
      } catch (e) {
        setErrors(prev => ({ ...prev, [m.value]: e.message }));
        setResults(prev => ({ ...prev, [m.value]: [] }));
      } finally {
        setLoading(prev => ({ ...prev, [m.value]: false }));
      }
    }));
  };

  const visibleModels = MODELS.filter(m =>
    availableModels.length === 0 || availableModels.includes(m.value)
  );

  return (
    <div className="space-y-4">
      {/* Query input */}
      <div className="flex gap-3">
        <input value={query} onChange={e => setQuery(e.target.value)}
          onKeyDown={e => e.key === "Enter" && runAll()}
          placeholder="Enter a query to compare all models side by side..."
          className="flex-1 border-2 border-gray-200 rounded-xl px-4 py-3 text-sm
                     focus:outline-none focus:border-blue-500 transition-all bg-white" />
        <button onClick={runAll} disabled={!query.trim()}
          className="px-6 py-3 bg-blue-600 hover:bg-blue-700 text-white font-semibold
                     rounded-xl transition-colors disabled:opacity-50 text-sm whitespace-nowrap">
          Compare All
        </button>
      </div>

      {!ran && (
        <div className="text-center py-12 text-gray-400">
          <svg className="w-12 h-12 mx-auto mb-3 opacity-30" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5}
              d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z"/>
          </svg>
          <p className="font-medium">Run a query to compare models side by side</p>
        </div>
      )}

      {ran && (
        <div className="flex gap-4 overflow-x-auto pb-2">
          {visibleModels.map(m => (
            <ResultColumn key={m.value} model={m}
              results={results[m.value]}
              loading={loading[m.value]}
              error={errors[m.value]} />
          ))}
        </div>
      )}
    </div>
  );
}
