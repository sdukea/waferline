# Learning path: theory for each phase

**How to use this:** each phase has a **Read first** block and a **Read when you hit it** block.
With 1.5-hour sessions, don't read a whole block in one sitting: spend the first 15 minutes of each
session on *one* item. The phase brief's session plan says which reading goes with which session.
Don't read everything up front; theory sticks when you need it to unblock the next line of code.

After the reading, you should be able to answer the **Explain it** questions out loud, without notes.
If you can't, that's the part to re-read. Those questions are what interviewers ask.

Links were checked on 2026-12-17. Papers are on arXiv; if a link moves, search the title.

---

## Phase 1: RAG foundations, knowledge graphs, extraction

**Read first**
- **Lewis et al. (2020), *Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks*** — https://arxiv.org/abs/2005.11401
  The paper that named RAG. Read the abstract, intro and Figure 1. Skip the training details.
- **Gao et al. (2023), *Retrieval-Augmented Generation for Large Language Models: A Survey*** — https://arxiv.org/abs/2312.10997
  Read sections 1–3 (Naive → Advanced → Modular RAG). Gives you the vocabulary for everything after.
- **Edge et al. (2024), *From Local to Global: A Graph RAG Approach*** (Microsoft GraphRAG) — https://arxiv.org/abs/2404.16130
  Why graphs help where similarity search fails. Note: GraphRAG targets corpus-wide summaries; Waferline targets multi-hop facts. Know the difference.
- **Neo4j GraphAcademy, *Building Knowledge Graphs with LLMs*** (free course) — https://graphacademy.neo4j.com/courses/llm-knowledge-graph-construction/
  The closest thing to today's build. If Cypher is new to you, do *Neo4j Fundamentals* and *Cypher Fundamentals* on the same site first.

**Read when you hit it**
- Step 1 (corpus): **SEC EDGAR APIs** — https://www.sec.gov/search-filings/edgar-application-programming-interfaces (rate limits and the User-Agent rule are on this page)
- Step 4 (chunking): **Pinecone, *Chunking Strategies for LLM Applications*** — https://www.pinecone.io/learn/chunking-strategies/
- Step 4 (chunking): **Anthropic, *Contextual Retrieval*** — https://www.anthropic.com/news/contextual-retrieval
  Why chunks lose meaning when cut out of their document, and one fix. You won't build it today; know it exists.
- Step 5 (extraction): **Structured outputs** — https://platform.claude.com/docs/en/build-with-claude/structured-outputs
- Step 5 (extraction): **Prompt caching** — https://platform.claude.com/docs/en/build-with-claude/prompt-caching
- Step 6 (resolution): **RapidFuzz docs** — https://rapidfuzz.github.io/RapidFuzz/ (read what `ratio`, `token_sort_ratio` and `token_set_ratio` each measure)
- Step 6 (resolution, deeper): Peter Christen, *Data Matching* (Springer, 2012), chapters 1–2. The standard text on entity resolution; skim for the blocking → comparison → classification pipeline.
- Step 7 (graph writes): **Cypher manual, `MERGE`** — https://neo4j.com/docs/cypher-manual/current/clauses/merge/ (read the section on why `MERGE` needs a uniqueness constraint)

**Explain it**
1. What does RAG fix about a plain LLM, and what new failure modes does it introduce?
2. Why does similarity search fail on multi-hop questions? Use a concrete example from your corpus.
3. Why constrain the ontology instead of letting the model extract "all entities"?
4. What is entity resolution, and what happens to graph queries if you skip it?
5. What's the difference between `CREATE` and `MERGE`, and why does idempotency matter for a pipeline?

---

## Phase 2: Embeddings, vector search, measuring retrieval

**Read first**
- **Reimers & Gurevych (2019), *Sentence-BERT*** — https://arxiv.org/abs/1908.10084
  How text becomes a vector you can compare with cosine similarity. Sections 1 and 3.
- **Pinecone, *Hierarchical Navigable Small Worlds (HNSW)*** — https://www.pinecone.io/learn/series/faiss/hnsw/
  The intuition for the index you'll use. Pay attention to `M`, `ef_construction` and `ef_search`.
- **pgvector README** — https://github.com/pgvector/pgvector
  Read the HNSW section and "Query options". This is the exact API you'll call.
