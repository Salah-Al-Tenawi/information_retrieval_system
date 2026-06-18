import { useState, useEffect } from "react";
import { api } from "../../api";

const DATASETS = ["quora", "fever", "demo"];
const MODELS   = ["bm25", "tfidf", "hybrid_parallel"];

export default function DistributedView() {
  const [query, setQuery]     = useState("");
  const [dataset, setDataset] = useState("quora");
  const [model, setModel]     = useState("bm25");
  const [topK, setTopK]       = useState(10);
  const [fusion, setFusion]   = useState("rrf");
  const [results, setResults] = useState(null);
  const [shards, setShards]   = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError]     = useState(null);

  useEffect(() => {
    api.distributedShards()
      .then(d => setShards(d.shards || []))
      .catch(() => {});
  }, []);

  const handleSearch = async (e) => {
    e.preventDefault();
    if (!query.trim()) return;
    setLoading(true);
    setError(null);
    try {
      const data = await api.distributedSearch(query, dataset, model, topK, fusion);
      setResults(data);
      api.distributedShards().then(d => setShards(d.shards || [])).catch(() => {});
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-lg font-bold text-gray-900">Distributed IR</h2>
        <p className="text-sm text-gray-500 mt-1">
          Parallel retrieval across multiple shards with result fusion.
        </p>
      </div>

      {/* Shard overview */}
      <div className="bg-white border border-gray-200 rounded-2xl p-4 shadow-sm">
        <h3 className="text-xs font-bold text-gray-500 uppercase tracking-wide mb-3">
          Registered Shards ({shards.length})
        </h3>
        {shards.length === 0 ? (
          <p className="text-sm text-gray-400">No shards registered yet. Default: Retrieval service as shard_0.</p>
        ) : (
          <div className="grid grid-cols-2 gap-2">
            {shards.map((s) => (
              <div key={s.shard_id} className="flex items-center gap-2 p-2.5 bg-blue-50 border border-blue-200 rounded-xl">
                <div className="w-2 h-2 bg-green-500 rounded-full flex-shrink-0"/>
                <div className="min-w-0">
                  <p className="text-xs font-semibold text-blue-800 truncate">{s.name || s.shard_id}</p>
                  <p className="text-xs text-blue-500 truncate">{s.retrieval_url}</p>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Search form */}
      <form onSubmit={handleSearch} className="bg-white border border-gray-200 rounded-2xl p-5 shadow-sm space-y-4">
        <div>
          <label className="block text-xs font-semibold text-gray-500 uppercase tracking-wide mb-1">Query</label>
          <input type="text" value={query} onChange={(e) => setQuery(e.target.value)}
            placeholder="Search across all shards in parallel…"
            className="w-full border border-gray-300 rounded-xl px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"/>
        </div>

        <div className="flex gap-4 flex-wrap items-end">
          <div>
            <label className="block text-xs font-semibold text-gray-500 uppercase tracking-wide mb-1">Dataset</label>
            <select value={dataset} onChange={(e) => setDataset(e.target.value)}
              className="border border-gray-300 rounded-lg px-3 py-1.5 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500">
              {DATASETS.map(d => <option key={d} value={d}>{d}</option>)}
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold text-gray-500 uppercase tracking-wide mb-1">Model</label>
            <select value={model} onChange={(e) => setModel(e.target.value)}
              className="border border-gray-300 rounded-lg px-3 py-1.5 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500">
              {MODELS.map(m => <option key={m} value={m}>{m}</option>)}
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold text-gray-500 uppercase tracking-wide mb-1">Fusion</label>
            <select value={fusion} onChange={(e) => setFusion(e.target.value)}
              className="border border-gray-300 rounded-lg px-3 py-1.5 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500">
              <option value="rrf">RRF</option>
              <option value="score">Score</option>
            </select>
          </div>
          <button type="submit" disabled={loading || !query.trim()}
            className="px-6 py-2 bg-blue-600 text-white rounded-xl text-sm font-semibold hover:bg-blue-700
                       disabled:opacity-50 transition-colors">
            {loading ? "Searching…" : "Distributed Search"}
          </button>
        </div>
      </form>

      {error && <div className="bg-red-50 border border-red-200 rounded-xl p-4 text-sm text-red-700">{error}</div>}

      {results && (
        <div className="bg-white border border-gray-200 rounded-2xl p-5 shadow-sm space-y-4">
          <div className="flex flex-wrap gap-3 text-sm">
            <span className="px-3 py-1 bg-blue-50 text-blue-700 rounded-full border border-blue-200">
              {results.shards_responded}/{results.shards_queried} shards responded
            </span>
            <span className="px-3 py-1 bg-green-50 text-green-700 rounded-full border border-green-200">
              Fusion: {results.fusion?.toUpperCase()}
            </span>
            <span className="px-3 py-1 bg-gray-50 text-gray-600 rounded-full border border-gray-200">
              {results.total} results
            </span>
          </div>

          <div className="divide-y divide-gray-100">
            {results.results?.map((r) => (
              <div key={r.doc_id} className="py-3 flex gap-3">
                <span className="w-6 h-6 bg-gray-100 rounded-full flex items-center justify-center
                                 text-xs font-bold text-gray-500 flex-shrink-0 mt-0.5">{r.rank}</span>
                <div className="min-w-0 flex-1">
                  <div className="flex items-center gap-2">
                    <p className="text-sm font-medium text-gray-900 truncate">{r.title || r.doc_id}</p>
                    {r.shard_id && (
                      <span className="text-xs text-blue-500 bg-blue-50 px-1.5 py-0.5 rounded flex-shrink-0">
                        {r.shard_id}
                      </span>
                    )}
                  </div>
                  {r.snippet && <p className="text-xs text-gray-500 mt-0.5 line-clamp-2">{r.snippet}</p>}
                  <span className="text-xs text-gray-400 font-mono">ID: {r.doc_id}</span>
                  <span className="text-xs text-gray-400 ml-2">score: {r.score?.toFixed(6)}</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
