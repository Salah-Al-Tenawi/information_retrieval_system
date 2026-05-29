const MODEL_COLORS = {
  tfidf:            "bg-blue-100 text-blue-700",
  bm25:             "bg-green-100 text-green-700",
  bert:             "bg-purple-100 text-purple-700",
  word2vec:         "bg-yellow-100 text-yellow-700",
  hybrid_serial:    "bg-orange-100 text-orange-700",
  hybrid_parallel:  "bg-red-100 text-red-700",
};

function ScoreBar({ score }) {
  const pct = Math.min(100, Math.round(score * 100));
  return (
    <div className="w-full bg-gray-100 rounded-full h-1.5 mt-1">
      <div className="bg-blue-500 h-1.5 rounded-full transition-all" style={{ width: `${pct}%` }} />
    </div>
  );
}

function ResultCard({ result, rank }) {
  return (
    <div className="bg-white border border-gray-200 rounded-xl p-4 hover:border-blue-300
                    hover:shadow-sm transition-all group">
      <div className="flex items-start justify-between gap-4">
        <div className="flex items-start gap-3 flex-1 min-w-0">
          <span className="flex-shrink-0 w-7 h-7 bg-blue-600 text-white text-xs font-bold
                           rounded-lg flex items-center justify-center">
            {rank}
          </span>
          <div className="flex-1 min-w-0">
            <p className="font-semibold text-gray-900 text-sm truncate">
              {result.title || result.doc_id}
            </p>
            {result.snippet && (
              <p className="text-gray-500 text-sm mt-1 line-clamp-2">{result.snippet}</p>
            )}
            <p className="text-xs text-gray-400 mt-1 font-mono">ID: {result.doc_id}</p>
          </div>
        </div>
        <div className="flex-shrink-0 text-right min-w-[70px]">
          <p className="text-sm font-bold text-gray-800">{result.score.toFixed(4)}</p>
          <ScoreBar score={result.score} />
        </div>
      </div>
    </div>
  );
}

export default function ResultsView({ data, loading, error }) {
  if (loading) {
    return (
      <div className="space-y-3">
        {[1,2,3,4,5].map(i => (
          <div key={i} className="bg-white border border-gray-200 rounded-xl p-4 animate-pulse">
            <div className="flex gap-3">
              <div className="w-7 h-7 bg-gray-200 rounded-lg flex-shrink-0" />
              <div className="flex-1 space-y-2">
                <div className="h-4 bg-gray-200 rounded w-3/4" />
                <div className="h-3 bg-gray-200 rounded w-1/2" />
              </div>
              <div className="w-16 h-4 bg-gray-200 rounded flex-shrink-0" />
            </div>
          </div>
        ))}
      </div>
    );
  }

  if (error) {
    return (
      <div className="bg-red-50 border border-red-200 rounded-xl p-6 text-center">
        <svg className="w-10 h-10 text-red-400 mx-auto mb-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
            d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
        </svg>
        <p className="text-red-700 font-medium">{error}</p>
        <p className="text-red-500 text-sm mt-1">Make sure services are running and dataset is indexed.</p>
      </div>
    );
  }

  if (!data) {
    return (
      <div className="text-center py-20 text-gray-400">
        <svg className="w-16 h-16 mx-auto mb-4 opacity-30" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5}
            d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
        </svg>
        <p className="text-lg font-medium">Enter a query to start searching</p>
        <p className="text-sm mt-1">Try: "information retrieval systems" or "machine learning"</p>
      </div>
    );
  }

  const { results, model, dataset, original_query, processed_query, refined_query } = data;

  return (
    <div className="space-y-4">
      {/* Meta bar */}
      <div className="flex flex-wrap items-center gap-2 text-sm">
        <span className={`px-2.5 py-1 rounded-full text-xs font-semibold ${MODEL_COLORS[model] || "bg-gray-100 text-gray-700"}`}>
          {model}
        </span>
        <span className="text-gray-400">·</span>
        <span className="text-gray-500">{dataset}</span>
        <span className="text-gray-400">·</span>
        <span className="font-semibold text-gray-700">{results.length} results</span>
        {refined_query && (
          <>
            <span className="text-gray-400">·</span>
            <span className="text-amber-600 text-xs">
              Refined: "<em>{refined_query}</em>"
            </span>
          </>
        )}
        {processed_query && (
          <>
            <span className="text-gray-400">·</span>
            <span className="text-gray-400 text-xs font-mono">
              processed: "{processed_query}"
            </span>
          </>
        )}
      </div>

      {results.length === 0 ? (
        <div className="bg-amber-50 border border-amber-200 rounded-xl p-6 text-center">
          <p className="text-amber-700 font-medium">No results found</p>
          <p className="text-amber-600 text-sm mt-1">
            Try a different query or make sure the dataset is indexed.
          </p>
        </div>
      ) : (
        <div className="space-y-2">
          {results.map((r) => (
            <ResultCard key={r.doc_id} result={r} rank={r.rank} />
          ))}
        </div>
      )}
    </div>
  );
}
