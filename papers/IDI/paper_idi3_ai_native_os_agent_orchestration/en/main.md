# AI-Native Operating System Orchestration in wOS: Deterministic JSON-RPC 2.0 MCP Tooling, Declarative Profiles, and Agentic Skills

**Author:** William Steve Rodriguez Villamizar  
**Affiliation:** wisrovi-suit, Badajoz, Extremadura, Spain  
**Email:** `wisrovi.rodriguez@gmail.com`

## Abstract

Traditional operating systems treat artificial intelligence agents as external user-space scripts that scrape unstructured shell output, resulting in brittle parsing and non-deterministic environment discovery. This paper presents and evaluates the AI-native orchestration layer of `wOS`, which embeds a Model Context Protocol (MCP) JSON-RPC 2.0 stdio server (`wos-mcp` v0.1.0), five declarative TOML runtime profiles, and 21 structured agentic skill descriptors ($31{,}126\text{ bytes}$ total) as first-class OS primitives. Measured across $N=30$ live JSON-RPC 2.0 invocations inside the `wisrovi/wos:v0.1.0-python3.15` container on Docker `29.1.3`, protocol handshake (`initialize`) and tool discovery (`tools/list`) complete in $0.086\text{ ms}$ and $0.073\text{ ms}$ warm median latency (with a $307.799\text{ ms}$ p99 cold-start outlier on first `initialize`). Typed system inspection (`wos_system_status`), hardware scanning (`wos_scan_hardware`), and declarative profile readiness checks (`wos_check_project`) execute in $2.924\text{ ms}$ to $3.539\text{ ms}$ median---delivering structured JSON schemas and hardware-capability proofs within $1.36\text{ ms}$ of untyped POSIX shell scraping ($1.568\text{ ms}$ median)---while invalid calls deterministically return JSON-RPC error codes `-32601`, `-32602`, and `-32700`.

**Keywords:** AI-Native Operating System, Model Context Protocol, JSON-RPC 2.0, Agentic Skills, Declarative Profiles, wOS.

## 1. Introduction

Large Language Model (LLM) agents increasingly act as autonomous software engineers and hardware diagnosticians [yao2023react, xi2025rise]. However, conventional POSIX operating systems expose system state primarily through human-oriented text streams (`uname`, `nproc`, `ls`) whose formatting varies across distributions. Consequently, agents waste context tokens and suffer parsing failures when verifying environment readiness, often misinterpreting missing binaries or incompatible hardware drivers until runtime execution fails.

`wOS` [wos_repo_2026] addresses this architectural gap by embedding machine-readable agent orchestration directly into the operating system distribution: a native MCP server (`wos_runtime/mcp_server.py`) [anthropic2024mcp], typed hardware/OS inspection backed by Rust [matsakis2014rust], declarative TOML profile validators (`validate_profile_hardware`), and 21 built-in agentic skill specifications. By elevating environment discovery to a schema-enforced OS primitive, `wOS` decouples agent reasoning from brittle shell heuristics.

### 1.1 Track Justification: Research, Development, and Innovation (I+D+i)

This work qualifies as **Research, Development, and Innovation (I+D+i)** because it introduces a transferable OS-level architectural paradigm---the *AI-Native Operating System*---in which typed JSON-RPC 2.0 MCP contracts, pre-flight hardware-capability readiness proofs (`ready: true/false`), and versioned agentic skill manifests are co-designed as native container primitives rather than bolted-on user scripts. Beyond engineering (D) and $N=30$ ablation/baseline benchmarking (I+D), it establishes a generalizable contract-first OS discovery model that eliminates brittle shell scraping.

## 2. Related Work and State-of-the-Art Comparison

Yao et al. [yao2023react] formalized interleaved reasoning and acting (ReAct) loops for LLM tool use, and Xi et al. [xi2025rise] surveyed multi-agent orchestration architectures. While the Model Context Protocol (MCP) [anthropic2024mcp] and JSON-RPC 2.0 [jsonrpc2010] standardize tool discovery and invocation, existing deployments typically wrap external SaaS APIs or single repositories on top of generic Linux images. Consequently, agents still rely on ad-hoc POSIX shell commands whose output formats vary across distributions, forcing orchestrators to maintain fragile regular expressions and incur extra LLM reasoning turns to recover from parsing errors. Table 1 (`tab:sota`) contrasts `wOS` against POSIX shell scraping and external MCP wrappers across output contracts, hardware-capability proofs, and in-image skill availability.

