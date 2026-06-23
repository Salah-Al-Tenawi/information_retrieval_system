import { useState } from "react";

const CLUSTER_COLORS = [
  { bg: "bg-blue-50",   border: "border-blue-200",   text: "text-blue-700",   badge: "bg-blue-100 text-blue-700",   dot: "bg-blue-500"   },
  { bg: "bg-green-50",  border: "border-green-200",  text: "text-green-700",  badge: "bg-green-100 text-green-700",  dot: "bg-green-500"  },
  { bg: "bg-purple-50", border: "border-purple-200", text: "text-purple-700", badge: "bg-purple-100 text-purple-700", dot: "bg-purple-500" },
  { bg: "bg-orange-50", border: "border-orange-200", text: "text-orange-700", badge: "bg-orange-100 text-orange-700", dot: "bg-orange-500" },
  { bg: "bg-red-50",    border: "border-red-200",    text: "text-red-700",    badge: "bg-red-100 text-red-700",    dot: "bg-red-500"    },
  { bg: "bg-teal-50",   border: "border-teal-200",   text: "text-teal-700",   badge: "bg-teal-100 text-teal-700",   dot: "bg-teal-500"   },
];

function ClusterCard({ cluster, results, color, expanded, onToggle }) {
  const members = results.filter(r => cluster.doc_ids.includes(r.doc_id));

  return (
    <div className={`rounded-xl border-2 ${color.border} ${color.bg} overflow-hidden transition-all`}>
      {/* Header */}
      <button
        onClick={onToggle}
        className="w-full flex items-center justify-between px-4 py-3 text-left hover:brightness-95 transition-all"
      >
        <div className="flex items-center gap-3">
          <span className={`w-3 h-3 rounded-full flex-shrink-0 ${color.dot}`} />
          <span className={`font-bold text-sm ${color.text}`}>{cluster.label}</span>
          <div className="flex gap-1 flex-wrap">
            {cluster.top_terms.slice(0, 3).map(t => (
              <span key={t} className={`text-xs px-1.5 py-0.5 rounded font-medium ${color.badge}`}>
                {t}
              </span>
            ))}
          </div>
        </div>
        <div className="flex items-center gap-2 flex-shrink-0">
          <span className={`text-sm font-bold ${color.text}`}>{cluster.size} docs</span>
          <svg
            className={`w-4 h-4 ${color.text} transition-transform ${expanded ? "rotate-180" : ""}`}
            fill="none" stroke="currentColor" viewBox="0 0 24 24"
          >
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
          </svg>
        </div>
      </button>

      {/* Documents */}
      {expanded && (
        <div className="border-t border-opacity-50 px-4 pb-3 pt-2 space-y-2"
          style={{ borderColor: "currentColor" }}>
          {members.length === 0 ? (
            <p className={`text-xs italic ${color.text} opacity-60`}>No matching documents in current results.</p>
          ) : members.map((r, i) => (
            <div key={r.doc_id} className="bg-white bg-opacity-70 rounded-lg px-3 py-2">
              <div className="flex items-start justify-between gap-2">
                <div className="flex-1 min-w-0">
                  <p className="text-xs font-semibold text-gray-800 truncate">
                    {r.title && r.title !== r.doc_id ? r.title : r.snippet?.slice(0, 80) || r.doc_id}
                  </p>
                  <p className="text-xs text-gray-400 font-mono mt-0.5">#{r.rank} · {r.doc_id}</p>
                </div>
                <span className="text-xs font-bold text-gray-600 flex-shrink-0 tabular-nums">
                  {r.score.toFixed(3)}
                </span>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

export default function ClustersView({ clusters, results, loading }) {
  const [expanded, setExpanded] = useState(new Set([0]));

  const toggle = (id) => setExpanded(prev => {
    const next = new Set(prev);
    next.has(id) ? next.delete(id) : next.add(id);
    return next;
  });

  if (loading) {
    return (
      <div className="space-y-2 mt-4">
        <p className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-3">
          Clustering results...
        </p>
        {[0,1,2].map(i => (
          <div key={i} className="animate-pulse bg-gray-100 rounded-xl h-12" />
        ))}
      </div>
    );
  }

  if (!clusters || clusters.length === 0) return null;

  return (
    <div className="mt-4">
      <div className="flex items-center justify-between mb-3">
        <p className="text-xs font-bold text-gray-600 uppercase tracking-wider flex items-center gap-2">
          <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
              d="M19 11H5m14 0a2 2 0 012 2v6a2 2 0 01-2 2H5a2 2 0 01-2-2v-6a2 2 0 012-2m14 0V9a2 2 0 00-2-2M5 11V9a2 2 0 012-2m0 0V5a2 2 0 012-2h6a2 2 0 012 2v2M7 7h10"/>
          </svg>
          {clusters.length} Topic Clusters
        </p>
        <button
          onClick={() => setExpanded(expanded.size > 0 ? new Set() : new Set(clusters.map(c => c.id)))}
          className="text-xs text-blue-600 hover:text-blue-800 font-medium"
        >
          {expanded.size > 0 ? "Collapse all" : "Expand all"}
        </button>
      </div>

      {/* Cluster size bar chart */}
      <div className="bg-white border border-gray-200 rounded-xl p-4 mb-4">
        <p className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-3">
          Cluster size distribution
        </p>
        <div className="space-y-2">
          {clusters.map((c, i) => {
            const color = CLUSTER_COLORS[i % CLUSTER_COLORS.length];
            const pct = (c.size / results.length) * 100;
            return (
              <div key={c.id} className="flex items-center gap-2">
                <span className={`text-xs font-medium ${color.text} w-36 truncate text-right`} title={c.label}>
                  {c.label}
                </span>
                <div className="flex-1 bg-gray-100 rounded-full h-5 overflow-hidden">
                  <div className={`${color.dot} h-5 rounded-full flex items-center justify-end px-2 transition-all`}
                    style={{ width: `${Math.max(pct, 10)}%` }}>
                    <span className="text-[10px] font-bold text-white tabular-nums">{c.size}</span>
                  </div>
                </div>
                <span className="text-xs text-gray-400 w-9 tabular-nums text-right">{pct.toFixed(0)}%</span>
              </div>
            );
          })}
        </div>
        <p className="text-[11px] text-gray-400 mt-3 leading-relaxed">
          K-Means grouped the top {results.length} results into {clusters.length} topical clusters
          (auto-k via silhouette score). Each label is the cluster's top TF-IDF terms.
        </p>
      </div>

      <div className="space-y-2">
        {clusters.map((c, i) => (
          <ClusterCard
            key={c.id}
            cluster={c}
            results={results}
            color={CLUSTER_COLORS[i % CLUSTER_COLORS.length]}
            expanded={expanded.has(c.id)}
            onToggle={() => toggle(c.id)}
          />
        ))}
      </div>
    </div>
  );
}
