import { useState } from "react";
import { api } from "../../api";

const DATASETS = ["quora", "fever", "demo"];

export default function RagView() {
  const [query, setQuery]     = useState("");
  const [dataset, setDataset] = useState("quora");
  const [model, setModel]     = useState("bm25");
  const [topK, setTopK]       = useState(5);
  const [result, setResult]   = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError]     = useState(null);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!query.trim()) return;
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const data = await api.ragQuery(query, dataset, model, topK);
      setResult(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-lg font-bold text-gray-900">Retrieval-Augmented Generation</h2>
        <p className="text-sm text-gray-500 mt-1">
          Ask a question — the system retrieves relevant documents and generates a direct answer.
        </p>
      </div>

      {/* Form */}
      <form onSubmit={handleSubmit} className="bg-white border border-gray-200 rounded-2xl p-5 shadow-sm space-y-4">
        <div>
          <label className="block text-xs font-semibold text-gray-500 uppercase tracking-wide mb-1">Question</label>
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="e.g. What causes climate change?"
            className="w-full border border-gray-300 rounded-xl px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
        </div>

        <div className="flex gap-4 flex-wrap">
          <div>
            <label className="block text-xs font-semibold text-gray-500 uppercase tracking-wide mb-1">Dataset</label>
            <select value={dataset} onChange={(e) => setDataset(e.target.value)}
              className="border border-gray-300 rounded-lg px-3 py-1.5 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500">
              {DATASETS.map(d => <option key={d} value={d}>{d}</option>)}
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold text-gray-500 uppercase tracking-wide mb-1">Retrieval Model</label>
            <select value={model} onChange={(e) => setModel(e.target.value)}
              className="border border-gray-300 rounded-lg px-3 py-1.5 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500">
              <option value="bm25">BM25</option>
              <option value="tfidf">TF-IDF</option>
              <option value="bert">BERT</option>
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold text-gray-500 uppercase tracking-wide mb-1">Top-K Sources</label>
            <select value={topK} onChange={(e) => setTopK(+e.target.value)}
              className="border border-gray-300 rounded-lg px-3 py-1.5 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500">
              {[3,5,7,10].map(k => <option key={k} value={k}>{k}</option>)}
            </select>
          </div>
        </div>

        <button type="submit" disabled={loading || !query.trim()}
          className="px-6 py-2.5 bg-blue-600 text-white rounded-xl text-sm font-semibold hover:bg-blue-700
                     disabled:opacity-50 disabled:cursor-not-allowed transition-colors">
          {loading ? "Generating answer…" : "Ask"}
        </button>
      </form>

      {/* Error */}
      {error && (
        <div className="bg-red-50 border border-red-200 rounded-xl p-4 text-sm text-red-700">{error}</div>
      )}

      {/* Result */}
      {result && (
        <div className="space-y-4">
          {/* Generated answer */}
          <div className="bg-gradient-to-br from-blue-50 to-indigo-50 border border-blue-200 rounded-2xl p-5">
            <div className="flex items-center gap-2 mb-3">
              <div className="w-7 h-7 bg-blue-600 rounded-lg flex items-center justify-center">
                <svg className="w-4 h-4 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                    d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z"/>
                </svg>
              </div>
              <span className="text-sm font-bold text-blue-800">Generated Answer</span>
              <span className="ml-auto text-xs text-blue-500 bg-blue-100 px-2 py-0.5 rounded-full">
                via {result.method}
              </span>
            </div>
            <p className="text-gray-800 text-sm leading-relaxed">{result.answer}</p>
          </div>

          {/* Sources */}
          {result.sources?.length > 0 && (
            <div className="bg-white border border-gray-200 rounded-2xl p-5 shadow-sm">
              <h3 className="text-xs font-bold text-gray-500 uppercase tracking-wide mb-3">
                Sources ({result.num_sources})
              </h3>
              <div className="space-y-3">
                {result.sources.map((src, i) => (
                  <div key={src.doc_id} className="flex gap-3 p-3 bg-gray-50 rounded-xl">
                    <span className="w-6 h-6 bg-gray-200 rounded-full flex items-center justify-center
                                     text-xs font-bold text-gray-600 flex-shrink-0 mt-0.5">{i+1}</span>
                    <div className="min-w-0">
                      <p className="text-sm font-medium text-gray-900 truncate">
                        {src.title || src.doc_id}
                      </p>
                      {src.snippet && (
                        <p className="text-xs text-gray-500 mt-0.5 line-clamp-2">{src.snippet}</p>
                      )}
                      <span className="text-xs text-gray-400">score: {src.score?.toFixed(4)}</span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
