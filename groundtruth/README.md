# Groundtruth golden set

`golden_set.jsonl`: one JSON object per line. Human-written while reading the filings and versioned in git.
Never regenerate it with a model.

```json
{
  "id": "q007",
  "question": "Which countries host fabs operated by NVIDIA's foundry supplier?",
  "category": "two_hop",
  "answer": "Taiwan, ...",
  "evidence": [
    {"doc_id": "nvda-10k-2026", "quote": "We utilize foundries, such as TSMC, ..."},
    {"doc_id": "tsm-20f-2025",  "quote": "...fabs located in Taiwan, ..."}
  ],
  "hops": ["TSMC -[MANUFACTURES_FOR]-> NVIDIA", "TSMC -[OPERATES]-> Facility -[LOCATED_IN]-> Country"],
  "notes": ""
}
```

- `category`: `single_hop` | `two_hop` | `three_hop` | `aggregation` | `out_of_scope`
- `evidence[].quote` must appear **verbatim** in `data/parsed/{doc_id}.json`. It is matched against chunks
  by text, so the set survives any re-chunking.
- `out_of_scope`: `evidence` is `[]` and `answer` is `"REFUSE"`.
- `hops`: the graph path you expect; it is used in Phase 5 error analysis to tell retrieval failure
  from graph-extraction failure.
