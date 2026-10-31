# Local evidence retrieval

Each benchmark case contains its own fictional policy v1 clauses with stable IDs, structured history strictly before the anchor and a common anchor record. A clause is one retrieval unit. airie/retrieval.py also supports line-separated document ingestion with a source digest and character offsets. The workspace must distinguish fictional procedures from official requirements.

The lexical index is an in-memory SQLite FTS5 table. Only quoted word tokens enter the OR expression and the expression is bound as a query parameter. The semantic index uses BGE small English v1.5 with 384-dimensional normalized CLS vectors. Both masks and token types are supplied. A query gets the BGE retrieval prefix. The hybrid ranking sums 1/(60+rank) across returned lists. Stable IDs break equal scores.

For E3 we measure recovery of supplemental evidence only. Anchor IDs are excluded because all systems receive the anchor independently. Cases without any supplemental positive are excluded from Recall@10 and MRR. Report the eligible denominator. Full-case evidence is small, so the ten-item budget can cover a large fraction of the eligible records. This does not establish enterprise search performance.

Development E3, 78 eligible of 100. Keyword recall 0.844882, MRR 0.853785. Semantic recall 0.845503, MRR 0.742119. Fusion recall 0.895401, MRR 0.854487. These describe the controlled cases only. The sealed suite is separate.
