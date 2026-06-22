import { useState, Suspense, lazy } from "react";

const RagView         = lazy(() => import("../components/features/RagView"));
const MultilingualView = lazy(() => import("../components/features/MultilingualView"));

const TABS = [
  {
    id: "rag",
    label: "RAG",
    badge: "AI",
    badgeColor: "bg-purple-100 text-purple-700",
    icon: "M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z",
    desc: "Retrieval-Augmented Generation",
  },
  {
    id: "multilingual",
    label: "Multilingual",
    badge: "50+ langs",
    badgeColor: "bg-blue-100 text-blue-700",
    icon: "M3 5h12M9 3v2m1.048 9.5A18.022 18.022 0 016.412 9m6.088 9h7M11 21l5-10 5 10M12.751 5C11.783 10.77 8.07 15.61 3 18.129",
    desc: "Cross-language retrieval",
  },
];

export default function FeaturesPage() {
  const [activeTab, setActiveTab] = useState("rag");

  return (
    <div className="space-y-5">
      {/* Page header */}
      <div>
        <h1 className="text-xl font-bold text-gray-900">Advanced Features</h1>
        <p className="text-sm text-gray-500 mt-1">
          Additional IR capabilities built on top of the core retrieval engine.
        </p>
      </div>

      {/* Tab cards */}
      <div className="grid grid-cols-2 gap-3">
        {TABS.map((t) => (
          <button key={t.id} onClick={() => setActiveTab(t.id)}
            className={`relative p-3 rounded-2xl border-2 text-left transition-all hover:shadow-sm
              ${activeTab === t.id
                ? "border-blue-500 bg-blue-50 shadow-md shadow-blue-100"
                : "border-gray-200 bg-white hover:border-gray-300"}`}>
            <div className={`inline-flex items-center justify-center w-8 h-8 rounded-xl mb-2
              ${activeTab === t.id ? "bg-blue-600" : "bg-gray-100"}`}>
              <svg className={`w-4 h-4 ${activeTab === t.id ? "text-white" : "text-gray-500"}`}
                fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d={t.icon}/>
              </svg>
            </div>
            <div className={`text-sm font-bold ${activeTab === t.id ? "text-blue-700" : "text-gray-700"}`}>
              {t.label}
            </div>
            <span className={`text-xs px-1.5 py-0.5 rounded-md font-medium ${t.badgeColor}`}>
              {t.badge}
            </span>
          </button>
        ))}
      </div>

      {/* Active tab content */}
      <div className="bg-gray-50 rounded-2xl p-1">
        <Suspense fallback={
          <div className="flex items-center justify-center h-40 text-gray-400 text-sm">Loading…</div>
        }>
          {activeTab === "rag"          && <RagView />}
          {activeTab === "multilingual" && <MultilingualView />}
        </Suspense>
      </div>
    </div>
  );
}
