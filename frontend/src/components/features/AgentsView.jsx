import { useState } from "react";
import { api } from "../../api";

const DATASETS   = ["quora", "fever", "demo"];
const STRATEGIES = [
  { value: "auto",        label: "Auto",        desc: "System selects best strategy", color: "blue" },
  { value: "focused",     label: "Focused",     desc: "Single precise query",         color: "green" },
  { value: "exploratory", label: "Exploratory", desc: "3 query variants → merged",    color: "purple" },
  { value: "comparison",  label: "Comparison",  desc: "Splits query into aspects",    color: "orange" },
];

const COLORS = {
  blue:   "border-blue-400 bg-blue-50 text-blue-700",
  green:  "border-green-400 bg-green-50 text-green-700",
  purple: "border-purple-400 bg-purple-50 text-purple-700",
  orange: "border-orange-400 bg-orange-50 text-orange-700",
};

export default function AgentsView() {
  const [query, setQuery]       = useState("");
  const [dataset, setDataset]   = useState("quora");
  const [strategy, setStrategy] = useState("auto");
  const [result, setResult]     = useState(null);
  const [loading, setLoading]   = useState(false);
  const [error, setError]       = useState(null);
  const [plan, setPlan]         = useState(null);

  const handleSearch = async (e) => {
    e.preventDefault();
    if (!query.trim()) return;
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const data = await api.agentSearch(query, dataset, strategy);
      setResult(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handlePlan = async () => {
    if (!query.trim()) return;
    try {
      const data = await api.agentPlan(query, dataset, strategy);
      setPlan(data);
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-lg font-bold text-gray-900">IR Agents</h2>
        <p className="text-sm text-gray-500 mt-1">
          Autonomous search agent that selects strategies, refines queries, and synthesises results.
        </p>
      </div>

      <form onSubmit={handleSearch} className="bg-white border border-gray-200 rounded-2xl p-5 shadow-sm space-y-4">
        <div>
          <label className="block text-xs font-semibold text-gray-500 uppercase tracking-wide mb-1">Query</label>
          <input type="text" value={query} onChange={(e) => setQuery(e.target.value)}
            placeholder="e.g. climate change vs global warming effects"
            className="w-full border border-gray-300 rounded-xl px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"/>
        </div>

        {/* Strategy */}
        <div>
          <label className="block text-xs font-semibold text-gray-500 uppercase tracking-wide mb-2">Strategy</label>
          <div className="grid grid-cols-2 gap-2">
            {STRATEGIES.map(s => (
              <button key={s.value} type="button" onClick={() => setStrategy(s.value)}
                className={`text-left p-3 rounded-xl border-2 transition-all
                  ${strategy === s.value ? COLORS[s.color] : "border-gray-200 bg-white hover:border-gray-300"}`}>
                <div className="text-sm font-semibold">{s.label}</div>
                <div className="text-xs text-gray-500 mt-0.5">{s.desc}</div>
              </button>
            ))}
          </div>
        </div>

        <div className="flex items-center gap-3">
          <select value={dataset} onChange={(e) => setDataset(e.target.value)}
            className="border border-gray-300 rounded-lg px-3 py-1.5 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500">
            {DATASETS.map(d => <option key={d} value={d}>{d}</option>)}
          </select>

          <button type="button" onClick={handlePlan}
            className="px-4 py-2 border border-gray-300 text-gray-600 rounded-xl text-sm hover:bg-gray-50 transition-colors">
            Preview Plan
          </button>

          <button type="submit" disabled={loading || !query.trim()}
            className="px-6 py-2 bg-blue-600 text-white rounded-xl text-sm font-semibold hover:bg-blue-700
                       disabled:opacity-50 disabled:cursor-not-allowed transition-colors">
            {loading ? "Agent running…" : "Run Agent"}
          </button>
        </div>
      </form>

      {error && <div className="bg-red-50 border border-red-200 rounded-xl p-4 text-sm text-red-700">{error}</div>}

      {/* Plan preview */}
      {plan && !result && (
        <div className="bg-amber-50 border border-amber-200 rounded-2xl p-4">
          <h3 className="text-sm font-bold text-amber-800 mb-2">
            Agent Plan — Strategy: {plan.selected_strategy}
          </h3>
          <ol className="space-y-1">
            {plan.plan?.map((step, i) => (
              <li key={i} className="text-sm text-amber-700 flex gap-2">
                <span className="text-amber-400 font-mono">{i+1}.</span>{step.replace(/^\d+\.\s*/, "")}
              </li>
            ))}
          </ol>
        </div>
      )}

      {/* Results */}
      {result && (
        <div className="space-y-4">
          {/* Summary */}
          <div className="bg-gradient-to-r from-purple-50 to-indigo-50 border border-purple-200 rounded-2xl p-4">
            <div className="flex items-center gap-2 mb-2">
              <span className="text-xs font-bold text-purple-700 uppercase tracking-wide">Agent Summary</span>
              <span className="ml-auto text-xs text-purple-500 bg-purple-100 px-2 py-0.5 rounded-full">
                {result.strategy}
              </span>
            </div>
            <p className="text-sm text-purple-800">{result.summary}</p>
          </div>

          {/* Steps */}
          {result.steps?.length > 0 && (
            <div className="bg-white border border-gray-200 rounded-2xl p-4 shadow-sm">
              <h3 className="text-xs font-bold text-gray-500 uppercase tracking-wide mb-3">Execution Steps</h3>
              <div className="space-y-2">
                {result.steps.map((step, i) => (
                  <div key={i} className="flex items-start gap-2 text-sm">
                    <span className="w-5 h-5 bg-blue-100 text-blue-600 rounded-full flex items-center
                                     justify-center text-xs font-bold flex-shrink-0 mt-0.5">{i+1}</span>
                    <div>
                      <span className="font-medium text-gray-700">{step.step}</span>
                      {step.variants && (
                        <div className="text-xs text-gray-500 mt-0.5">
                          Variants: {step.variants.join(" | ")}
                        </div>
                      )}
                      {step.aspects && (
                        <div className="text-xs text-gray-500 mt-0.5">
                          Aspects: {step.aspects.join(" | ")}
                        </div>
                      )}
                      {step.num_results !== undefined && (
                        <span className="text-xs text-gray-400"> — {step.num_results} results</span>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Results list */}
          {result.results?.length > 0 && (
            <div className="bg-white border border-gray-200 rounded-2xl p-4 shadow-sm">
              <h3 className="text-xs font-bold text-gray-500 uppercase tracking-wide mb-3">
                Results ({result.results.length})
              </h3>
              <div className="divide-y divide-gray-100">
                {result.results.map((r) => (
                  <div key={r.doc_id} className="py-3 flex gap-3">
                    <span className="w-6 h-6 bg-gray-100 rounded-full flex items-center justify-center
                                     text-xs font-bold text-gray-500 flex-shrink-0 mt-0.5">{r.rank}</span>
                    <div className="min-w-0 flex-1">
                      <p className="text-sm font-medium text-gray-900 truncate">{r.title || r.doc_id}</p>
                      {r.snippet && <p className="text-xs text-gray-500 mt-0.5 line-clamp-2">{r.snippet}</p>}
                      <span className="text-xs text-gray-400 font-mono">ID: {r.doc_id}</span>
                      <span className="text-xs text-gray-400 ml-2">score: {r.score?.toFixed(4)}</span>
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
