const SERVICES = [
  { name: "API Gateway",      port: 8000, color: "#6366f1", desc: "Central router — orchestrates all services" },
  { name: "Preprocessing",    port: 8001, color: "#3b82f6", desc: "Normalize → Stopwords → Stem / Lemmatize" },
  { name: "Indexing",         port: 8002, color: "#10b981", desc: "Inverted Index · TF-IDF · BM25 · FAISS" },
  { name: "Retrieval",        port: 8003, color: "#f59e0b", desc: "VSM · BM25 · BERT · Hybrid Serial / Parallel" },
  { name: "Ranking & Eval",   port: 8004, color: "#8b5cf6", desc: "MAP · Recall · P@10 · nDCG" },
  { name: "Query Refinement", port: 8005, color: "#ef4444", desc: "Spell check · WordNet expansion · History" },
];

const MODELS = [
  { name: "TF-IDF (VSM)",          color: "#3b82f6", desc: "Term frequency × inverse document frequency + cosine similarity" },
  { name: "BM25",                   color: "#10b981", desc: "Probabilistic ranking with tunable k1 (term saturation) and b (length norm.)" },
  { name: "BERT Dense",             color: "#8b5cf6", desc: "sentence-transformers/all-MiniLM-L6-v2 → FAISS inner product search" },
  { name: "Word2Vec",               color: "#f59e0b", desc: "Average word vectors + cosine similarity" },
  { name: "Hybrid Serial",          color: "#f97316", desc: "BM25 candidates → BERT re-ranking (cascade)" },
  { name: "Hybrid Parallel (RRF)",  color: "#ef4444", desc: "All models in parallel → Reciprocal Rank Fusion" },
];

const DATASETS = [
  { name: "BEIR Quora",   id: "beir/quora/test",            docs: "522K", queries: "10K", desc: "Quora duplicate question detection (freely available)" },
  { name: "BEIR Touché",  id: "beir/webis-touche2020/v2",  docs: "382K", queries: "49",  desc: "Argument retrieval for controversial topics (freely available)" },
];

