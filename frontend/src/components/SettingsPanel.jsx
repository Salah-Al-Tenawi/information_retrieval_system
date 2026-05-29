const DATASETS = ["robust04", "trec-news"];

const MODELS = [
  { value: "tfidf",            label: "TF-IDF (VSM)",           color: "blue" },
  { value: "bm25",             label: "BM25",                   color: "green" },
  { value: "bert",             label: "BERT (Dense)",           color: "purple" },
  { value: "word2vec",         label: "Word2Vec",               color: "yellow" },
  { value: "hybrid_serial",    label: "Hybrid — Serial",        color: "orange" },
  { value: "hybrid_parallel",  label: "Hybrid — Parallel (RRF)", color: "red" },
];

const colorMap = {
  blue:   "border-blue-500 bg-blue-50 text-blue-700",
  green:  "border-green-500 bg-green-50 text-green-700",
  purple: "border-purple-500 bg-purple-50 text-purple-700",
  yellow: "border-yellow-500 bg-yellow-50 text-yellow-700",
  orange: "border-orange-500 bg-orange-50 text-orange-700",
  red:    "border-red-500 bg-red-50 text-red-700",
};

export default function SettingsPanel({ settings, onChange }) {
  const set = (key, val) => onChange({ ...settings, [key]: val });

  return (
    <div className="space-y-6">
      {/* Dataset */}
      <div>
        <label className="block text-xs font-semibold text-gray-500 uppercase tracking-wide mb-2">
          Dataset
        </label>
        <div className="grid grid-cols-2 gap-2">
          {DATASETS.map((d) => (
            <button key={d} onClick={() => set("dataset", d)}
              className={`py-2 px-3 rounded-lg border-2 text-sm font-medium transition-all
                ${settings.dataset === d
                  ? "border-blue-500 bg-blue-50 text-blue-700"
                  : "border-gray-200 bg-white text-gray-600 hover:border-gray-300"}`}>
              {d}
            </button>
          ))}
        </div>
      </div>

      {/* Model */}
      <div>
        <label className="block text-xs font-semibold text-gray-500 uppercase tracking-wide mb-2">
          Retrieval Model
        </label>
        <div className="space-y-2">
          {MODELS.map((m) => (
            <button key={m.value} onClick={() => set("model", m.value)}
              className={`w-full py-2 px-3 rounded-lg border-2 text-sm font-medium transition-all text-left
                ${settings.model === m.value
                  ? colorMap[m.color]
                  : "border-gray-200 bg-white text-gray-600 hover:border-gray-300"}`}>
              {m.label}
            </button>
          ))}
        </div>
      </div>

      {/* Top-K */}
      <div>
        <label className="block text-xs font-semibold text-gray-500 uppercase tracking-wide mb-2">
          Results (top-k): <span className="text-blue-600">{settings.topK}</span>
        </label>
        <input type="range" min="5" max="50" step="5"
          value={settings.topK} onChange={(e) => set("topK", +e.target.value)}
          className="w-full accent-blue-600" />
        <div className="flex justify-between text-xs text-gray-400 mt-1">
          <span>5</span><span>50</span>
        </div>
      </div>

      {/* BM25 params */}
      {settings.model === "bm25" && (
        <div className="p-3 bg-green-50 rounded-lg border border-green-200 space-y-3">
          <p className="text-xs font-semibold text-green-700 uppercase tracking-wide">BM25 Parameters</p>
          <div>
            <label className="block text-xs text-green-600 mb-1">
              k1 (term freq. saturation): <strong>{settings.bm25_k1}</strong>
            </label>
            <input type="range" min="0.5" max="3.0" step="0.1"
              value={settings.bm25_k1} onChange={(e) => set("bm25_k1", +e.target.value)}
              className="w-full accent-green-600" />
          </div>
          <div>
            <label className="block text-xs text-green-600 mb-1">
              b (doc length norm.): <strong>{settings.bm25_b}</strong>
            </label>
            <input type="range" min="0" max="1.0" step="0.05"
              value={settings.bm25_b} onChange={(e) => set("bm25_b", +e.target.value)}
              className="w-full accent-green-600" />
          </div>
          <p className="text-xs text-green-600">
            k1=1.2–2.0 typical · b=0.75 default
          </p>
        </div>
      )}

      {/* Query Refinement */}
      <div>
        <label className="block text-xs font-semibold text-gray-500 uppercase tracking-wide mb-2">
          Query Refinement
        </label>
        <div className="space-y-2">
          {[
            { key: "useRefinement",  label: "Enable refinement" },
            { key: "spellCorrect",   label: "Spell correction" },
            { key: "expandSynonyms", label: "Synonym expansion" },
          ].map(({ key, label }) => (
            <label key={key} className="flex items-center gap-2 cursor-pointer">
              <input type="checkbox" checked={settings[key]}
                onChange={(e) => set(key, e.target.checked)}
                className="rounded accent-blue-600 w-4 h-4" />
              <span className="text-sm text-gray-600">{label}</span>
            </label>
          ))}
        </div>
      </div>
    </div>
  );
}
