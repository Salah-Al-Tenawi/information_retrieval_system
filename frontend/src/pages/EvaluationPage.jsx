import { useState } from "react";

const METRICS = ["MAP", "Recall", "P@10", "nDCG"];

const SAMPLE_DATA = {
  "robust04": {
    tfidf:           { MAP: 0.241, Recall: 0.612, "P@10": 0.431, nDCG: 0.387 },
    bm25:            { MAP: 0.267, Recall: 0.648, "P@10": 0.462, nDCG: 0.421 },
    bert:            { MAP: 0.298, Recall: 0.681, "P@10": 0.489, nDCG: 0.453 },
    hybrid_serial:   { MAP: 0.312, Recall: 0.701, "P@10": 0.501, nDCG: 0.471 },
    hybrid_parallel: { MAP: 0.329, Recall: 0.718, "P@10": 0.523, nDCG: 0.492 },
  },
};

const MODEL_COLORS = {
  tfidf:           "#3b82f6",
  bm25:            "#10b981",
  bert:            "#8b5cf6",
  hybrid_serial:   "#f59e0b",
  hybrid_parallel: "#ef4444",
};

function MetricBar({ value, max = 1 }) {
  const pct = Math.min(100, (value / max) * 100);
  return (
    <div className="w-full bg-gray-100 rounded-full h-2">
      <div className="h-2 rounded-full bg-blue-500 transition-all" style={{ width: `${pct}%` }} />
    </div>
  );
}

export default function EvaluationPage() {
  const [dataset, setDataset] = useState("robust04");
  const data = SAMPLE_DATA[dataset] || {};
  const models = Object.keys(data);

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold text-gray-900">Evaluation Report</h1>
          <p className="text-sm text-gray-500 mt-0.5">
            IR metrics comparison across all retrieval models
          </p>
        </div>
        <select value={dataset} onChange={(e) => setDataset(e.target.value)}
          className="border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500">
          <option value="robust04">Robust04</option>
          <option value="trec-news">TREC-News 2018</option>
        </select>
      </div>

      {/* Metrics Cards */}
      <div className="grid grid-cols-4 gap-4">
        {METRICS.map((metric) => {
          const best = Math.max(...models.map((m) => data[m]?.[metric] || 0));
          const bestModel = models.find((m) => data[m]?.[metric] === best);
          return (
            <div key={metric} className="bg-white border border-gray-200 rounded-xl p-4 shadow-sm">
              <p className="text-xs font-semibold text-gray-500 uppercase tracking-wide">{metric}</p>
              <p className="text-2xl font-bold text-gray-900 mt-1">{best.toFixed(3)}</p>
              <p className="text-xs text-gray-400 mt-1">
                Best: <span className="font-medium text-gray-600">{bestModel}</span>
              </p>
            </div>
          );
        })}
      </div>

      {/* Table */}
      <div className="bg-white border border-gray-200 rounded-xl shadow-sm overflow-hidden">
        <div className="px-5 py-4 border-b border-gray-100">
          <h2 className="font-semibold text-gray-800">Model Comparison — {dataset}</h2>
          <p className="text-xs text-gray-400 mt-0.5">Higher is better for all metrics</p>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="bg-gray-50">
              <tr>
                <th className="text-left px-5 py-3 font-semibold text-gray-600 w-48">Model</th>
                {METRICS.map((m) => (
                  <th key={m} className="text-right px-4 py-3 font-semibold text-gray-600">{m}</th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {models.map((model) => {
                const row = data[model];
                const isHybrid = model.includes("hybrid");
                return (
                  <tr key={model} className={`hover:bg-gray-50 ${isHybrid ? "bg-blue-50/30" : ""}`}>
                    <td className="px-5 py-3">
                      <div className="flex items-center gap-2">
                        <span className="w-3 h-3 rounded-full flex-shrink-0"
                          style={{ backgroundColor: MODEL_COLORS[model] }} />
                        <span className="font-medium text-gray-800">{model}</span>
                        {isHybrid && (
                          <span className="text-xs px-1.5 py-0.5 bg-blue-100 text-blue-700 rounded font-medium">
                            hybrid
                          </span>
                        )}
                      </div>
                    </td>
                    {METRICS.map((metric) => {
                      const val = row?.[metric] || 0;
                      const best = Math.max(...models.map((m) => data[m]?.[metric] || 0));
                      const isBest = val === best;
                      return (
                        <td key={metric} className="px-4 py-3 text-right">
                          <div>
                            <span className={`font-mono text-sm font-semibold
                              ${isBest ? "text-blue-600" : "text-gray-700"}`}>
                              {val.toFixed(3)}
                              {isBest && " ★"}
                            </span>
                            <MetricBar value={val} max={best * 1.05} />
                          </div>
                        </td>
                      );
                    })}
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>

      <p className="text-xs text-gray-400 text-center">
        Note: Values shown are illustrative. Run{" "}
        <code className="bg-gray-100 px-1 rounded">python data/run_evaluation.py</code>{" "}
        to generate real metrics from indexed datasets.
      </p>
    </div>
  );
}
