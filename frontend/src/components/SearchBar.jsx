import { useState, useEffect, useRef } from "react";
import { api } from "../api";

export default function SearchBar({ onSearch, loading }) {
  const [query, setQuery] = useState("");
  const [suggestions, setSuggestions] = useState([]);
  const [showSug, setShowSug] = useState(false);
  const debounce = useRef(null);

  useEffect(() => {
    if (query.length < 2) { setSuggestions([]); return; }
    clearTimeout(debounce.current);
    debounce.current = setTimeout(async () => {
      try {
        const data = await api.suggest(query);
        setSuggestions(data.suggestions || []);
        setShowSug(true);
      } catch { setSuggestions([]); }
    }, 300);
  }, [query]);

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!query.trim()) return;
    setShowSug(false);
    onSearch(query.trim());
  };

  const pickSuggestion = (s) => {
    setQuery(s);
    setShowSug(false);
    onSearch(s);
  };

  return (
    <form onSubmit={handleSubmit} className="relative w-full">
      <div className="flex gap-3">
        <div className="relative flex-1">
          <div className="absolute inset-y-0 left-4 flex items-center pointer-events-none">
            <svg className="w-5 h-5 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
            </svg>
          </div>
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onFocus={() => suggestions.length && setShowSug(true)}
            onBlur={() => setTimeout(() => setShowSug(false), 150)}
            placeholder="Enter your search query..."
            className="w-full pl-12 pr-4 py-3.5 text-base border-2 border-gray-200 rounded-xl
                       focus:outline-none focus:border-blue-500 transition-all bg-white shadow-sm"
          />
          {showSug && suggestions.length > 0 && (
            <div className="absolute top-full left-0 right-0 mt-1 bg-white border border-gray-200
                            rounded-xl shadow-lg z-50 overflow-hidden">
              {suggestions.map((s, i) => (
                <button key={i} type="button" onMouseDown={() => pickSuggestion(s)}
                  className="w-full text-left px-4 py-2.5 hover:bg-blue-50 text-sm text-gray-700
                             border-b last:border-0 border-gray-100 flex items-center gap-2">
                  <svg className="w-4 h-4 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
                  </svg>
                  {s}
                </button>
              ))}
            </div>
          )}
        </div>
        <button type="submit" disabled={loading || !query.trim()}
          className="px-8 py-3.5 bg-blue-600 hover:bg-blue-700 text-white font-semibold
                     rounded-xl transition-colors disabled:opacity-50 disabled:cursor-not-allowed
                     shadow-sm flex items-center gap-2 whitespace-nowrap">
          {loading
            ? <><svg className="animate-spin w-4 h-4" fill="none" viewBox="0 0 24 24">
                <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"/>
                <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8z"/>
              </svg> Searching...</>
            : <>Search</>}
        </button>
      </div>
    </form>
  );
}