*Table 1: State-of-the-Art Comparison for OS-Level Agent Discovery (`tab:sota`).*

| Approach | Contract | HW Proof | In-Image Skills |
| :--- | :--- | :--- | :--- |
| POSIX Shell | Unstructured text | Manual | None |
| External MCP | Typed JSON (app) | None | Repo-external |
| `wOS` AI-Native | Typed JSON-RPC 2.0 | `ready` bool | 21 ($31{,}126\text{ B}$) |

## 3. AI-Native OS Architecture

As shown in Fig. 1 (`fig:arch`), `wOS` organizes agent orchestration into three deterministic layers:

1. **JSON-RPC 2.0 Stdio Bus (`wos-mcp` v0.1.0):** Exposes `initialize`, `tools/list`, and `tools/call` over standard input/output without opening network ports.
2. **Typed OS Introspection Tools:** `wos_system_status`, `wos_scan_hardware`, and `wos_check_project` return typed JSON payloads describing OS health, hardware topology, and profile readiness.
3. **Declarative Profiles & Agentic Skills:** Five TOML profiles (`suite-wisrovi`, `neuralforge-mlops`, `esp32-aura-iot`, `data-fabric`, and `process-audio`) and 21 skill files ($31{,}126\text{ bytes}$) encode domain workflows directly in the image, enabling agents to discover OS-level capabilities without external downloads.

![Three-layer AI-native orchestration architecture in wOS connecting LLM agents to MCP stdio tools, TOML profiles, and 21 skill manifests.](figures/fig1_ai_native_arch.pdf)
*Figure 1: Three-layer AI-native orchestration architecture in `wOS` connecting LLM agents to MCP stdio tools, TOML profiles, and 21 skill manifests (`fig:arch`).*

## 4. Protocol Contracts and Error Semantics

Every interaction with `wos-mcp` adheres strictly to JSON-RPC 2.0 [jsonrpc2010]. Requests carry a `jsonrpc` version string (`"2.0"`), a numeric or null `id`, a `method` name, and structured `params`. Listing 1 (`lst:mcp_err`) summarizes the three verified error contracts: `-32601` when an agent invokes an unregistered tool (`nonexistent_tool`), `-32602` when an invalid parameter or unknown profile (`nonexistent-profile`) is supplied, and `-32700` when malformed JSON triggers a parse error. All three error paths return structured diagnostics without terminating the persistent stdio loop.

In addition to error codes, `wos_check_project` delegates to `validate_profile_hardware` in `wos_runtime/profiles.py`, cross-referencing declarative TOML fields (`required_capabilities` and `preferred_drivers`) against `wos_sys.scan_hardware()["readiness"]` to emit a deterministic boolean `ready` verdict.

```json
{"jsonrpc":"2.0","id":999,"error":{"code":-32601,"message":"Unknown tool: nonexistent_tool"}}
{"jsonrpc":"2.0","id":1000,"error":{"code":-32602,"message":"Unknown profile: nonexistent-profile"}}
{"jsonrpc":"2.0","id":null,"error":{"code":-32700,"message":"Expecting property name..."}}
```
*Listing 1: Verified JSON-RPC 2.0 error contracts in `wos-mcp` (`lst:mcp_err`).*

## 5. Experimental Setup

All measurements were collected inside the live `wisrovi/wos:v0.1.0-python3.15` container on Docker Engine `29.1.3` (git commit `03489b3`). A host-side persistent stdio harness spawned the containerized MCP server and issued $N=30$ sequential JSON-RPC 2.0 requests per method (`initialize`, `tools/list`, `wos_scan_hardware`, `wos_system_status`) and per declarative profile (`suite-wisrovi`, `neuralforge-mlops`, `esp32-aura-iot`, `data-fabric`, `process-audio`) alongside $N=30$ untyped POSIX shell probes (`uname -a && nproc && ls /usr/local/bin`). Wall-clock round-trip latencies were recorded via `time.perf_counter()`, separating first-call cold-start initialization from subsequent warm invocations. All raw distributions and contract outputs are archived in `evidencias/bench_paper_idi3.json`.

## 6. Empirical Results

