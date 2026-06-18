# تقرير مشروع نظام استرجاع المعلومات

## Information Retrieval System — 2026

---

**المادة:** استرجاع المعلومات — Information Retrieval
**مدرّس النظري:** د. أُبي صندوق
**مدرّسو العملي:** م. مروة الداية · م. سليمى المحايري
**تاريخ التسليم:** 7 / 3 / 2026
**لغة العمل:** Python

---

## توزيع العمل بين أعضاء المجموعة

| العضو | المهمة |
|-------|--------|
| العضو 1 | تحميل البيانات · خدمة المعالجة المسبقة (:8001) |
| العضو 2 | خدمة الفهرسة + قاعدة بيانات الوثائق MongoDB (:8002) |
| العضو 3 | نماذج الاسترجاع المتفرقة — TF-IDF · BM25 (:8003) |
| العضو 4 | نماذج الاسترجاع الكثيفة والهجينة — BERT · Word2Vec · Hybrid (:8003) |
| العضو 5 | بوّابة الـ API · خدمة الترتيب والتقييم (:8000, :8004) |
| العضو 6 | تحسين الاستعلام · واجهة المستخدم (:8005, :5173) |
| العضو 7 | الميزات الإضافية (:8006–:8014) |

> **طريقة قراءة التقرير:** كل بند مكتوب بالصيغة: **الفكرة** ثم **طريقة التنفيذ** ثم **مقطع الكود** المنفِّذ له (مع اسم الملف للرجوع/لقطة الشاشة).

---

## الفهرس

1. وصف مجموعات البيانات
2. معمارية النظام (SOA)
3. تخزين الوثائق في قاعدة بيانات (MongoDB)
4. المعالجة المسبقة للبيانات
5. الفهرسة (Indexing)
6. تمثيل الوثائق (TF-IDF · BM25 · Embedding · Hybrid)
7. معالجة الاستعلام
8. تحسين الاستعلام (Query Refinement)
9. المطابقة وترتيب النتائج + القراءة بالـ ID
10. تقييم النظام
11. الميزات الإضافية
12. واجهة المستخدم
13. التشغيل بدون إنترنت (Offline)
14. الخاتمة والمراجع

---

## 1. وصف مجموعات البيانات

