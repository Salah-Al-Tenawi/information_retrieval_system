import { useState } from "react";

const MODEL_COLORS = {
  tfidf:            "bg-blue-100 text-blue-700",
  bm25:             "bg-green-100 text-green-700",
  bert:             "bg-purple-100 text-purple-700",
  word2vec:         "bg-yellow-100 text-yellow-700",
  hybrid_serial:    "bg-orange-100 text-orange-700",
  hybrid_parallel:  "bg-red-100 text-red-700",
};

function ScoreBar({ score, maxScore }) {
  const pct = maxScore > 0 ? Math.min(100, (score / maxScore) * 100) : 0;
  return (
    <div className="w-24 bg-gray-100 rounded-full h-1.5 mt-1.5">
      <div className="bg-blue-500 h-1.5 rounded-full" style={{ width: `${pct}%` }} />
    </div>
  );
}

function ResultCard({ result, rank, maxScore, onOpen }) {
  const fullContent = result.content || result.snippet || "";
  const hasContent = fullContent.length > 0;
  const displayTitle = result.title && result.title !== result.doc_id
    ? result.title
    : null;

  return (
    <div onClick={() => onOpen(result)}
      title="Click to open the full original document"
      className="bg-white border border-gray-200 rounded-xl p-4 cursor-pointer group
                 hover:border-blue-400 hover:shadow-md transition-all">
      <div className="flex items-start gap-3">
        {/* Rank badge */}
        <span className="flex-shrink-0 w-8 h-8 bg-blue-600 text-white text-sm font-bold
                         rounded-lg flex items-center justify-center">
          {rank}
        </span>

        {/* Content */}
        <div className="flex-1 min-w-0">
          {displayTitle && (
            <p className="font-semibold text-gray-900 text-sm leading-snug">
              {displayTitle}
            </p>
          )}

          {hasContent && (
            <p className="text-gray-700 text-sm mt-1.5 leading-relaxed line-clamp-2">
              {fullContent}
            </p>
          )}

          <div className="flex items-center gap-2 mt-2">
            <span className="text-xs text-gray-400 font-mono">ID: {result.doc_id}</span>
            <span className="text-xs font-semibold text-blue-600 group-hover:underline">
              📄 Open full document →
            </span>
          </div>
        </div>

        {/* Score */}
        <div className="flex-shrink-0 text-right">
          <p className="text-sm font-bold text-gray-800 tabular-nums">
            {result.score.toFixed(4)}
          </p>
          <ScoreBar score={result.score} maxScore={maxScore} />
        </div>
      </div>
    </div>
  );
}

function DocumentModal({ doc, onClose }) {
  if (!doc) return null;
  const content = doc.content || doc.snippet || "(no original content available)";
  const hasTitle = doc.title && doc.title !== doc.doc_id;

  return (
    <div onClick={onClose}
      className="fixed inset-0 z-50 bg-black/40 backdrop-blur-sm flex items-center justify-center p-4">
      <div onClick={(e) => e.stopPropagation()}
        className="bg-white rounded-2xl shadow-2xl max-w-2xl w-full max-h-[85vh] flex flex-col">
        {/* Header */}
        <div className="flex items-start justify-between gap-4 p-5 border-b border-gray-200">
          <div className="min-w-0">
            <p className="text-xs font-mono text-gray-400">Document ID: {doc.doc_id}</p>
            {hasTitle && (
              <h3 className="font-bold text-gray-900 mt-1 leading-snug">{doc.title}</h3>
            )}
          </div>
          <button onClick={onClose}
            className="flex-shrink-0 w-8 h-8 rounded-lg hover:bg-gray-100 text-gray-500
                       flex items-center justify-center text-2xl leading-none">×</button>
        </div>
        {/* Full original document */}
        <div className="p-5 overflow-y-auto">
          <p className="text-xs font-semibold text-gray-400 uppercase tracking-wide mb-2">
            Original document
          </p>
          <p className="text-gray-800 text-sm leading-relaxed whitespace-pre-wrap">
            {content}
          </p>
        </div>
        {/* Footer */}
        <div className="px-5 py-3 border-t border-gray-200 text-xs text-gray-400">
          {content.length.toLocaleString()} characters · read directly from the document store
        </div>
      </div>
    </div>
  );
}

