import { useState, useEffect } from "react";
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip,
  Legend, RadarChart, Radar, PolarGrid, PolarAngleAxis,
  PolarRadiusAxis, ResponsiveContainer,
} from "recharts";

const METRICS = ["MAP", "Recall", "P@10", "nDCG"];

const SAMPLE = {
  "touche": [
    { model: "TF-IDF",   MAP: 0.241, Recall: 0.612, "P@10": 0.431, nDCG: 0.387 },
    { model: "BM25",     MAP: 0.267, Recall: 0.648, "P@10": 0.462, nDCG: 0.421 },
    { model: "BERT",     MAP: 0.298, Recall: 0.681, "P@10": 0.489, nDCG: 0.453 },
    { model: "Serial",   MAP: 0.312, Recall: 0.701, "P@10": 0.501, nDCG: 0.471 },
    { model: "Parallel", MAP: 0.329, Recall: 0.718, "P@10": 0.523, nDCG: 0.492 },
  ],
  "quora": [
    { model: "TF-IDF",   MAP: 0.218, Recall: 0.591, "P@10": 0.410, nDCG: 0.362 },
    { model: "BM25",     MAP: 0.251, Recall: 0.629, "P@10": 0.441, nDCG: 0.399 },
    { model: "BERT",     MAP: 0.284, Recall: 0.663, "P@10": 0.471, nDCG: 0.431 },
    { model: "Serial",   MAP: 0.299, Recall: 0.682, "P@10": 0.488, nDCG: 0.449 },
    { model: "Parallel", MAP: 0.317, Recall: 0.701, "P@10": 0.509, nDCG: 0.471 },
  ],
};

const MODEL_COLORS = {
  "TF-IDF":   "#3b82f6",
  "BM25":     "#10b981",
  "BERT":     "#8b5cf6",
  "Serial":   "#f59e0b",
  "Parallel": "#ef4444",
};

const METRIC_COLORS = {
  MAP:    "#3b82f6",
  Recall: "#10b981",
  "P@10": "#f59e0b",
  nDCG:   "#8b5cf6",
};

function MetricSummaryCard({ label, value, bestModel, color }) {
  return (
    <div className="bg-white border border-gray-200 rounded-xl p-4 shadow-sm">
      <div className="flex items-start justify-between">
        <div>
          <p className="text-xs font-semibold text-gray-500 uppercase tracking-wide">{label}</p>
          <p className="text-2xl font-bold mt-1" style={{ color }}>{value.toFixed(3)}</p>
        </div>
        <div className="w-8 h-8 rounded-lg flex items-center justify-center"
          style={{ backgroundColor: color + "20" }}>
          <div className="w-3 h-3 rounded-full" style={{ backgroundColor: color }} />
        </div>
      </div>
      <p className="text-xs text-gray-400 mt-2">
        Best: <span className="font-semibold text-gray-600">{bestModel}</span>
      </p>
    </div>
  );
}

const MODEL_LABEL = {
  tfidf: "TF-IDF", bm25: "BM25", bert: "BERT",
  hybrid_serial: "Serial", hybrid_parallel: "Parallel",
};

function realToChartRow(model, metrics) {
  return {
    model: MODEL_LABEL[model] || model,
    MAP:    metrics.MAP    || 0,
    Recall: metrics.Recall || 0,
    "P@10": metrics["P@10"] || 0,
    nDCG:   metrics.nDCG   || 0,
  };
}

