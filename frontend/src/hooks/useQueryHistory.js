import { useState, useEffect } from "react";

const KEY = "ir_query_history";
const MAX = 10;

export function useQueryHistory() {
  const [history, setHistory] = useState(() => {
    try { return JSON.parse(localStorage.getItem(KEY) || "[]"); }
    catch { return []; }
  });

  const push = (query, dataset, model) => {
    setHistory(prev => {
      const entry = { query, dataset, model, ts: Date.now() };
      const filtered = prev.filter(h => h.query !== query);
      const next = [entry, ...filtered].slice(0, MAX);
      localStorage.setItem(KEY, JSON.stringify(next));
      return next;
    });
  };

  const clear = () => {
    localStorage.removeItem(KEY);
    setHistory([]);
  };

  return { history, push, clear };
}
