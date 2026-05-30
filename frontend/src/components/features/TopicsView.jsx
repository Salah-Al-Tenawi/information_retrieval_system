import { useState } from "react";
import { api } from "../../api";

const DATASETS = ["quora", "fever", "demo"];
const TOPIC_COLORS = [
  "bg-blue-100 text-blue-700 border-blue-200",
  "bg-green-100 text-green-700 border-green-200",
  "bg-purple-100 text-purple-700 border-purple-200",
  "bg-orange-100 text-orange-700 border-orange-200",
  "bg-pink-100 text-pink-700 border-pink-200",
];

export default function TopicsView() {
  const [text, setText]           = useState("");
  const [dataset, setDataset]     = useState("quora");
  const [topTopics, setTopTopics] = useState(3);
  const [result, setResult]       = useState(null);
  const [topics, setTopics]       = useState(null);
  const [loading, setLoading]     = useState(false);
  const [loadingTopics, setLoadingTopics] = useState(false);
  const [error, setError]         = useState(null);

  const handleDetect = async (e) => {
    e.preventDefault();
    if (!text.trim()) return;
    setLoading(true);
    setError(null);
    try {
      const data = await api.topicsDetect(text, dataset, topTopics);
      setResult(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleLoadTopics = async () => {
    setLoadingTopics(true);
    setError(null);
    try {
      const data = await api.topicsGet(dataset);
      setTopics(data.topics || []);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoadingTopics(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-lg font-bold text-gray-900">Topic Detection</h2>
        <p className="text-sm text-gray-500 mt-1">
          Latent Dirichlet Allocation (LDA) — detect topics in text and browse corpus topics.
        </p>
      </div>

      {/* Detect topics in text */}
      <form onSubmit={handleDetect} className="bg-white border border-gray-200 rounded-2xl p-5 shadow-sm space-y-4">
        <div>
          <label className="block text-xs font-semibold text-gray-500 uppercase tracking-wide mb-1">
            Text to Analyse
          </label>
          <textarea value={text} onChange={(e) => setText(e.target.value)} rows={3}
            placeholder="Enter a query, document snippet, or any text to detect its topics…"
            className="w-full border border-gray-300 rounded-xl px-4 py-2.5 text-sm focus:outline-none
                       focus:ring-2 focus:ring-blue-500 resize-none"/>
        </div>

        <div className="flex gap-4 items-end flex-wrap">
          <div>
            <label className="block text-xs font-semibold text-gray-500 uppercase tracking-wide mb-1">Dataset</label>
            <select value={dataset} onChange={(e) => setDataset(e.target.value)}
              className="border border-gray-300 rounded-lg px-3 py-1.5 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500">
              {DATASETS.map(d => <option key={d} value={d}>{d}</option>)}
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold text-gray-500 uppercase tracking-wide mb-1">Top Topics</label>
            <select value={topTopics} onChange={(e) => setTopTopics(+e.target.value)}
              className="border border-gray-300 rounded-lg px-3 py-1.5 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500">
              {[1,2,3,5].map(n => <option key={n} value={n}>{n}</option>)}
            </select>
          </div>
          <button type="submit" disabled={loading || !text.trim()}
            className="px-6 py-2 bg-blue-600 text-white rounded-xl text-sm font-semibold hover:bg-blue-700
                       disabled:opacity-50 transition-colors">
            {loading ? "Detecting…" : "Detect Topics"}
          </button>
          <button type="button" onClick={handleLoadTopics} disabled={loadingTopics}
            className="px-4 py-2 border border-gray-300 text-gray-600 rounded-xl text-sm hover:bg-gray-50
                       disabled:opacity-50 transition-colors">
            {loadingTopics ? "Loading…" : `Browse ${dataset} Topics`}
          </button>
        </div>
      </form>

      {error && <div className="bg-red-50 border border-red-200 rounded-xl p-4 text-sm text-red-700">{error}</div>}

      {/* Detection result */}
      {result && (
        <div className="bg-white border border-gray-200 rounded-2xl p-5 shadow-sm">
          <h3 className="text-xs font-bold text-gray-500 uppercase tracking-wide mb-3">
            Detected Topics for your text
          </h3>
          <div className="space-y-3">
            {result.topics?.map((t, i) => (
              <div key={t.id} className={`p-3 rounded-xl border ${TOPIC_COLORS[i % TOPIC_COLORS.length]}`}>
                <div className="flex items-center justify-between mb-2">
                  <span className="text-sm font-bold">Topic {t.id + 1}</span>
                  <span className="text-xs font-mono bg-white bg-opacity-60 px-2 py-0.5 rounded-full">
                    {(t.probability * 100).toFixed(1)}%
                  </span>
                </div>
                <div className="flex flex-wrap gap-1">
                  {t.words?.map(w => (
                    <span key={w} className="px-2 py-0.5 bg-white bg-opacity-70 rounded-md text-xs font-medium">
                      {w}
                    </span>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Corpus topics */}
      {topics && (
        <div className="bg-white border border-gray-200 rounded-2xl p-5 shadow-sm">
          <h3 className="text-xs font-bold text-gray-500 uppercase tracking-wide mb-3">
            All Topics in {dataset} ({topics.length} topics)
          </h3>
          <div className="grid grid-cols-2 gap-3">
            {topics.map((t, i) => (
              <div key={t.id} className={`p-3 rounded-xl border ${TOPIC_COLORS[i % TOPIC_COLORS.length]}`}>
                <div className="text-sm font-bold mb-1.5">Topic {t.id + 1}: {t.label}</div>
                <div className="flex flex-wrap gap-1">
                  {t.words?.slice(0, 6).map(w => (
                    <span key={w} className="px-1.5 py-0.5 bg-white bg-opacity-70 rounded text-xs">{w}</span>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
