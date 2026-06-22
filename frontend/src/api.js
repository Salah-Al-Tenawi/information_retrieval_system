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

  evaluationReport: () => get("/evaluate/report"),

  // ── LTR ──────────────────────────────────────────────────────────────────
  ltrRank: (query, dataset, results) =>
    post("/ltr/rank", { query, dataset, results }),

  ltrModels: () => get("/ltr/models"),

  // ── RAG ───────────────────────────────────────────────────────────────────
  ragQuery: (query, dataset, model = "bm25", top_k = 5) =>
    post("/rag/query", { query, dataset, model, top_k }),

  ragContext: (query, dataset, model = "bm25", top_k = 5) =>
    post("/rag/context", { query, dataset, model, top_k }),

  ragStatus: () => get("/rag/status"),

  // ── Multilingual ─────────────────────────────────────────────────────────
  multilingualSearch: (query, dataset, top_k = 10) =>
    post("/multilingual/search", { query, dataset, top_k }),

  multilingualLanguages: () => get("/multilingual/languages"),
};
