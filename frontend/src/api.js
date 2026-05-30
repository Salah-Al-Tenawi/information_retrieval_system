const BASE = import.meta.env.VITE_GATEWAY_URL || "http://localhost:8000";

async function post(path, body) {
  const res = await fetch(`${BASE}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || `HTTP ${res.status}`);
  }
  return res.json();
}

async function del(path) {
  const res = await fetch(`${BASE}${path}`, { method: "DELETE" });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

async function get(path, params = {}) {
  const qs = new URLSearchParams(params).toString();
  const res = await fetch(`${BASE}${path}${qs ? "?" + qs : ""}`);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

export const api = {
  // ── Core ──────────────────────────────────────────────────────────────────
  health: () => get("/health"),

  search: (params) => post("/search/", params),

  suggest: (prefix, top_k = 5) => get("/search/suggest", { prefix, top_k }),

  buildIndex: (dataset) => post(`/index/build/${dataset}`, {}),

  indexStats: (dataset) => get(`/index/stats/${dataset}`),

  availableModels: (dataset) => get(`/index/available/${dataset}`),

  evaluate: (model, dataset, results_per_query, qrels) =>
    post("/evaluate/", { model, dataset, results_per_query, qrels }),

  compareModels: (evaluations) => post("/evaluate/compare", evaluations),

  clusterResults: (doc_ids, dataset, max_clusters = 6) =>
    post("/cluster/results", { doc_ids, dataset, max_clusters }),

  evaluationReport: () => get("/evaluate/report"),

  // ── LTR ──────────────────────────────────────────────────────────────────
  ltrRank: (query, dataset, results) =>
    post("/ltr/rank", { query, dataset, results }),

  ltrModels: () => get("/ltr/models"),

  // ── Personalization ───────────────────────────────────────────────────────
  personalizationRecord: (user_id, query, clicked_doc_id = null, clicked_snippet = null) =>
    post("/personalization/record", { user_id, query, clicked_doc_id, clicked_snippet }),

  personalizationRerank: (user_id, results, top_k = 10) =>
    post("/personalization/rerank", { user_id, results, top_k }),

  personalizationProfile: (user_id) => get(`/personalization/profile/${user_id}`),

  personalizationClear: (user_id) => del(`/personalization/profile/${user_id}`),

  // ── RAG ───────────────────────────────────────────────────────────────────
  ragQuery: (query, dataset, model = "bm25", top_k = 5) =>
    post("/rag/query", { query, dataset, model, top_k }),

  ragContext: (query, dataset, model = "bm25", top_k = 5) =>
    post("/rag/context", { query, dataset, model, top_k }),

  ragStatus: () => get("/rag/status"),

  // ── Agents ────────────────────────────────────────────────────────────────
  agentSearch: (query, dataset, strategy = "auto", model = "bm25", top_k = 10) =>
    post("/agents/search", { query, dataset, strategy, model, top_k }),

  agentPlan: (query, dataset, strategy = "auto") =>
    post("/agents/plan", { query, dataset, strategy, model: "bm25", top_k: 10 }),

  agentHistory: (limit = 20) => get("/agents/history", { limit }),

  // ── Multilingual ─────────────────────────────────────────────────────────
  multilingualSearch: (query, dataset, top_k = 10) =>
    post("/multilingual/search", { query, dataset, top_k }),

  multilingualLanguages: () => get("/multilingual/languages"),

  // ── Topics ────────────────────────────────────────────────────────────────
  topicsDetect: (text, dataset, top_topics = 3) =>
    post("/topics/detect", { text, dataset, top_topics }),

  topicsGet: (dataset) => get(`/topics/${dataset}`),

  // ── Crawling ──────────────────────────────────────────────────────────────
  crawlStart: (seed_url, max_pages = 20, max_depth = 2, same_domain = true, dataset_name = "crawled") =>
    post("/crawl/start", { seed_url, max_pages, max_depth, same_domain, dataset_name }),

  crawlStatus: (job_id) => get(`/crawl/status/${job_id}`),

  crawlResults: (job_id, limit = 20) => get(`/crawl/results/${job_id}`, { limit }),

  crawlJobs: () => get("/crawl/jobs"),

  crawlIndex: (job_id) => post(`/crawl/index/${job_id}`, {}),

  // ── Distributed IR ────────────────────────────────────────────────────────
  distributedSearch: (query, dataset, model = "bm25", top_k = 10, fusion = "rrf") =>
    post("/distributed/search", { query, dataset, model, top_k, fusion }),

  distributedShards: () => get("/distributed/shards"),
};