### 6.1 Cold vs. Warm Lifecycle and POSIX Baseline Ablation

Table 2 (`tab:mcp_ops`) and Fig. 2 (`fig:mcp_stdio`) present $N=30$ latency distributions across protocol layers. First-call `initialize` incurs a $307.799\text{ ms}$ p99 cold-start outlier, after which warm `initialize` ($0.086\text{ ms}$ p50) and `tools/list` ($0.073\text{ ms}$ p50) run in sub-$100\text{ }\mu\text{s}$ time. Typed `wos_scan_hardware` ($2.924\text{ ms}$ p50, $3.619\text{ ms}$ p99) adds only $1.356\text{ ms}$ over untyped POSIX shell scraping ($1.568\text{ ms}$ p50, $4.234\text{ ms}$ p99) while eliminating regex parsing and achieving tighter tail latency. Meanwhile, `wos_system_status` ($3.503\text{ ms}$ p50, $12.258\text{ ms}$ p99) aggregates broader OS health metrics into a single typed JSON payload.

*Table 2: MCP Stdio Layer Ablation vs. POSIX Baseline ($N=30$, ms) (`tab:mcp_ops`).*

| Method / Baseline | Min | Mean | Std | p50 | p99 |
| :--- | ---: | ---: | ---: | ---: | ---: |
| `tools/list` | 0.043 | 0.074 | 0.022 | 0.073 | 0.137 |
| `initialize` | 0.052 | 10.344 | 56.180 | 0.086 | 307.799 |
| `posix_shell_scrape` | 1.434 | 1.731 | 0.540 | 1.568 | 4.234 |
| `wos_scan_hardware` | 2.434 | 2.949 | 0.315 | 2.924 | 3.619 |
| `wos_system_status` | 2.974 | 3.737 | 1.631 | 3.503 | 12.258 |

![MCP stdio round-trip latency vs. untyped POSIX shell baseline inside wisrovi/wos:v0.1.0-python3.15 (N=30).](figures/fig2_mcp_stdio.pdf)
*Figure 2: MCP stdio round-trip latency vs. untyped POSIX shell baseline inside `wisrovi/wos:v0.1.0-python3.15` ($N=30$) (`fig:mcp_stdio`).*

### 6.2 Declarative Profile Readiness Verification

Table 3 (`tab:profiles`) and Fig. 3 (`fig:contracts`) report `wos_check_project` evaluations across all five TOML profiles ($N=30$ each). Three profiles (`suite-wisrovi`, `data-fabric`, and `process-audio`) report `ready=true` inside `v0.1.0-python3.15`, whereas `neuralforge-mlops` and `esp32-aura-iot` deterministically report `ready=false` due to absent GPU/embedded toolchains. Median latency stays tightly clustered within $3.411\text{--}3.539\text{ ms}$.

*Table 3: Declarative Profile Readiness and Latency ($N=30$, ms) (`tab:profiles`).*

| Profile | Ready | Mean | Std | p50 | p99 |
| :--- | :--- | ---: | ---: | ---: | ---: |
| `suite-wisrovi` | `true` | 3.540 | 0.310 | 3.539 | 4.531 |
| `neuralforge-mlops` | `false` | 3.469 | 0.186 | 3.487 | 3.886 |
| `esp32-aura-iot` | `false` | 3.594 | 0.391 | 3.521 | 4.690 |
| `data-fabric` | `true` | 3.539 | 0.325 | 3.522 | 4.667 |
| `process-audio` | `true` | 3.465 | 0.289 | 3.411 | 4.569 |

![Declarative profile readiness verification latency (p50, p95, p99) across all five TOML profiles (N=30).](figures/fig3_mcp_contracts.pdf)
*Figure 3: Declarative profile readiness verification latency (p50, p95, p99) across all five TOML profiles ($N=30$) (`fig:contracts`).*

## 7. Discussion

Embedding `wos-mcp` directly into the container image transforms environment validation from an error-prone shell-parsing task into a $3.5\text{ ms}$ typed JSON-RPC 2.0 contract. Moreover, bundling 21 agentic skill descriptors ($31{,}126\text{ bytes}$) alongside the runtime ensures that any compatible coding agent discovers domain-specific workflows without external network fetches. Compared to untyped POSIX shell scraping ($1.568\text{ ms}$ median), typed hardware inspection (`wos_scan_hardware`, $2.924\text{ ms}$ median) incurs only $1.356\text{ ms}$ of serialization overhead while guaranteeing deterministic schema compliance and eliminating distribution-specific regex parsing. Furthermore, pre-flight profile readiness checks (`wos_check_project`) decouple capability verification from application execution, allowing orchestrators to fail fast on missing GPU or embedded toolchains before dispatching heavy agentic workflows.

