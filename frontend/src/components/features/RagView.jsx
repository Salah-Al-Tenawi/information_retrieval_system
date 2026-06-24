import { useState, useRef, useEffect } from "react";
import { api } from "../../api";

const DATASETS = ["quora", "touche", "demo"];

// A chat-style RAG interface: questions and generated answers accumulate
// as a conversation thread, satisfying the "chat interface" requirement.
export default function RagView() {
  const [messages, setMessages] = useState([]);   // {role, text, sources?, method?, num_sources?}
  const [input, setInput]       = useState("");
  const [dataset, setDataset]   = useState("quora");
  const [model, setModel]       = useState("bm25");
  const [topK, setTopK]         = useState(5);
  const [loading, setLoading]   = useState(false);
  const [openSources, setOpenSources] = useState({});  // message index -> bool
  const threadRef = useRef(null);

  // Auto-scroll to the latest message.
  useEffect(() => {
    threadRef.current?.scrollTo({ top: threadRef.current.scrollHeight, behavior: "smooth" });
  }, [messages, loading]);

  const send = async (e) => {
    e.preventDefault();
    const q = input.trim();
    if (!q || loading) return;

    const userMsg = { role: "user", text: q };
    setMessages(prev => [...prev, userMsg]);
    setInput("");
    setLoading(true);

    try {
      const data = await api.ragQuery(q, dataset, model, topK);
      setMessages(prev => [...prev, {
        role: "assistant",
        text: data.answer || "No answer generated.",
        sources: data.sources || [],
        method: data.method,
        num_sources: data.num_sources ?? (data.sources?.length || 0),
      }]);
    } catch (err) {
      setMessages(prev => [...prev, { role: "assistant", text: `⚠️ ${err.message}`, error: true }]);
    } finally {
      setLoading(false);
    }
  };

  const clearChat = () => { setMessages([]); setOpenSources({}); };
  const toggleSources = (i) => setOpenSources(prev => ({ ...prev, [i]: !prev[i] }));

  return (
    <div className="space-y-4">
      <div className="flex items-start justify-between">
        <div>
          <h2 className="text-lg font-bold text-gray-900">RAG Chat</h2>
          <p className="text-sm text-gray-500 mt-1">
            Ask questions — answers are generated from documents retrieved out of the selected dataset.
          </p>
        </div>
        {messages.length > 0 && (
          <button onClick={clearChat}
            className="text-xs text-gray-500 border border-gray-300 rounded-lg px-3 py-1.5 hover:bg-gray-50">
            Clear chat
          </button>
        )}
      </div>

      {/* Settings bar */}
      <div className="flex gap-3 flex-wrap bg-gray-50 border border-gray-200 rounded-xl p-3">
        <label className="text-xs text-gray-600 flex items-center gap-1.5">
          Dataset
          <select value={dataset} onChange={(e) => setDataset(e.target.value)}
            className="border border-gray-300 rounded-lg px-2 py-1 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500">
            {DATASETS.map(d => <option key={d} value={d}>{d}</option>)}
          </select>
        </label>
        <label className="text-xs text-gray-600 flex items-center gap-1.5">
          Retrieval
          <select value={model} onChange={(e) => setModel(e.target.value)}
            className="border border-gray-300 rounded-lg px-2 py-1 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500">
            <option value="bm25">BM25</option>
            <option value="tfidf">TF-IDF</option>
            <option value="bert">BERT</option>
          </select>
        </label>
        <label className="text-xs text-gray-600 flex items-center gap-1.5">
          Sources
          <select value={topK} onChange={(e) => setTopK(+e.target.value)}
            className="border border-gray-300 rounded-lg px-2 py-1 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500">
            {[3,5,7,10].map(k => <option key={k} value={k}>{k}</option>)}
          </select>
        </label>
      </div>

      {/* Conversation thread */}
      <div ref={threadRef}
        className="bg-white border border-gray-200 rounded-2xl p-4 shadow-sm h-[26rem] overflow-y-auto space-y-4">
        {messages.length === 0 && !loading && (
          <div className="h-full flex flex-col items-center justify-center text-center text-gray-400">
            <div className="w-12 h-12 bg-blue-50 rounded-2xl flex items-center justify-center mb-3">
              <svg className="w-6 h-6 text-blue-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                  d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.86 9.86 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z"/>
              </svg>
            </div>
            <p className="text-sm">Start the conversation — e.g. “What causes climate change?”</p>
          </div>
        )}

        {messages.map((m, i) => (
          m.role === "user" ? (
            <div key={i} className="flex justify-end">
              <div className="max-w-[80%] bg-blue-600 text-white rounded-2xl rounded-br-sm px-4 py-2.5 text-sm">
                {m.text}
              </div>
            </div>
          ) : (
            <div key={i} className="flex justify-start">
              <div className={`max-w-[85%] rounded-2xl rounded-bl-sm px-4 py-3 text-sm border
                ${m.error ? "bg-red-50 border-red-200 text-red-700"
                          : "bg-gradient-to-br from-blue-50 to-indigo-50 border-blue-200 text-gray-800"}`}>
                {!m.error && (
                  <div className="flex items-center gap-2 mb-1.5">
                    <span className="text-xs font-bold text-blue-800">Answer</span>
                    {m.method && (
                      <span className="text-[10px] text-blue-500 bg-blue-100 px-2 py-0.5 rounded-full">
                        via {m.method}
                      </span>
                    )}
                  </div>
                )}
                <p className="leading-relaxed">{m.text}</p>

                {m.sources?.length > 0 && (
                  <div className="mt-2">
                    <button onClick={() => toggleSources(i)}
                      className="text-xs text-blue-600 hover:underline font-medium">
                      {openSources[i] ? "▾ Hide" : "▸ Show"} {m.num_sources} source{m.num_sources === 1 ? "" : "s"}
                    </button>
                    {openSources[i] && (
                      <div className="mt-2 space-y-2">
                        {m.sources.map((src, j) => (
                          <div key={src.doc_id || j} className="flex gap-2 p-2 bg-white/70 rounded-lg border border-blue-100">
                            <span className="w-5 h-5 bg-gray-200 rounded-full flex items-center justify-center
                                             text-[10px] font-bold text-gray-600 flex-shrink-0 mt-0.5">{j+1}</span>
                            <div className="min-w-0">
                              <p className="text-xs font-medium text-gray-900 truncate">{src.title || src.doc_id}</p>
                              {src.snippet && <p className="text-[11px] text-gray-500 mt-0.5 line-clamp-2">{src.snippet}</p>}
                              {src.score != null && <span className="text-[10px] text-gray-400">score: {src.score.toFixed(4)}</span>}
                            </div>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                )}
              </div>
            </div>
          )
        ))}

        {loading && (
          <div className="flex justify-start">
            <div className="bg-gray-100 rounded-2xl rounded-bl-sm px-4 py-3">
              <div className="flex gap-1">
                <span className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: "0ms" }} />
                <span className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: "150ms" }} />
                <span className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: "300ms" }} />
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Input bar */}
      <form onSubmit={send} className="flex gap-2">
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Type your question…"
          className="flex-1 border border-gray-300 rounded-xl px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
        />
        <button type="submit" disabled={loading || !input.trim()}
          className="px-6 py-2.5 bg-blue-600 text-white rounded-xl text-sm font-semibold hover:bg-blue-700
                     disabled:opacity-50 disabled:cursor-not-allowed transition-colors">
          Send
        </button>
      </form>
    </div>
  );
}
