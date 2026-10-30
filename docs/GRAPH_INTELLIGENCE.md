# Historical graph

Each edge in the private DuckDB ledger represents one logical record. Its durable identity is the pinned CSV digest plus the one-based record ID. Both bank and account strings are required. The bank separator was checked against the input. Both amount and currency pairs are retained at six decimal places. Timestamps are simulator wall-clock minutes with no assumed timezone.

The edge table contains 5,078,345 transfers touching 515,088 bank-account pairs. All parallel rows and self-transfers remain. In airie/graph.py the first occurrence of each directed pair contributes once to the cumulative outgoing and incoming distinct counts. The upper frame ends one minute before the current event. Tied first occurrences therefore cannot affect each other. Reciprocal activity subtracts directed count from unordered count. Self-loops have no separate reverse direction. Concentration means the historical fraction of outgoing transfers sent to this counterparty, zero without history.

Graph.paths intersects the most recent 20 incident records at each endpoint and requires increasing timestamps. It can miss valid paths on active accounts. An empty result means no matching path in the bounded slice. The interface must disclose truncation. Graph.shared uses the same limit. Such connections alone cannot establish laundering.

## E9 feasibility

Two directions of a 64-float node representation alone need about 252 MiB. Materializing a 64-float message per edge takes about 1.21 GiB before reverse messages, gradients, optimizer and time snapshots. A minibatch approach is plausible. The current environment has no validated neural training runtime. A static full-graph comparison would let earlier predictions use future transfers. A defensible extension needs per-seed temporal sampling with edge attributes, cutoff tests, device validation and independent early stopping. Defer this conditional experiment until the mandatory local inference and evaluation workloads have measured headroom. No GNN result is implied.
