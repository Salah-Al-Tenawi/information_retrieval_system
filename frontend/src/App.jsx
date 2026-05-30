import { useState, Suspense, lazy } from "react";
import StatusBar from "./components/StatusBar";
import "./index.css";

const SearchPage     = lazy(() => import("./pages/SearchPage"));
const FeaturesPage   = lazy(() => import("./pages/FeaturesPage"));
const EvaluationPage = lazy(() => import("./pages/EvaluationPage"));
const AboutPage      = lazy(() => import("./pages/AboutPage"));

const NAV = [
  {
    id: "search",
    label: "Search",
    icon: "M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z",
  },
  {
    id: "features",
    label: "Features",
    badge: "9",
    icon: "M19 11H5m14 0a2 2 0 012 2v6a2 2 0 01-2 2H5a2 2 0 01-2-2v-6a2 2 0 012-2m14 0V9a2 2 0 00-2-2M5 11V9a2 2 0 012-2m0 0V5a2 2 0 012-2h6a2 2 0 012 2v2M7 7h10",
  },
  {
    id: "evaluation",
    label: "Evaluation",
    icon: "M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z",
  },
  {
    id: "about",
    label: "About",
    icon: "M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z",
  },
];

export default function App() {
  const [page, setPage] = useState("search");

  return (
    <div className="min-h-screen bg-gray-50 flex flex-col">
      {/* Header */}
      <header className="bg-white border-b border-gray-200 sticky top-0 z-40 shadow-sm">
        <div className="max-w-7xl mx-auto px-6 h-14 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-8 h-8 bg-blue-600 rounded-lg flex items-center justify-center">
              <svg className="w-5 h-5 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                  d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
              </svg>
            </div>
            <div>
              <span className="font-bold text-gray-900 text-sm">IR System</span>
              <span className="text-gray-400 text-xs ml-2">2026</span>
            </div>
          </div>

          <nav className="flex items-center gap-1">
            {NAV.map(({ id, label, icon, badge }) => (
              <button key={id} onClick={() => setPage(id)}
                className={`relative flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-colors
                  ${page === id
                    ? "bg-blue-50 text-blue-700"
                    : "text-gray-600 hover:bg-gray-100"}`}>
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d={icon} />
                </svg>
                {label}
                {badge && (
                  <span className="absolute -top-1 -right-1 w-4 h-4 bg-blue-600 text-white text-xs
                                   rounded-full flex items-center justify-center font-bold">
                    {badge}
                  </span>
                )}
              </button>
            ))}
          </nav>

          <StatusBar />
        </div>
      </header>

      {/* Page */}
      <main className="flex-1 max-w-7xl mx-auto w-full px-6 py-6">
        <Suspense fallback={
          <div className="flex items-center justify-center h-64 text-gray-400">Loading…</div>
        }>
          {page === "search"     && <SearchPage />}
          {page === "features"   && <FeaturesPage />}
          {page === "evaluation" && <EvaluationPage />}
          {page === "about"      && <AboutPage />}
        </Suspense>
      </main>

      {/* Footer */}
      <footer className="border-t border-gray-200 bg-white py-3">
        <div className="max-w-7xl mx-auto px-6 flex items-center justify-between text-xs text-gray-400">
          <span>Information Retrieval System — University Project 2026</span>
          <span>Quora · FEVER · 14 microservices</span>
        </div>
      </footer>
    </div>
  );
}