بُني النظام على **مجموعتَي بيانات** من معيار [ir-datasets](https://ir-datasets.com) — كما يشترط المشروع (مجموعتان لا واحدة، وكلٌّ منها > 200K وثيقة، وتحوي qrels واستعلامات اختبار).

| الخاصية | Quora | FEVER |
|---|---|---|
| المعرّف | `beir/quora/test` | `beir/fever/test` |
| عدد الوثائق المفهرسة | **522,931** | **250,000** (عيّنة من 5.4M) |
| نوع المحتوى | أسئلة وأجوبة | ادعاءات للتحقق من وقائع |
| qrels / استعلامات اختبار | ✅ | ✅ |
| نوع الصلة | ثنائي (0/1) | ثنائي (0/1) |

**منهجية عيّنة FEVER:** المجموعة الكاملة 5.4M وثيقة. لضمان تقييم سليم، فُهرست أولاً **كل** الوثائق المحكَّمة في qrels ثم استُكملت العيّنة إلى 250K — وإلا انهارت مقاييس التقييم إلى ~0.

> مجموعة **Antique ممنوعة** بموجب المتطلبات ولم تُستخدم.

---

## 2. معمارية النظام (SOA — Service-Oriented Architecture)

**الفكرة:** تقسيم النظام إلى خدمات مستقلة، كلٌّ مسؤولة عن مهمة واحدة، قابلة للتشغيل والاختبار منفصلةً، تتواصل عبر **HTTP REST** فقط من خلال بوّابة (Gateway).

**طريقة التنفيذ:** 15 خدمة FastAPI مستقلة + واجهة React. كل خدمة لها `main.py` و`requirements.txt` و`Dockerfile` خاص بها، وتُشغَّل بـ `uvicorn main:app`.

| الخدمة | المنفذ | المسؤولية |
|---|---|---|
| Gateway | 8000 | تنسيق الطلبات بين الخدمات |
| Preprocessing | 8001 | تطبيع/تجذير النصوص |
| Indexing | 8002 | الفهارس + قاعدة بيانات الوثائق |
| Retrieval | 8003 | نماذج الاسترجاع الستة |
| Ranking & Evaluation | 8004 | الترتيب والمقاييس |
| Query Refinement | 8005 | تصحيح/توسيع الاستعلام |
| Clustering · Multilingual · Topic · Personalization · LTR · Crawling · Distributed · RAG · Agents | 8006–8014 | الميزات الإضافية |

**طريقة التواصل (مثال من بوّابة الـ API):** الخدمات لا تستدعي بعضها مباشرة، بل عبر طلبات HTTP غير متزامنة:

```python
# services/gateway/routers/search.py
resp = await client.post(
    f"{RETRIEVAL_URL}/search",
    json={"query": processed_query, "dataset": req.dataset,
          "model": req.model, "top_k": req.top_k},
    timeout=30.0,
)
```

> المخطط المعماري الكامل في `docs/architecture.md`.

---

## 3. تخزين الوثائق في قاعدة بيانات (MongoDB)

**الفكرة:** نواتج المعالجة والفهرسة تُحفظ ملفاتٍ، أمّا **النص الأصلي (غير المنضّف) للوثائق فيُخزَّن في قاعدة بيانات**، ويُقرأ **بالـ ID** لحظة الاستعلام عند عرض أعلى النتائج — لقراءة سريعة ولعرض الوثيقة الأصلية لا المعالَجة.

**طريقة التنفيذ:** صنف `MongoDocumentStore` يخزّن كل مجموعة في collection (`docs_<dataset>`)، حيث `_id = doc_id`، والحقل `text` هو النص الأصلي. القراءة الدفعية بالـ ID تتم بجولة واحدة عبر `$in`.

```python
# services/indexing/indexes/mongo_document_store.py
class MongoDocumentStore:
    def __init__(self, dataset, uri=None, db_name=None):
        from pymongo import MongoClient
        self._client = MongoClient(uri or "mongodb://localhost:27017",
                                   serverSelectionTimeoutMS=3000)
        self._client.admin.command("ping")
        self._col = self._client[db_name or "ir_system"][f"docs_{dataset}"]

    def add_many(self, docs):                       # كتابة دفعية (upsert)
        from pymongo import ReplaceOne
        ops = [ReplaceOne({"_id": d["doc_id"]},
                          {"_id": d["doc_id"], "text": d["text"], "title": d.get("title","")},
                          upsert=True) for d in docs]
        if ops: self._col.bulk_write(ops, ordered=False)

    def get_many(self, doc_ids):                    # قراءة بالـ ID لأعلى K وثيقة
        cur = self._col.find({"_id": {"$in": list(doc_ids)}})
        return {d["_id"]: {"text": d.get("text",""), "title": d.get("title","")} for d in cur}
```

تُحمَّل الوثائق إلى القاعدة عبر سكربت الترحيل `data/migrate_to_mongo.py`، ويختار النظام الواجهة الخلفية عبر متغيّر بيئة (`DOC_STORE_BACKEND=mongo`، مع رجوع آمن لملف `store.pkl` إن تعذّر الاتصال):

```python
# services/indexing/main.py
DOC_STORE_BACKEND = os.getenv("DOC_STORE_BACKEND", "mongo").lower()

def _make_store(dataset):
    if DOC_STORE_BACKEND == "mongo":
        try:
            from indexes.mongo_document_store import MongoDocumentStore
            return MongoDocumentStore(dataset)
        except Exception as e:
            logger.warning(f"[{dataset}] MongoDB unavailable ({e}); using pickle store")
    return DocumentStore()
```

---

## 4. المعالجة المسبقة للبيانات (Pre-Processing)

**الفكرة:** توحيد تمثيل النصوص قبل الفهرسة، وتطبيق **نفس** المعالجة على الاستعلام لاحقاً لضمان التوافق.

**طريقة التنفيذ:** pipeline قابل للتهيئة يطبّق الخطوات بالترتيب: تطبيع → إزالة كلمات التوقف → تجذير (Porter/Snowball) أو إرجاع للجذر (Lemmatization).

```python
# services/preprocessing/processors/pipeline.py
class PreprocessingPipeline:
    def __init__(self, use_stemming=True, use_lemmatization=False, stemmer_algo="porter"):
        self._steps = [Normalizer(), StopwordRemover()]
        if use_lemmatization:
            self._steps.append(Lemmatizer())
        elif use_stemming:
            self._steps.append(Stemmer(algorithm=stemmer_algo))

    def process(self, text: str) -> str:
        for step in self._steps:
            text = step.process(text)
        return text
```

---

## 5. الفهرسة (Indexing)

**الفكرة:** بناء فهرس مقلوب (Inverted Index) مناسب لكل مجموعة لاسترجاع الوثائق بسرعة وكفاءة.

**طريقة التنفيذ:** يربط كل مصطلح بقائمة أزواج `(doc_id, term_frequency)`، ويُبنى تزايُدياً ويُحفظ كملف. تُبنى بجانبه فهارس TF-IDF وBM25 ومتجهات FAISS/Word2Vec.

```python
# services/indexing/indexes/inverted_index.py
class InvertedIndex(BaseIndex):
    def add(self, doc_id: str, text: str) -> None:
        tokens = text.split()
        self._doc_lengths[doc_id] = len(tokens)
        freq = defaultdict(int)
        for token in tokens:
            freq[token] += 1
        for term, tf in freq.items():
            self._index[term].append((doc_id, tf))
```

---

## 6. تمثيل الوثائق

طُبِّقت **كل** طرق التمثيل المطلوبة. جميع النماذج ترث `BaseRetriever` وتُرجع `RetrievalResult(doc_id, score, rank)`.

### 6.1 VSM — TF-IDF

**الفكرة:** تمثيل النصوص متجهاتٍ TF-IDF، والمطابقة بـ **تشابه جيب التمام (Cosine Similarity)**.

```python
# services/retrieval/retrievers/vsm_tfidf.py
class VSMRetriever(BaseRetriever):
    def retrieve(self, query, top_k=10):
        q_vec = self._vectorizer.transform([query])
        scores = cosine_similarity(q_vec, self._matrix).flatten()
        top_indices = np.argsort(scores)[::-1][:top_k]
        return [RetrievalResult(self._doc_ids[i], float(scores[i]), r+1)
                for r, i in enumerate(top_indices) if scores[i] > 0]
```

### 6.2 BM25 (النموذج الاحتمالي)

**الفكرة:** ترتيب احتمالي مع إمكانية **تغيير المعاملات `k1` و`b` حسب الاستعلام وقت التنفيذ** (متاح من واجهة المستخدم).

```python
# services/retrieval/retrievers/bm25_retriever.py
class BM25Retriever(BaseRetriever):
    def update_params(self, k1, b):                  # إعادة بناء عند تغيير المعاملات
        if k1 != self._k1 or b != self._b:
            self._k1, self._b = k1, b
            self._bm25 = BM25Okapi(self._tokenized_docs, k1=k1, b=b)

    def retrieve(self, query, top_k=10, k1=None, b=None):
        if k1 is not None or b is not None:
            self.update_params(k1 or self._k1, b or self._b)
        scores = self._bm25.get_scores(query.split())
        top = np.argsort(scores)[::-1][:top_k]
        return [RetrievalResult(self._doc_ids[i], float(scores[i]), r+1)
                for r, i in enumerate(top) if scores[i] > 0]
```

### 6.3 التمثيل الكثيف (Embedding) — BERT + Word2Vec

**الفكرة:** تمثيل دلالي بالمتجهات الكثيفة. BERT عبر `sentence-transformers` مع فهرس **FAISS** للبحث السريع، إضافةً إلى Word2Vec.

```python
# services/retrieval/retrievers/embedding/bert.py
class BERTRetriever(BaseRetriever):
    def retrieve(self, query, top_k=10):
        q_vec = self.encode(query).reshape(1, -1)        # تطبيع + ترميز
        scores, indices = self._index.search(q_vec, top_k)   # بحث FAISS
        return [RetrievalResult(self._doc_ids[i], float(scores[0][r]), r+1)
                for r, i in enumerate(indices[0]) if i != -1]
```

### 6.4 التمثيل الهجين — تسلسلي (Serial)

**الفكرة:** نموذج أول يُنتج المرشّحين، ونموذج ثانٍ يُعيد ترتيبهم (BM25 → إعادة ترتيب بـ BERT).

```python
# services/retrieval/retrievers/hybrid/serial.py
class HybridSerialRetriever(BaseRetriever):
    def retrieve(self, query, top_k=10):
        candidates = self._first.retrieve(query, top_k=self._candidate_k)
        if hasattr(self._second, "rerank"):
            return self._second.rerank(query, candidates, top_k=top_k)
        ...
```

### 6.5 التمثيل الهجين — متوازي (Parallel) + دمج النتائج

**الفكرة:** تشغيل عدة نماذج **بالتوازي** ودمج قوائمها بطرق دمج (Fusion) — افتراضياً **Reciprocal Rank Fusion (RRF)** أو الدمج الخطّي. يضمّ نوعَي Embedding (BERT + Word2Vec) معاً.

```python
# services/retrieval/retrievers/hybrid/parallel.py
class HybridParallelRetriever(BaseRetriever):
    def retrieve(self, query, top_k=10):
        all_results = [r.retrieve(query, top_k=top_k*2) for r in self._retrievers]
        if self._fusion == "linear":
            return linear_combination(all_results, weights=self._weights, top_k=top_k)
        return reciprocal_rank_fusion(all_results)[:top_k]
```

```python
# services/retrieval/retrievers/hybrid/fusion.py — حساب الدرجة النهائية (Scoring)
def reciprocal_rank_fusion(results_list, k=60):
    scores = {}
    for results in results_list:
        for r in results:
            scores[r.doc_id] = scores.get(r.doc_id, 0.0) + 1.0 / (k + r.rank)
    ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)
    return [RetrievalResult(doc_id, s, i+1) for i, (doc_id, s) in enumerate(ranked)]
```

> يُطبَّق الهجين **مرّتين** (تسلسلي + متوازي) وكلاهما قابل للاختيار من واجهة المستخدم.

---

## 7. معالجة الاستعلام (Query Processing)

**الفكرة:** يُعالَج الاستعلام بـ **نفس** تقنيات معالجة الوثائق ويُمثَّل بنفس الطريقة لضمان التوافق بين الاستعلام والوثائق.

**طريقة التنفيذ:** قبل الاسترجاع، تستدعي البوّابة خدمة المعالجة المسبقة على نص الاستعلام (نفس التطبيع/التجذير المطبَّق على الوثائق):

```python
# services/gateway/routers/search.py
processed_query = await _preprocess(
    client, query, req.use_stemming, req.use_lemmatization
)
resp = await client.post(f"{RETRIEVAL_URL}/search",
                         json={"query": processed_query, ...})
```

---

## 8. تحسين الاستعلام (Query Refinement)

**الفكرة:** زيادة دقّة النتائج عبر تصحيح الاستعلام إملائياً، توسيعه بالمرادفات، واقتراح استعلامات من سجل البحث.

```python
# services/query_refinement/main.py
@app.post("/refine", response_model=RefineResponse)
def refine(req: RefineRequest):
    query, corrections = req.query, []
    if req.correct_spelling:
        corrections = _spell_checker.misspelled(query)
        query = _spell_checker.correct(query)
    if req.expand_synonyms:
        query = _expander.expand(query)          # توسيع بالمرادفات (WordNet)
    if req.record_history:
        _suggester.record(req.query)             # لاقتراحات لاحقة
    return RefineResponse(original=req.query, refined=query,
                          corrections=corrections, expanded=req.expand_synonyms)
```

---

## 9. المطابقة وترتيب النتائج + القراءة بالـ ID

**الفكرة:** بعد أن تُرجع النماذج أعلى K معرّفاً (doc_id) ودرجات تشابه، تُقرأ الوثائق **الأصلية بالـ ID من قاعدة البيانات** لعرضها — وهذا هو فصل "الترتيب" عن "جلب النص".

**طريقة التنفيذ:** نماذج الاسترجاع لا تحمل النص؛ تُرجع `doc_id + score + rank` فقط. ثم تُثري البوّابة النتائج بقراءة دفعية بالـ ID من خدمة الفهرسة (المدعومة بـ MongoDB):

```python
# services/gateway/routers/search.py
async def _enrich_results(client, dataset, results):
    doc_ids = [r["doc_id"] for r in results]
    resp = await client.post(f"{INDEXING_URL}/documents/batch",
                             params={"dataset": dataset}, json=doc_ids)
    docs = {d["doc_id"]: d for d in resp.json()}     # قراءة بالـ ID من DB
    for r in results:
        info = docs.get(r["doc_id"], {})
        r["title"]   = info.get("title", r["doc_id"])
        r["snippet"] = info.get("snippet", "")        # النص الأصلي (غير منضّف)
    return results
```

---

## 10. تقييم النظام

**الفكرة:** قياس جودة الاسترجاع بمقاييس IR القياسية **لكل نموذج ولكل مجموعة**، **قبل وبعد** الميزات الإضافية.

**المقاييس:** MAP · Recall · Precision@10 · nDCG. تُحمَّل الاستعلامات والـ qrels من `ir-datasets`، ويُشغَّل الاسترجاع لكل استعلام.

```python
# data/run_evaluation.py — متوسط الدقة (Average Precision)
def _ap(retrieved, relevant):
    if not relevant: return 0.0
    hits, total = 0, 0.0
    for i, doc in enumerate(retrieved, 1):
        if doc in relevant:
            hits += 1
            total += hits / i            # Precision@i
    return min(1.0, total / len(relevant))
```

**النتائج الفعلية (عيّنة 50 استعلاماً لكل مجموعة):**

| Quora | MAP | Recall | P@10 | nDCG | | FEVER | MAP | Recall | P@10 | nDCG |
|---|---|---|---|---|---|---|---|---|---|---|
| TF-IDF | 0.660 | 0.996 | 0.118 | 0.783 | | TF-IDF | 0.574 | 1.00 | 0.082 | 0.663 |
| BM25 | 0.673 | 0.995 | 0.114 | 0.785 | | BM25 | **0.672** | 1.00 | 0.096 | **0.747** |
| BERT | 0.407 | 0.980 | 0.100 | 0.549 | | BERT | 0.576 | 0.90 | 0.074 | 0.644 |
| Word2Vec | 0.156 | 0.417 | 0.030 | 0.212 | | Word2Vec | 0.047 | 0.45 | 0.006 | 0.103 |
| Hybrid-Serial | 0.564 | 0.970 | 0.112 | 0.706 | | Hybrid-Serial | 0.622 | 0.93 | 0.088 | 0.699 |
| **Hybrid-Parallel** | **0.690** | 0.996 | **0.138** | **0.789** | | Hybrid-Parallel | 0.608 | 1.00 | 0.096 | 0.702 |

**التحليل:** يتفوّق **Hybrid-Parallel** على Quora (أعلى MAP/P@10/nDCG)، بينما يقود **BM25** على FEVER (ادعاءات قصيرة تخدم المطابقة المعجمية). Word2Vec الأضعف لاعتماده متوسط متجهات بسيط. يُجرى التقييم قبل/بعد الميزات عبر `data/run_before_after_eval.py`.

---

## 11. الميزات الإضافية

النظام يحقّق **10 ميزات** إضافية (المطلوب 1–3 حسب عدد الأفراد):

### 11.1 RAG (توليد معزَّز بالاسترجاع)
**الفكرة:** استرجاع وثائق ثم توليد إجابة منها بنموذج `flan-t5-small`، مع رجوع لتلخيص استخلاصي.
```python
# services/rag/main.py
async def _retrieve(client, req):
    processed = await _preprocess(client, req.query)     # نفس معالجة الوثائق
    resp = await client.post(f"{RETRIEVAL_URL}/search",
                             json={"query": processed, "dataset": req.dataset, ...})
```

### 11.2 Vector Stores (مخازن متجهات)
**الفكرة:** فهرس **FAISS** كثيف لمتجهات BERT (مذكور في 6.3) لبحث تقارب سريع.

### 11.3 Multilingual (بحث متعدد اللغات)
**الفكرة:** كشف لغة الاستعلام وترميزه بنموذج `paraphrase-multilingual-MiniLM` متعدد اللغات.
```python
# services/multilingual/main.py
MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
```

### 11.4 Crawling (زحف الويب)
**الفكرة:** زحف صفحات ويب وفهرستها في النظام، مع حفظ المُخرجات على القرص (`data/crawl_output/`).

### 11.5 Distributed IR (الاسترجاع الموزّع)
**الفكرة:** توزيع البحث على عدة شاردات (shards) ودمج نتائجها، مع تجذير الاستعلام قبل التوزيع.
```python
# services/distributed_ir/main.py
req.query = await _preprocess(client, req.query)
shard_results = await asyncio.gather(*[_search_shard(client, s, req) for s in _shards.values()])
```

### 11.6 Documents Clustering (عنقدة النتائج)
**الفكرة:** عنقدة وثائق النتائج (KMeans) لتجميعها موضوعياً عند الطلب — لا يحتاج تدريباً مسبقاً.
```python
# services/clustering/main.py
clusters = _clusterer.cluster_results(doc_ids=req.doc_ids, texts=req.texts,
                                      n_clusters=req.n_clusters, max_clusters=req.max_clusters)
```

### 11.7 Personalization (التخصيص)
**الفكرة:** بناء ملف مستخدم من سجل بحثه/نقراته، وإعادة ترتيب النتائج بمزج درجة الاسترجاع مع تشابه الملف.
```python
# services/personalization/main.py
combined = 0.7 * original_score + 0.3 * personal_score    # مزج 70/30
```

### 11.8 Topic Detection (كشف المواضيع)
**الفكرة:** نموذج **LDA** لكل مجموعة يكتشف المواضيع الكامنة ويُسند توزيعاً موضوعياً للاستعلام/الوثيقة.
```python
# services/topic_detection/main.py
lda = LatentDirichletAllocation(n_components=req.n_topics, learning_method="online", random_state=42)
doc_topic_dist = lda.fit_transform(X)
```

### 11.9 Agents (عوامل ذكية)
**الفكرة:** عميل يختار استراتيجية بحث (مركّز/استكشافي/مقارنة) ويولّد متغيرات للاستعلام ثم يدمجها بـ RRF.

### 11.10 LTR (التعلّم على الترتيب)
**الفكرة:** نموذج `GradientBoostingRegressor` نقطي يعيد ترتيب النتائج بميزات (درجة الاسترجاع، التطابق، الموضع). مُدرَّب **لكلتا** المجموعتين عبر `data/train_advanced.py`.
```python
# services/ltr/main.py — ميزات إعادة الترتيب
def _extract_features(sample, query):
    overlap  = len(set(query.lower().split()) & set(sample.snippet.lower().split())) / ...
    position = 1.0 / max(sample.rank, 1)
    return [sample.score, sample.doc_length, overlap, title_m, position]
```

> **ملاحظة:** الميزتان المعتمدتان على المجموعة (Topic Detection · LTR) تُدرَّبان وتُحفظان **لكلٍّ** من Quora وFEVER، بينما البقية تعمل على المجموعتين تلقائياً.

---

## 12. واجهة المستخدم (UI)

واجهة React (Vite + Tailwind) تتضمّن:
- **اختيار مجموعة البيانات** قبل تنفيذ الاستعلام.
- **اختيار نموذج التمثيل** (بما فيه الهجين تسلسلي/متوازي).
- **التحكم بمعاملات BM25** (`k1`, `b`) من الواجهة.
- خيار تنفيذ الطلبات الأساسية فقط أو مع الميزات الإضافية (LTR · Personalization · Refinement).
- **عرض كل وثيقة بنصّها الأصلي مع الـ doc_id** الخاص بها.

```jsx
// frontend/src/components/ResultsView.jsx — عرض الـ ID مع كل نتيجة
<p className="text-xs text-gray-400 font-mono mt-1.5">ID: {result.doc_id}</p>
```

> صفحة التقييم تعرض **رسوماً بيانية** (BarChart + RadarChart عبر recharts) لمقارنة النماذج على المقاييس الأربعة.

---

## 13. التشغيل بدون إنترنت (Offline)

**الفكرة:** قد لا يتوفّر إنترنت وقت المقابلة، فيجب أن يعمل كل شيء محلياً. تُجلَب كل النماذج (BERT · Multilingual · flan-t5 · بيانات NLTK) مسبقاً عبر سكربت واحد، وتُخزَّن الوثائق في MongoDB محلي، فتعمل المنظومة كاملةً دون اتصال.

```bash
python data/prefetch_models.py     # تنزيل كل النماذج وموارد NLTK إلى الكاش المحلي
```

---

## 14. الخاتمة والمراجع

قُدِّم نظام استرجاع معلومات متكامل بمعمارية SOA (15 خدمة)، يدعم ست طرق تمثيل (TF-IDF · BM25 · BERT · Word2Vec · هجين تسلسلي/متوازي)، مع تخزين الوثائق الأصلية في MongoDB وقراءتها بالـ ID، وتقييم قياسي على مجموعتَي Quora وFEVER، و10 ميزات إضافية، وواجهة تفاعلية.

**المراجع:**
- BEIR Benchmark · ir-datasets — https://ir-datasets.com
- Robertson & Zaragoza, *The Probabilistic Relevance Framework: BM25 and Beyond*
- Reimers & Gurevych, *Sentence-BERT* — sentence-transformers
- Cormack et al., *Reciprocal Rank Fusion (RRF)*
- FAISS · scikit-learn · FastAPI · MongoDB — التوثيق الرسمي