function SkeletonCard() {
  return (
    <div className="bg-white border border-gray-200 rounded-xl p-4 animate-pulse">
      <div className="flex gap-3">
        <div className="w-8 h-8 bg-gray-200 rounded-lg flex-shrink-0" />
        <div className="flex-1 space-y-2">
          <div className="h-4 bg-gray-200 rounded w-3/4" />
          <div className="h-3 bg-gray-200 rounded w-full" />
          <div className="h-3 bg-gray-200 rounded w-2/3" />
        </div>
        <div className="flex-shrink-0 space-y-1.5">
          <div className="w-14 h-4 bg-gray-200 rounded" />
          <div className="w-24 h-1.5 bg-gray-200 rounded-full" />
        </div>
      </div>
    </div>
  );
}

export default function ResultsView({ data, loading, error }) {
  const [openDoc, setOpenDoc] = useState(null);

  if (loading) {
    return (
      <div className="space-y-2">
        {[1,2,3,4,5].map(i => <SkeletonCard key={i} />)}
      </div>
    );
  }

  if (error) {
    return (
      <div className="bg-red-50 border border-red-200 rounded-xl p-8 text-center">
        <svg className="w-10 h-10 text-red-400 mx-auto mb-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
            d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"/>
        </svg>
        <p className="text-red-700 font-semibold">{error}</p>
        <p className="text-red-500 text-sm mt-1">Make sure services are running and dataset is indexed.</p>
      </div>
    );
  }

  if (!data) {
    return (
      <div className="text-center py-24 text-gray-400">
        <svg className="w-16 h-16 mx-auto mb-4 opacity-25" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5}
            d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"/>
        </svg>
        <p className="text-lg font-medium text-gray-500">Enter a query to start searching</p>
        <p className="text-sm mt-1">Try: <em>"information retrieval systems"</em> or <em>"machine learning"</em></p>
      </div>
    );
  }

  const { results, model, dataset, processed_query, refined_query } = data;
  const maxScore = results.length > 0 ? results[0].score : 1;

  return (
    <div className="space-y-3">
      {/* Meta bar */}
      <div className="flex flex-wrap items-center gap-2 text-sm py-1">
        <span className={`px-2.5 py-1 rounded-full text-xs font-semibold ${MODEL_COLORS[model] || "bg-gray-100 text-gray-600"}`}>
          {model}
        </span>
        <span className="text-gray-400">·</span>
        <span className="text-gray-500 font-medium">{dataset}</span>
        <span className="text-gray-400">·</span>
        <span className="font-semibold text-gray-700">{results.length} results</span>
        {processed_query && (
          <>
            <span className="text-gray-400">·</span>
            <span className="text-gray-400 text-xs">
              processed: <span className="font-mono bg-gray-100 px-1 rounded">"{processed_query}"</span>
            </span>
          </>
        )}
        {refined_query && (
          <>
            <span className="text-gray-400">·</span>
            <span className="text-amber-600 text-xs font-medium">
              Refined: "{refined_query}"
            </span>
          </>
        )}
      </div>

      {/* Results */}
      {results.length === 0 ? (
        <div className="bg-amber-50 border border-amber-200 rounded-xl p-8 text-center">
          <p className="text-amber-700 font-semibold">No results found</p>
          <p className="text-amber-600 text-sm mt-1">Try a different query or check that the dataset is indexed.</p>
        </div>
      ) : (
        <div className="space-y-2">
          {results.map(r => (
            <ResultCard key={r.doc_id} result={r} rank={r.rank} maxScore={maxScore} onOpen={setOpenDoc} />
          ))}
        </div>
      )}

      {/* Full original document viewer */}
      <DocumentModal doc={openDoc} onClose={() => setOpenDoc(null)} />
    </div>
  );
}
