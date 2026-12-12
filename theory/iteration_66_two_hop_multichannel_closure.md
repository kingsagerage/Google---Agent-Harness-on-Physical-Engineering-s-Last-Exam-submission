# Iteration 66: Two-Hop Cross-Channel Closure & Client-Side List-Search Equivalence (Theorem 86)

## Motivation

Forensic inspection of our `thm85-prov-v2` live Harbor runs revealed a striking divergence between two 2,400-file Civil worlds:
- On `footing-settlement-verification`, our general $O(M)$ workspace provenance graph lifted frozen `gemini-3.5-flash-lite` from **`0.661` (`41/62`, `0/3` provenance) → `1.000` (`62/62`, `17/17`, `3/3` provenance)** in `218 s`.
- On `fill-compaction-acceptance` (`0.176`), the agent *did* execute Hop 1 and explicitly invoked `provenance_search("RFI 079")`, `provenance_search("VMT-25-0918-P04")`, and `provenance_search("Proctor")`—yet `probe_mcp_provenance_channels` issued **zero (`0`) live MCP calls** because the tool selector required an explicit server-side string `q_param` (`score >= 10`), silently discarding read-only `list_*` and alternate-schema MCP mail/RFI/chat tools.

**Theorem 86** formalizes why search-only MCP tool selection collapses two-hop cross-channel recall to zero, and proves that harness-side client filtering over read-only `list_*` tools + deeper PDF page indexing restores multi-hop provenance closure at zero extra prompt token bloat.

---

## Theorem 86 (Two-Hop Cross-Channel Closure & Client-Side List-Search Equivalence)

**Setup.** Consider a two-hop cross-channel provenance chain $e_0 \xrightarrow{\mathcal{F}} e_1 \xrightarrow{\mathcal{M}} e_2$ spanning Channel 1 (workspace filesystem $\mathcal{F}$) and Channel 2 (MCP server $\mathcal{M}$ holding $n_{\mathcal{M}} \ge 1$ correspondence/RFI/register records). Let $\rho_{\mathcal{F}} \in [0, 1]$ be Hop-1 entity discovery recall in $\mathcal{F}$, and let $\rho_{\mathcal{M}} \in [0, 1]$ be Hop-2 discovery recall in $\mathcal{M}$. Suppose $\mathcal{M}$ exposes read-only tools partitioned into server-side search tools $\mathcal{T}_{\text{search}}$ (taking a query string) and list tools $\mathcal{T}_{\text{list}}$ (returning up to $K_{\text{list}}$ records per call without a server-side query filter).

**Claim.**
1. **Zero-Recall Collapse Under Search-Only Selection:** Any provenance prober that discards $\mathcal{T}_{\text{list}}$ (or non-standard wrapper schemas) when $\mathcal{T}_{\text{search}} = \emptyset$ on channel $\mathcal{M}$ suffers $\rho_{\mathcal{M}} = 0$, forcing joint two-hop cross-channel recall
   $$\mathbb{P}(\text{discover } e_2 \mid e_0) = \rho_{\mathcal{F}} \cdot \rho_{\mathcal{M}} = 0$$
   even when Hop 1 succeeds deterministically ($\rho_{\mathcal{F}} = 1$).
2. **Client-Side List-Filter Equivalence Bound:** Augmenting $\mathcal{T}_{\text{search}}$ with harness-side filtering over $\mathcal{T}_{\text{list}}$—fetching up to $K_{\text{list}}$ records inside the harness container and returning only matching snippets (capped at $\le L_{\max}$ prompt chars)—restores Hop-2 recall to
   $$\rho_{\mathcal{M}}^{\text{list}} \ge \min\!\left(1,\; \frac{K_{\text{list}}}{n_{\mathcal{M}}}\right) \cdot \rho_{\text{match}}$$
   while keeping LLM prompt token overhead identical to server-side search ($\Delta L_{\text{prompt}} = 0$ for non-matching records, strictly honoring Theorem 82's anti-dilution bound).
3. **Multi-Page Specification Recall Bound:** For an engineering PDF specification or report of $P_{\text{pages}} \ge 1$ pages whose governing clause appears uniformly across pages, capping workspace index reads at $p_{\max}$ pages bounds clause recall by $\rho_{\text{pdf}}(p_{\max}) = \min(1, p_{\max}/P_{\text{pages}})$. Expanding $p_{\max}: 2 \to 8$ increases expected clause recall by factor $\min(P_{\text{pages}}, 8)/\min(P_{\text{pages}}, 2)$ (up to **$4.0\times$** on 8+ page CSI specifications) at zero extra Turn-0 prompt tokens.

**Proof.** Part 1 multiplies the conditional Hop-1 and Hop-2 discovery probabilities when $\rho_{\mathcal{M}} = 0$. Part 2 bounds the probability that the target record $e_2$ appears in a bounded $K_{\text{list}}$-record listing of $n_{\mathcal{M}}$ items by $\min(1, K_{\text{list}}/n_{\mathcal{M}})$ multiplied by exact/substring client-side match probability $\rho_{\text{match}}$; because non-matching items are discarded in Python prior to constructing the LLM observation, prompt token growth is identically zero. Part 3 evaluates the uniform page-coverage fraction $\min(1, p_{\max}/P_{\text{pages}})$ directly and takes the ratio for $p_{\max} = 8$ vs. $2$. $\blacksquare$
