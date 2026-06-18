import { useState, useEffect, useRef } from "react";
import { api } from "../../api";

const STATUS_COLOR = {
  queued:  "text-yellow-600 bg-yellow-50 border-yellow-200",
  running: "text-blue-600 bg-blue-50 border-blue-200",
  done:    "text-green-600 bg-green-50 border-green-200",
  error:   "text-red-600 bg-red-50 border-red-200",
};

export default function CrawlingView() {
  const [seedUrl, setSeedUrl]       = useState("https://books.toscrape.com/");
  const [maxPages, setMaxPages]     = useState(10);
  const [maxDepth, setMaxDepth]     = useState(1);
  const [sameDomain, setSameDomain] = useState(true);
  const [datasetName, setDatasetName] = useState("crawled");
  const [activeJob, setActiveJob]   = useState(null);
  const [jobs, setJobs]             = useState([]);
  const [results, setResults]       = useState(null);
  const [loading, setLoading]       = useState(false);
  const [error, setError]           = useState(null);
  const [indexing, setIndexing]     = useState(false);
  const pollRef = useRef(null);

  // Load existing jobs on mount
  useEffect(() => {
    api.crawlJobs().then(data => setJobs(Array.isArray(data) ? data : [])).catch(() => {});
    return () => clearInterval(pollRef.current);
  }, []);

  const startPolling = (job_id) => {
    pollRef.current = setInterval(async () => {
      try {
        const status = await api.crawlStatus(job_id);
        setActiveJob(status);
        setJobs(prev => {
          const idx = prev.findIndex(j => j.job_id === job_id);
          if (idx >= 0) { const n = [...prev]; n[idx] = status; return n; }
          return [status, ...prev];
        });
        if (status.status === "done" || status.status === "error") {
          clearInterval(pollRef.current);
        }
      } catch {}
    }, 2000);
  };

  const handleStart = async (e) => {
    e.preventDefault();
    if (!seedUrl.trim()) return;
    setLoading(true);
    setError(null);
    setResults(null);
    try {
      const job = await api.crawlStart(seedUrl, maxPages, maxDepth, sameDomain, datasetName);
      setActiveJob(job);
      setJobs(prev => [job, ...prev]);
      startPolling(job.job_id);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleViewResults = async (job_id) => {
    try {
      const data = await api.crawlResults(job_id, 20);
      setResults(data);
    } catch (err) {
      setError(err.message);
    }
  };

  const handleIndex = async (job_id) => {
    setIndexing(true);
    try {
      await api.crawlIndex(job_id);
      alert("Documents indexed successfully!");
    } catch (err) {
      setError(err.message);
    } finally {
      setIndexing(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-lg font-bold text-gray-900">Web Crawling</h2>
        <p className="text-sm text-gray-500 mt-1">
          Crawl web pages, save the collected data to disk, and optionally index it as a new dataset.
        </p>
      </div>

      {/* Start crawl form */}
      <form onSubmit={handleStart} className="bg-white border border-gray-200 rounded-2xl p-5 shadow-sm space-y-4">
        <div>
          <label className="block text-xs font-semibold text-gray-500 uppercase tracking-wide mb-1">Seed URL</label>
          <input type="url" value={seedUrl} onChange={(e) => setSeedUrl(e.target.value)}
            placeholder="https://example.com"
            className="w-full border border-gray-300 rounded-xl px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"/>
        </div>

        <div className="grid grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-semibold text-gray-500 uppercase tracking-wide mb-1">
              Max Pages: <span className="text-blue-600">{maxPages}</span>
            </label>
            <input type="range" min="5" max="100" step="5" value={maxPages}
              onChange={(e) => setMaxPages(+e.target.value)} className="w-full accent-blue-600"/>
          </div>
          <div>
            <label className="block text-xs font-semibold text-gray-500 uppercase tracking-wide mb-1">
              Max Depth: <span className="text-blue-600">{maxDepth}</span>
            </label>
            <input type="range" min="1" max="3" step="1" value={maxDepth}
              onChange={(e) => setMaxDepth(+e.target.value)} className="w-full accent-blue-600"/>
          </div>
        </div>

        <div className="flex gap-4 items-center flex-wrap">
          <div>
            <label className="block text-xs font-semibold text-gray-500 uppercase tracking-wide mb-1">Dataset Name</label>
            <input type="text" value={datasetName} onChange={(e) => setDatasetName(e.target.value)}
              className="border border-gray-300 rounded-lg px-3 py-1.5 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"/>
          </div>
          <label className="flex items-center gap-2 cursor-pointer mt-4">
            <input type="checkbox" checked={sameDomain} onChange={(e) => setSameDomain(e.target.checked)}
              className="rounded accent-blue-600 w-4 h-4"/>
            <span className="text-sm text-gray-600">Same domain only</span>
          </label>
          <button type="submit" disabled={loading}
            className="mt-4 px-6 py-2 bg-blue-600 text-white rounded-xl text-sm font-semibold hover:bg-blue-700
                       disabled:opacity-50 transition-colors">
            {loading ? "Starting…" : "Start Crawl"}
          </button>
        </div>
      </form>

      {error && <div className="bg-red-50 border border-red-200 rounded-xl p-4 text-sm text-red-700">{error}</div>}

      {/* Active job status */}
      {activeJob && (
        <div className={`border rounded-2xl p-4 ${STATUS_COLOR[activeJob.status] || ""}`}>
          <div className="flex items-center justify-between">
            <div>
              <span className="text-sm font-bold">Job {activeJob.job_id}</span>
              <span className={`ml-2 px-2 py-0.5 rounded-full text-xs font-semibold border ${STATUS_COLOR[activeJob.status]}`}>
                {activeJob.status}
              </span>
            </div>
            <span className="text-sm">{activeJob.crawled} / {activeJob.total || maxPages} pages</span>
          </div>
          {activeJob.status === "running" && (
            <div className="mt-2 h-1.5 bg-white bg-opacity-50 rounded-full overflow-hidden">
              <div className="h-full bg-blue-500 rounded-full transition-all duration-500"
                style={{ width: `${Math.min(100, (activeJob.crawled / maxPages) * 100)}%` }}/>
            </div>
          )}
          {activeJob.status === "done" && (
            <>
              <div className="flex gap-2 mt-3">
                <button onClick={() => handleViewResults(activeJob.job_id)}
                  className="px-3 py-1.5 bg-white border border-green-300 text-green-700 rounded-lg text-xs font-semibold hover:bg-green-50">
                  View Results
                </button>
                <button onClick={() => handleIndex(activeJob.job_id)} disabled={indexing}
                  className="px-3 py-1.5 bg-green-600 text-white rounded-lg text-xs font-semibold hover:bg-green-700 disabled:opacity-50">
                  {indexing ? "Indexing…" : "Index Documents"}
                </button>
              </div>
              {activeJob.saved_file && (
                <p className="text-xs mt-2 text-gray-600 break-all">
                  💾 Saved to disk: <span className="font-mono">{activeJob.saved_file}</span>
                </p>
              )}
            </>
          )}
        </div>
      )}

      {/* Crawled documents */}
      {results && (
        <div className="bg-white border border-gray-200 rounded-2xl p-5 shadow-sm">
          <h3 className="text-xs font-bold text-gray-500 uppercase tracking-wide mb-3">
            Crawled Documents ({results.total})
          </h3>
          <div className="space-y-3 max-h-80 overflow-y-auto">
            {results.docs?.map((doc) => (
              <div key={doc.doc_id} className="p-3 bg-gray-50 rounded-xl">
                <p className="text-sm font-medium text-blue-700 hover:underline truncate">
                  <a href={doc.url} target="_blank" rel="noreferrer">{doc.title || doc.url}</a>
                </p>
                <p className="text-xs text-gray-400 mt-0.5 truncate">{doc.url}</p>
                {doc.text && <p className="text-xs text-gray-500 mt-1 line-clamp-2">{doc.text}</p>}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
