const MODEL_BADGE = {
  tfidf:           "bg-blue-100 text-blue-600",
  bm25:            "bg-green-100 text-green-600",
  bert:            "bg-purple-100 text-purple-600",
  word2vec:        "bg-yellow-100 text-yellow-700",
  hybrid_serial:   "bg-orange-100 text-orange-600",
  hybrid_parallel: "bg-red-100 text-red-600",
};

function timeAgo(ts) {
  const s = Math.floor((Date.now() - ts) / 1000);
  if (s < 60) return "just now";
  if (s < 3600) return `${Math.floor(s / 60)}m ago`;
  return `${Math.floor(s / 3600)}h ago`;
}

export default function QueryHistory({ history, onSelect, onClear }) {
  if (!history.length) return null;

  return (
    <div>
      <div className="flex items-center justify-between mb-2">
        <label className="text-xs font-semibold text-gray-500 uppercase tracking-wide">
          Recent Searches
        </label>
        <button onClick={onClear}
          className="text-xs text-gray-400 hover:text-red-500 transition-colors">
          Clear
        </button>
      </div>
      <div className="space-y-1">
        {history.map((h, i) => (
          <button key={i} onClick={() => onSelect(h)}
            className="w-full text-left px-3 py-2 rounded-lg hover:bg-blue-50
                       border border-transparent hover:border-blue-200 transition-all group">
            <div className="flex items-center justify-between gap-2">
              <p className="text-sm text-gray-700 truncate font-medium group-hover:text-blue-700">
                {h.query}
              </p>
              <span className="text-xs text-gray-400 flex-shrink-0">{timeAgo(h.ts)}</span>
            </div>
            <div className="flex items-center gap-1.5 mt-0.5">
              <span className={`text-xs px-1.5 py-0.5 rounded font-medium ${MODEL_BADGE[h.model] || "bg-gray-100 text-gray-500"}`}>
                {h.model}
              </span>
              <span className="text-xs text-gray-400">{h.dataset}</span>
            </div>
          </button>
        ))}
      </div>
    </div>
  );
}