From an operational standpoint, deterministic error semantics (`-32601`, `-32602`, `-32700`) also prevent silent failures and unbounded retry loops when an agent hallucinates a tool name, passes an unknown profile identifier, or emits malformed JSON. Because the stdio loop remains alive across invalid requests, the orchestrator can immediately inspect the structured JSON-RPC error payload and self-correct within the same container session without incurring another $307.799\text{ ms}$ cold-start initialization penalty.

## 8. Threats to Validity

- **Internal Validity:** Benchmarks were measured on a single persistent stdio pipe after process launch, amortizing Python startup across $N=30$ calls (captured in the $307.799\text{ ms}$ p99 cold-start outlier of `initialize`). Multi-agent concurrent access over a shared stdio pipe requires an external multiplexer.
- **External Validity:** Containerised hardware visibility depends on mounted `/sys` descriptors exposed by the host runtime, so bare-metal deployments may exhibit different hardware-scan latency profiles.
- **Construct Validity:** Specifically, `wos_check_project` (`validate_profile_hardware` in `wos_runtime/profiles.py`) validates `required_capabilities` and `preferred_drivers` from `wos_sys.scan_hardware()["readiness"]` rather than executing full user-space workloads end to end.

## 9. Future Work

Future releases will expose the MCP bus over a local Unix domain socket with token-bucket rate limiting to support concurrent multi-agent sessions without external stdio multiplexing. Additionally, we plan to expand `wos_check_project` to emit structured remediation patches when a profile reports `ready=false` and to benchmark bare-metal hardware-scan variance alongside containerized `/sys` descriptors.

## 10. Conclusion

This paper presented the AI-native orchestration layer of `wOS`, combining a JSON-RPC 2.0 MCP stdio server (`wos-mcp` v0.1.0), five declarative TOML runtime profiles, and 21 structured agentic skill manifests ($31{,}126\text{ bytes}$). Live $N=30$ container benchmarks inside `wisrovi/wos:v0.1.0-python3.15` confirm $0.073\text{ ms}$ warm tool discovery, $0.086\text{ ms}$ warm handshake ($307.799\text{ ms}$ p99 cold-start outlier), $2.924\text{--}3.539\text{ ms}$ typed OS and profile introspection within $1.36\text{ ms}$ of untyped POSIX shell scraping, and deterministic `-32601`/`-32602`/`-32700` error contracts, establishing a reproducible foundation for autonomous OS-level agent workflows.

## References

- **[anthropic2024mcp]** Anthropic, "Model Context Protocol (MCP) Specification," https://modelcontextprotocol.io, 2024.
- **[jsonrpc2010]** JSON-RPC Working Group, "JSON-RPC 2.0 Specification," https://www.jsonrpc.org/specification, 2010.
- **[yao2023react]** S. Yao, J. Zhao, D. Yu, N. Du, I. Shafran, K. Narasimhan, and Y. Cao, "ReAct: Synergizing Reasoning and Acting in Language Models," *International Conference on Learning Representations (ICLR)*, 2023. DOI: `10.48550/arXiv.2210.03629`
- **[xi2025rise]** Z. Xi, W. Chen, X. Guo, et al., "The Rise and Potential of Large Language Model Based Agents: A Survey," *Science China Information Sciences*, vol. 68, no. 2, p. 121101, 2025. DOI: `10.1007/s11432-024-4222-0`
- **[wos_repo_2026]** W. S. Rodriguez Villamizar, "wOS: Zero-Base Polyglot Container and Bare-Metal Operating System," https://github.com/wisrovi/wOS, 2026.
- **[matsakis2014rust]** N. D. Matsakis and F. S. Klock II, "The Rust Language," in *Proceedings of the 2014 ACM SIGAda Annual Conference on High Integrity Language Technology (HILT)*, pp. 103–104, 2014. DOI: `10.1145/2663171.2663188`