export default function EvaluationPage() {
  const [dataset, setDataset]         = useState("quora");
  const [activeMetric, setActiveMetric] = useState("MAP");
  const [realReport, setRealReport]   = useState(null);
  const [isReal, setIsReal]           = useState(false);

  // Try to load real evaluation report from API
  useEffect(() => {
    import("../api").then(({ api }) => {
      api.evaluationReport()
        .then(rep => {
          if (rep.available && rep.results && Object.keys(rep.results).length > 0) {
            setRealReport(rep.results);
            setIsReal(true);
            // Auto-select first available dataset
            const firstDs = Object.keys(rep.results)[0];
            if (firstDs) setDataset(firstDs);
          }
        })
        .catch(() => {});
    });
  }, []);

  // Build chart data: real if available, otherwise sample
  const data = (() => {
    if (isReal && realReport?.[dataset]) {
      return Object.entries(realReport[dataset]).map(([model, metrics]) =>
        realToChartRow(model, metrics)
      );
    }
    return SAMPLE[dataset] || [];
  })();

  const bestPerMetric = METRICS.reduce((acc, m) => {
    const best = [...data].sort((a, b) => b[m] - a[m])[0];
    acc[m] = { value: best?.[m] || 0, model: best?.model || "-" };
    return acc;
  }, {});

  const radarData = METRICS.map(m => ({
    metric: m,
    ...data.reduce((acc, row) => ({ ...acc, [row.model]: row[m] }), {}),
  }));

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <div className="flex items-center gap-3">
            <h1 className="text-xl font-bold text-gray-900">Evaluation Report</h1>
            {isReal ? (
              <span className="inline-flex items-center gap-1.5 px-2.5 py-1 bg-green-100
                               text-green-700 rounded-full text-xs font-semibold">
                <span className="w-1.5 h-1.5 bg-green-500 rounded-full" />
                Real Data
              </span>
            ) : (
              <span className="inline-flex items-center gap-1.5 px-2.5 py-1 bg-amber-100
                               text-amber-700 rounded-full text-xs font-semibold">
                Illustrative — run evaluation script for real metrics
              </span>
            )}
          </div>
          <p className="text-sm text-gray-500 mt-0.5">
            IR metrics — MAP · Recall · P@10 · nDCG
          </p>
        </div>
        <select value={dataset} onChange={e => setDataset(e.target.value)}
          className="border-2 border-gray-200 rounded-lg px-3 py-2 text-sm
                     focus:outline-none focus:border-blue-500 bg-white font-medium">
          {isReal
            ? Object.keys(realReport || {}).map(ds => (
                <option key={ds} value={ds}>{ds} ✓</option>
              ))
            : <>
                <option value="quora">BEIR Quora (522K docs)</option>
                <option value="touche">BEIR Touché (382K docs)</option>
              </>
          }
        </select>
      </div>

      {/* Summary cards */}
      <div className="grid grid-cols-4 gap-4">
        {METRICS.map(m => (
          <MetricSummaryCard key={m} label={m}
            value={bestPerMetric[m].value}
            bestModel={bestPerMetric[m].model}
            color={METRIC_COLORS[m]} />
        ))}
      </div>

      {/* Charts row */}
      <div className="grid grid-cols-5 gap-4">
        {/* Bar chart — 3 cols */}
        <div className="col-span-3 bg-white border border-gray-200 rounded-xl p-5 shadow-sm">
          <div className="flex items-center justify-between mb-4">
            <h2 className="font-semibold text-gray-800">Model Comparison</h2>
            <div className="flex gap-1">
              {METRICS.map(m => (
                <button key={m} onClick={() => setActiveMetric(m)}
                  className={`px-2.5 py-1 text-xs font-semibold rounded-lg transition-colors
                    ${activeMetric === m
                      ? "text-white"
                      : "bg-gray-100 text-gray-500 hover:bg-gray-200"}`}
                  style={activeMetric === m ? { backgroundColor: METRIC_COLORS[m] } : {}}>
                  {m}
                </button>
              ))}
            </div>
          </div>
          <ResponsiveContainer width="100%" height={240}>
            <BarChart data={data} margin={{ top: 0, right: 10, left: -20, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
              <XAxis dataKey="model" tick={{ fontSize: 12 }} />
              <YAxis tick={{ fontSize: 11 }} domain={[0, 0.8]} />
              <Tooltip
                contentStyle={{ fontSize: 12, borderRadius: 8, border: "1px solid #e5e7eb" }}
                formatter={v => v.toFixed(3)} />
              <Bar dataKey={activeMetric} radius={[4, 4, 0, 0]}
                fill={METRIC_COLORS[activeMetric]}>
                {data.map((entry, i) => (
                  <rect key={i} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>

        {/* Radar chart — 2 cols */}
        <div className="col-span-2 bg-white border border-gray-200 rounded-xl p-5 shadow-sm">
          <h2 className="font-semibold text-gray-800 mb-4">Model Radar</h2>
          <ResponsiveContainer width="100%" height={240}>
            <RadarChart data={radarData}>
              <PolarGrid stroke="#e5e7eb" />
              <PolarAngleAxis dataKey="metric" tick={{ fontSize: 11 }} />
              <PolarRadiusAxis angle={90} domain={[0, 0.8]} tick={{ fontSize: 9 }} />
              {data.map(row => (
                <Radar key={row.model} name={row.model} dataKey={row.model}
                  stroke={MODEL_COLORS[row.model]} fill={MODEL_COLORS[row.model]}
                  fillOpacity={0.08} strokeWidth={2} />
              ))}
              <Legend iconType="circle" iconSize={8}
                wrapperStyle={{ fontSize: 11, paddingTop: 8 }} />
              <Tooltip contentStyle={{ fontSize: 11, borderRadius: 8 }}
                formatter={v => v.toFixed(3)} />
            </RadarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Table */}
      <div className="bg-white border border-gray-200 rounded-xl shadow-sm overflow-hidden">
        <div className="px-5 py-4 border-b border-gray-100 flex items-center justify-between">
          <div>
            <h2 className="font-semibold text-gray-800">Full Metrics Table</h2>
            <p className="text-xs text-gray-400 mt-0.5">★ = best in column · Higher is better</p>
          </div>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="bg-gray-50">
                <th className="text-left px-5 py-3 font-semibold text-gray-500 text-xs uppercase tracking-wide">
                  Model
                </th>
                {METRICS.map(m => (
                  <th key={m} className="text-right px-4 py-3 font-semibold text-xs uppercase tracking-wide"
                    style={{ color: METRIC_COLORS[m] }}>
                    {m}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-50">
              {data.map(row => (
                <tr key={row.model} className="hover:bg-gray-50 transition-colors">
                  <td className="px-5 py-3">
                    <div className="flex items-center gap-2">
                      <span className="w-3 h-3 rounded-full flex-shrink-0"
                        style={{ backgroundColor: MODEL_COLORS[row.model] }} />
                      <span className="font-semibold text-gray-800">{row.model}</span>
                    </div>
                  </td>
                  {METRICS.map(m => {
                    const best = bestPerMetric[m].value;
                    const isBest = Math.abs(row[m] - best) < 0.0001;
                    return (
                      <td key={m} className="px-4 py-3 text-right">
                        <span className={`font-mono font-semibold ${isBest ? "text-blue-600" : "text-gray-700"}`}>
                          {row[m].toFixed(3)}{isBest ? " ★" : ""}
                        </span>
                        <div className="mt-1 w-full bg-gray-100 rounded-full h-1.5">
                          <div className="h-1.5 rounded-full"
                            style={{
                              width: `${(row[m] / 0.8) * 100}%`,
                              backgroundColor: METRIC_COLORS[m],
                            }} />
                        </div>
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <p className="text-xs text-gray-400 text-center pb-2">
        Values are illustrative pending real dataset evaluation.
        Run <code className="bg-gray-100 px-1.5 py-0.5 rounded font-mono">python data/run_evaluation.py</code> to generate real metrics.
      </p>
    </div>
  );
}

