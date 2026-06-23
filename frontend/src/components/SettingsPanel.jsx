import { useState, useEffect } from "react";
import { api } from "../api";

const ALL_DATASETS = ["touche", "quora", "fever", "demo", "test", "test2"];

const MODELS = [
  { value: "tfidf",            label: "TF-IDF (VSM)",            color: "blue" },
  { value: "bm25",             label: "BM25",                    color: "green" },
  { value: "bert",             label: "BERT (Dense)",            color: "purple" },
  { value: "word2vec",         label: "Word2Vec",                color: "yellow" },
  { value: "hybrid_serial",    label: "Hybrid — Serial",         color: "orange" },
  { value: "hybrid_parallel",  label: "Hybrid — Parallel (RRF)", color: "red" },
];

const SELECTED = {
  blue:   "border-blue-500 bg-blue-50 text-blue-700",
  green:  "border-green-500 bg-green-50 text-green-700",
  purple: "border-purple-500 bg-purple-50 text-purple-700",
  yellow: "border-yellow-500 bg-yellow-50 text-yellow-700",
  orange: "border-orange-500 bg-orange-50 text-orange-700",
  red:    "border-red-500 bg-red-50 text-red-700",
};

export default function SettingsPanel({ settings, onChange, onModelsLoaded }) {
  const [availableModels, setAvailableModels] = useState([]);
  const [availableDatasets, setAvailableDatasets] = useState([]);

  const set = (key, val) => onChange({ ...settings, [key]: val });

  // Discover which datasets have been indexed
  useEffect(() => {
    const check = async () => {
      const ready = [];
      for (const ds of ALL_DATASETS) {
        try {
          const data = await api.availableModels(ds);
          if (data.models && data.models.length > 0) ready.push(ds);
        } catch { /* skip */ }
      }
      setAvailableDatasets(ready);
      if (ready.length > 0 && !ready.includes(settings.dataset)) {
        onChange({ ...settings, dataset: ready[0] });
      }
    };
    check();
  }, []);

  // Load available models for selected dataset
  useEffect(() => {
    if (!settings.dataset) return;
    api.availableModels(settings.dataset)
      .then((d) => {
        const models = d.models || [];
        setAvailableModels(models);
        onModelsLoaded?.(models);
      })
      .catch(() => {
        setAvailableModels([]);
        onModelsLoaded?.([]);
      });
  }, [settings.dataset]);

  const datasets = availableDatasets.length > 0 ? availableDatasets : ALL_DATASETS;

  return (
    <div className="space-y-6">

      {/* Dataset */}
      <div>
        <label className="block text-xs font-semibold text-gray-500 uppercase tracking-wide mb-2">
          Dataset
        </label>
        {availableDatasets.length === 0 && (
          <p className="text-xs text-amber-600 mb-2 bg-amber-50 rounded-lg px-2 py-1.5">
            No indexed datasets found. Run the download script first.
          </p>
        )}
        <div className="grid grid-cols-2 gap-1.5">
          {datasets.map((d) => {
            const isReady = availableDatasets.includes(d);
            return (
              <button key={d} onClick={() => set("dataset", d)}
                className={`py-1.5 px-2 rounded-lg border-2 text-xs font-medium transition-all
                  ${settings.dataset === d
                    ? "border-blue-500 bg-blue-50 text-blue-700"
                    : "border-gray-200 bg-white text-gray-600 hover:border-gray-300"}`}>
                {d}
                {isReady && (
                  <span className="ml-1 inline-block w-1.5 h-1.5 bg-green-500 rounded-full" />
                )}
              </button>
            );
          })}
        </div>
      </div>

      {/* Model */}
      <div>
        <label className="block text-xs font-semibold text-gray-500 uppercase tracking-wide mb-2">
          Retrieval Model
        </label>
        <div className="space-y-1.5">
          {MODELS.map((m) => {
            const isAvailable = availableModels.length === 0 || availableModels.includes(m.value);
            return (
              <button key={m.value} onClick={() => isAvailable && set("model", m.value)}
                disabled={!isAvailable}
                className={`w-full py-2 px-3 rounded-lg border-2 text-sm font-medium transition-all text-left
                  ${!isAvailable ? "opacity-40 cursor-not-allowed border-gray-100 bg-gray-50 text-gray-400" :
                    settings.model === m.value
                      ? SELECTED[m.color]
                      : "border-gray-200 bg-white text-gray-600 hover:border-gray-300"}`}>
                {m.label}
                {!isAvailable && (
                  <span className="ml-2 text-xs text-gray-400">(not loaded)</span>
                )}
              </button>
            );
          })}
        </div>
      </div>

      {/* Top-K */}
      <div>
        <label className="block text-xs font-semibold text-gray-500 uppercase tracking-wide mb-2">
          Results (top-k): <span className="text-blue-600 font-bold">{settings.topK}</span>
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
        <div className="p-3 bg-green-50 rounded-xl border border-green-200 space-y-3">
          <p className="text-xs font-semibold text-green-700 uppercase tracking-wide">BM25 Parameters</p>
          <div>
            <label className="block text-xs text-green-600 mb-1">
              k1 (term saturation): <strong>{settings.bm25_k1}</strong>
            </label>
            <input type="range" min="0.5" max="3.0" step="0.1"
              value={settings.bm25_k1} onChange={(e) => set("bm25_k1", +e.target.value)}
              className="w-full accent-green-600" />
            <div className="flex justify-between text-xs text-green-400 mt-0.5">
              <span>0.5</span><span>3.0</span>
            </div>
          </div>
          <div>
            <label className="block text-xs text-green-600 mb-1">
              b (length norm.): <strong>{settings.bm25_b}</strong>
            </label>
            <input type="range" min="0" max="1.0" step="0.05"
              value={settings.bm25_b} onChange={(e) => set("bm25_b", +e.target.value)}
              className="w-full accent-green-600" />
            <div className="flex justify-between text-xs text-green-400 mt-0.5">
              <span>0</span><span>1.0</span>
            </div>
          </div>
        </div>
      )}

      {/* Hybrid Parallel fusion control */}
      {settings.model === "hybrid_parallel" && (
        <div className="p-3 bg-red-50 rounded-xl border border-red-200 space-y-3">
          <p className="text-xs font-semibold text-red-700 uppercase tracking-wide">Fusion Method</p>
          <div className="grid grid-cols-2 gap-1.5">
            {[{ v: "rrf", l: "RRF" }, { v: "linear", l: "Linear (weighted)" }].map(({ v, l }) => (
              <button key={v} onClick={() => set("fusion", v)}
                className={`py-1.5 px-2 rounded-lg border-2 text-xs font-medium transition-all
                  ${settings.fusion === v
                    ? "border-red-500 bg-red-100 text-red-700"
                    : "border-gray-200 bg-white text-gray-600 hover:border-gray-300"}`}>
                {l}
              </button>
            ))}
          </div>
          {settings.fusion === "linear" && (
            <div className="space-y-2">
              <p className="text-xs text-red-600">Fusion weights (per model)</p>
              {["TF-IDF", "BM25", "BERT", "Word2Vec"].map((label, i) => (
                <div key={label}>
                  <label className="block text-xs text-red-600 mb-0.5">
                    {label}: <strong>{(settings.fusionWeights || [1, 1, 1, 1])[i]}</strong>
                  </label>
                  <input type="range" min="0" max="2" step="0.1"
                    value={(settings.fusionWeights || [1, 1, 1, 1])[i]}
                    onChange={(e) => {
                      const w = [...(settings.fusionWeights || [1, 1, 1, 1])];
                      w[i] = +e.target.value;
                      set("fusionWeights", w);
                    }}
                    className="w-full accent-red-600" />
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Query Refinement */}
      <div>
        <label className="block text-xs font-semibold text-gray-500 uppercase tracking-wide mb-2">
          Query Refinement
        </label>
        <div className="space-y-2 bg-gray-50 rounded-xl p-3 border border-gray-200">
          {[
            { key: "useRefinement",  label: "Enable refinement" },
            { key: "spellCorrect",   label: "Spell correction" },
            { key: "expandSynonyms", label: "Synonym expansion" },
          ].map(({ key, label }) => (
            <label key={key} className="flex items-center gap-2 cursor-pointer">
              <input type="checkbox" checked={settings[key]}
                onChange={(e) => set(key, e.target.checked)}
                className="rounded accent-blue-600 w-4 h-4 cursor-pointer" />
              <span className="text-sm text-gray-600">{label}</span>
            </label>
          ))}
        </div>
      </div>

      {/* LTR */}
      <div>
        <label className="block text-xs font-semibold text-gray-500 uppercase tracking-wide mb-2">
          Re-Ranking
        </label>
        <div className="space-y-2 bg-gray-50 rounded-xl p-3 border border-gray-200">
          <label className="flex items-center gap-2 cursor-pointer">
            <input type="checkbox" checked={settings.useLTR || false}
              onChange={(e) => set("useLTR", e.target.checked)}
              className="rounded accent-purple-600 w-4 h-4 cursor-pointer" />
            <span className="text-sm text-gray-600">LTR re-ranking</span>
            <span className="ml-auto text-xs text-purple-600 bg-purple-50 px-1.5 py-0.5 rounded">GBR</span>
          </label>
        </div>
      </div>
    </div>
  );
}