- **Manning, Raghavan & Schütze, *Introduction to Information Retrieval*, chapter 8 (Evaluation)** — free online at https://nlp.stanford.edu/IR-book/
  Precision, recall, and ranked evaluation. The foundation for recall@k.

**Read when you hit it**
- Choosing an embedding model: **MTEB leaderboard** — https://huggingface.co/spaces/mteb/leaderboard (look at the Retrieval tab, not the overall average)
- Deeper on HNSW: **Malkov & Yashunin (2016), the original HNSW paper** — https://arxiv.org/abs/1603.09320

**Explain it**
1. What does an embedding capture, and what does it lose?
2. Why is HNSW search *approximate*, and what does `ef_search` trade off?
3. Define recall@k. Why is it the right first metric for a retriever feeding an LLM?
4. Why must the graph and the vector index share chunk ids?

---

## Phase 3: Routing, query understanding, safe database access

**Read first**
- **Anthropic, *Building Effective Agents*** — https://www.anthropic.com/research/building-effective-agents
  Read the "Routing" workflow section closely; your router is exactly this pattern. Also note why the article favours simple workflows over agents.
- **OWASP Top 10 for LLM Applications** — https://genai.owasp.org/llm-top-10/
  Read Prompt Injection and Improper Output Handling. That's the threat model for "never let the model write Cypher".
- **Gutiérrez et al. (2024), *HippoRAG*** — https://arxiv.org/abs/2405.14831
  A research system that answers multi-hop questions by resolving query entities to graph nodes, then traversing. The same shape as your graph path.

**Read when you hit it**
- **Cypher manual, parameters** — https://neo4j.com/docs/cypher-manual/current/syntax/parameters/

**Explain it**
1. Why a classifier-style router instead of always running both paths? What does the low-confidence fallback buy you?
2. Why are Cypher templates a *security* control and not just a convenience?
3. What do you log for each routing decision, and what will you use it for on Phase 5?

---

## Phase 4: Context assembly, grounding, citations

**Read first**
- **Liu et al. (2023), *Lost in the Middle*** — https://arxiv.org/abs/2307.03172
  Models use information at the start and end of long contexts better than the middle. It changes how you order merged context.
- **Gao et al. (2023), *Enabling Large Language Models to Generate Text with Citations* (ALCE)** — https://arxiv.org/abs/2305.14627
  How citation quality is defined and measured.
- **Claude Citations docs** — https://platform.claude.com/docs/en/build-with-claude/citations
  A built-in alternative to rolling your own. Decide which you'll use and why.

**Read when you hit it**
- **FastAPI tutorial** — https://fastapi.tiangolo.com/tutorial/ (first steps, request body, response model)

**Explain it**
1. Why turn graph paths into sentences before they reach the prompt?
2. Why label graph facts separately from retrieved passages?
3. How does checking citations against retrieved chunk ids stop invented sources? What does it *not* catch?

---

## Phase 5: Benchmarking and writing up the result

**Read first**
- **Hamel Husain, *Your AI Product Needs Evals*** — https://hamel.dev/blog/posts/evals/
  The practical case for evals and how to look at failures.
- **Yang et al. (2018), *HotpotQA*** — https://arxiv.org/abs/1809.09600
  The benchmark that defined multi-hop QA. Read how they categorised question types; borrow it for your hop-count breakdown.
- **Trivedi et al. (2022), *MuSiQue*** — https://arxiv.org/abs/2108.00573
  Shows that many "multi-hop" questions can be answered with shortcuts. Use it to check your own two- and three-hop questions are really multi-hop.

**Read when you hit it**
- Measuring latency honestly: Gil Tene's talk *How NOT to Measure Latency* (search YouTube). Why you report p95, not the average.

**Explain it**
1. Why break accuracy down by hop count instead of reporting one number?
2. Why report the one-time graph build cost and the slower latency, when they make your system look worse?
3. For a failing question, how do you tell a retrieval failure from an extraction failure from a generation failure?

---

## Later: Groundtruth (deferred)

When you come back to it: Ragas docs (https://docs.ragas.io), nDCG and MRR in IIR chapter 8,
and Cormack et al. (2009) on Reciprocal Rank Fusion for the hybrid-search comparison.