export default function AboutPage() {
  return (
    <div className="max-w-4xl mx-auto space-y-8 pb-8">

      {/* Header */}
      <div className="text-center py-8">
        <div className="inline-flex items-center justify-center w-16 h-16 bg-blue-600 rounded-2xl mb-4 shadow-lg">
          <svg className="w-8 h-8 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
              d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"/>
          </svg>
        </div>
        <h1 className="text-3xl font-bold text-gray-900">Information Retrieval System</h1>
        <p className="text-gray-500 mt-2 text-lg">University Project 2026</p>
        <div className="flex items-center justify-center gap-3 mt-4">
          {["Python 3.13", "FastAPI", "React 18", "Tailwind CSS", "FAISS"].map(t => (
            <span key={t} className="px-3 py-1 bg-gray-100 text-gray-600 rounded-full text-sm font-medium">
              {t}
            </span>
          ))}
        </div>
      </div>

      {/* Architecture */}
      <div className="bg-white border border-gray-200 rounded-2xl p-6 shadow-sm">
        <h2 className="text-lg font-bold text-gray-900 mb-1">SOA Architecture</h2>
        <p className="text-sm text-gray-500 mb-5">6 independent microservices communicating via REST API</p>

        {/* Flow diagram */}
        <div className="flex items-center gap-2 overflow-x-auto pb-2 mb-6">
          <div className="flex-shrink-0 bg-gray-800 text-white rounded-xl px-4 py-3 text-sm font-semibold text-center min-w-[100px]">
            React UI<br/><span className="text-gray-400 text-xs font-normal">:5173</span>
          </div>
          <svg className="w-6 h-6 text-gray-400 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 8l4 4m0 0l-4 4m4-4H3"/>
          </svg>
          <div className="flex-shrink-0 rounded-xl px-4 py-3 text-sm font-semibold text-white text-center min-w-[110px]"
            style={{ backgroundColor: "#6366f1" }}>
            Gateway<br/><span className="text-indigo-200 text-xs font-normal">:8000</span>
          </div>
          <svg className="w-6 h-6 text-gray-400 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 8l4 4m0 0l-4 4m4-4H3"/>
          </svg>
          <div className="flex gap-2 flex-shrink-0">
            {SERVICES.slice(1).map(s => (
              <div key={s.port} className="rounded-xl px-3 py-2 text-xs font-semibold text-white text-center"
                style={{ backgroundColor: s.color }}>
                {s.name.split(" ")[0]}<br/>
                <span className="opacity-75 font-normal">:{s.port}</span>
              </div>
            ))}
          </div>
        </div>

        {/* Service cards */}
        <div className="grid grid-cols-2 gap-3">
          {SERVICES.map(s => (
            <div key={s.port} className="flex items-start gap-3 p-3 rounded-xl border border-gray-100 bg-gray-50">
              <div className="flex-shrink-0 w-8 h-8 rounded-lg flex items-center justify-center text-white text-xs font-bold"
                style={{ backgroundColor: s.color }}>
                {s.port}
              </div>
              <div>
                <p className="font-semibold text-gray-800 text-sm">{s.name}</p>
                <p className="text-gray-500 text-xs mt-0.5">{s.desc}</p>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Retrieval Models */}
      <div className="bg-white border border-gray-200 rounded-2xl p-6 shadow-sm">
        <h2 className="text-lg font-bold text-gray-900 mb-4">Retrieval Models</h2>
        <div className="space-y-2">
          {MODELS.map(m => (
            <div key={m.name} className="flex items-center gap-3 p-3 rounded-xl border border-gray-100 hover:bg-gray-50 transition-colors">
              <span className="flex-shrink-0 w-3 h-3 rounded-full" style={{ backgroundColor: m.color }} />
              <div className="flex-1 min-w-0">
                <span className="font-semibold text-gray-800 text-sm">{m.name}</span>
                <span className="text-gray-500 text-xs ml-2">{m.desc}</span>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Datasets */}
      <div className="bg-white border border-gray-200 rounded-2xl p-6 shadow-sm">
        <h2 className="text-lg font-bold text-gray-900 mb-4">Datasets</h2>
        <div className="grid grid-cols-2 gap-4">
          {DATASETS.map(d => (
            <div key={d.name} className="p-4 rounded-xl border-2 border-gray-100 bg-gray-50">
              <p className="font-bold text-gray-900">{d.name}</p>
              <p className="text-xs text-gray-400 font-mono mt-0.5">{d.id}</p>
              <div className="flex gap-4 mt-3">
                <div>
                  <p className="text-xl font-bold text-blue-600">{d.docs}</p>
                  <p className="text-xs text-gray-500">Documents</p>
                </div>
                <div>
                  <p className="text-xl font-bold text-green-600">{d.queries}</p>
                  <p className="text-xs text-gray-500">Queries + qrels</p>
                </div>
              </div>
              <p className="text-xs text-gray-500 mt-2">{d.desc}</p>
            </div>
          ))}
        </div>
      </div>

      {/* Evaluation Metrics */}
      <div className="bg-white border border-gray-200 rounded-2xl p-6 shadow-sm">
        <h2 className="text-lg font-bold text-gray-900 mb-4">Evaluation Metrics</h2>
        <div className="grid grid-cols-2 gap-3">
          {[
            { name: "MAP",    full: "Mean Average Precision",           color: "#3b82f6" },
            { name: "Recall", full: "Fraction of relevant docs found",  color: "#10b981" },
            { name: "P@10",   full: "Precision at rank 10",             color: "#f59e0b" },
            { name: "nDCG",   full: "Normalized Discounted Cumulative Gain", color: "#8b5cf6" },
          ].map(m => (
            <div key={m.name} className="flex items-center gap-3 p-3 rounded-xl border border-gray-100">
              <span className="text-lg font-black" style={{ color: m.color }}>{m.name}</span>
              <span className="text-sm text-gray-500">{m.full}</span>
            </div>
          ))}
        </div>
      </div>

    </div>
  );
}
