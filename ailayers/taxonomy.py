#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
taxonomy.py -- the DATA LAYER of YARPOSE AI Conceptual Layers v2.

This file is deliberately the only place where "who is in the ecosystem" lives.
Renderers (render3d / render2d) never hard-code a vendor name.  Edit this file
to curate the survey; nothing else needs to change.

Copyright (C) 2026 M. B. Ghaznavi-Ghoushchi
Licensed under the GNU General Public License v3 or later.
"""

from dataclasses import dataclass
from typing import Optional

# --------------------------------------------------------------------------- #
#  Model
# --------------------------------------------------------------------------- #

#: Lifecycle marker -> drives the visual treatment of a card.
#:   "rising"   newly born / fast-growing game player   -> accent halo
#:   "active"   established, healthy                    -> normal card
STATUSES = ("rising", "active")


@dataclass
class Layer:
    key: str
    title: str
    subtitle: str
    color: str                 # layer accent, used for the plane + rail + title
    z: float = 0.0             # filled in by the loop below


@dataclass
class Entity:
    name: str
    layer: str
    group: str                        # angular sub-cluster inside the layer
    note: str = ""                    # hover text
    status: str = "active"
    domain: Optional[str] = None      # used to fetch a logo
    icon: Optional[str] = None        # simple-icons slug (2-D poster, sharp SVG)
    color: str = "#555555"            # brand colour, also the monogram fallback
    weight: float = 1.0               # relative prominence -> card size
    ring: int = 0                     # 0 = outer ring, 1 = inner ring
    short: Optional[str] = None       # on-chart label; see SHORT below

    @property
    def label(self) -> str:
        """What is printed next to the card (full name stays in the hover)."""
        return self.short or self.name

    @property
    def slug(self) -> str:
        out = []
        for ch in self.name.lower():
            out.append(ch if ch.isalnum() else "-")
        s = "".join(out).strip("-")
        while "--" in s:
            s = s.replace("--", "-")
        return s


@dataclass
class Relation:
    src: str
    dst: str
    kind: str = "builds_on"
    weight: float = 1.0


# --------------------------------------------------------------------------- #
#  Layers  (bottom -> top).  v1 had 5; v2 has 7.
#  New in v2:  "compute"  -- the cloud/neocloud fabric that did not matter in v1
#              "embodied" -- humanoids promoted from 2 nodes to a whole layer
# --------------------------------------------------------------------------- #

LAYERS = [
    Layer("silicon", "Silicon & Foundry",
          "wafers, GPUs, accelerators, HBM", "#22D3EE"),
    Layer("compute", "Compute & Cloud Fabric",
          "hyperscalers, neoclouds, gigawatt campuses", "#3B82F6"),
    Layer("data", "Data & Retrieval",
          "corpora, labelling, vector stores", "#8B5CF6"),
    Layer("models", "Foundation Models",
          "frontier labs & open-weight families", "#EC4899"),
    Layer("agents", "Agents, Runtimes & Protocols",
          "the layer that actually grew up since v1", "#F97316"),
    Layer("domain", "Domain-Specific & Scientific AI",
          "EDA, medicine, law, biology, research", "#10B981"),
    Layer("embodied", "Embodied AI & Humanoids",
          "bodies for the models", "#EF4444"),
    Layer("governance", "Evaluation, Safety & Governance",
          "benchmarks, observability, institutes, regulation", "#94A3B8"),
    Layer("human", "Humans & Humanoids",
          "who the whole stack is for", "#EAB308"),
]

LAYER_GAP = 4.30
for _i, _L in enumerate(LAYERS):
    _L.z = _i * LAYER_GAP

LAYER_BY_KEY = {L.key: L for L in LAYERS}
LAYER_ORDER = [L.key for L in LAYERS]


# --------------------------------------------------------------------------- #
#  Entities
# --------------------------------------------------------------------------- #

ENTITIES = [

    # ---------------- 0. Silicon & Foundry ---------------------------------
    Entity("TSMC", "silicon", "Foundry",
           "Pure-play foundry. The physical bottleneck of the whole stack: "
           "advanced-node capacity gates every accelerator above it.",
           domain="tsmc.com", icon="tsmc", color="#D5122A", weight=1.35),
    Entity("Samsung Foundry", "silicon", "Foundry",
           "Second advanced-node source; also an HBM supplier.",
           domain="samsung.com", icon="samsung", color="#1428A0"),
    Entity("Intel Foundry", "silicon", "Foundry",
           "18A / 14A era. Repositioned from IDM to foundry-for-hire.",
           domain="intel.com", icon="intel", color="#0068B5"),
    Entity("ASML", "silicon", "Foundry",
           "EUV lithography monopoly. Upstream of TSMC itself.",
           domain="asml.com", icon="asml", color="#1F5BFF", weight=1.1),

    Entity("NVIDIA", "silicon", "Accelerators",
           "Still the centre of gravity. Blackwell in volume, Vera Rubin "
           "ramping. CUDA remains the moat.",
           domain="nvidia.com", icon="nvidia", color="#76B900", weight=1.6),
    Entity("AMD", "silicon", "Accelerators",
           "Instinct MI-series; the credible merchant-GPU alternative.",
           domain="amd.com", icon="amd", color="#ED1C24", weight=1.15),
    Entity("Google TPU", "silicon", "Accelerators",
           "8th-generation TPUs, co-designed with Broadcom / MediaTek. "
           "NEW IN v2: now also sold beyond Google's own walls.",
           domain="cloud.google.com", icon="googlecloud", color="#4285F4",
           weight=1.25, status="rising"),
    Entity("AWS Trainium", "silicon", "Accelerators",
           "Amazon's training / inference silicon. Captive but enormous.",
           domain="aws.amazon.com", icon="amazonwebservices", color="#FF9900",
           weight=1.1, status="rising"),
    Entity("Broadcom", "silicon", "Accelerators",
           "The quiet giant: custom XPU design partner for the hyperscalers.",
           domain="broadcom.com", icon="broadcom", color="#CC092F",
           weight=1.15, status="rising"),
    Entity("Cerebras", "silicon", "Accelerators",
           "Wafer-scale engine. Survived from v1 and is still the boldest "
           "non-GPU architecture.",
           domain="cerebras.ai", color="#F05A28"),
    Entity("Groq", "silicon", "Accelerators",
           "LPU inference specialist; deterministic low-latency serving.",
           domain="groq.com", color="#F55036"),
    Entity("Huawei Ascend", "silicon", "Accelerators",
           "The sanctioned-market accelerator. NEW IN v2: a geopolitical "
           "dimension v1 ignored entirely.",
           domain="huawei.com", icon="huawei", color="#FF0000",
           status="rising"),
    Entity("SK hynix", "silicon", "Memory",
           "HBM leader. Memory became the real scarcity after v1.",
           domain="skhynix.com", color="#D8481C", status="rising"),
    Entity("Micron", "silicon", "Memory",
           "Third HBM source.",
           domain="micron.com", color="#004B87", ring=1),

    # ---------------- 1. Compute & Cloud Fabric ----------------------------
    Entity("Microsoft Azure", "compute", "Hyperscalers",
           "OpenAI's primary home; one of the largest AI-capex programmes.",
           domain="azure.microsoft.com", icon="microsoftazure",
           color="#0078D4", weight=1.35),
    Entity("AWS", "compute", "Hyperscalers",
           "Bedrock + Trainium; a major Anthropic compute partner.",
           domain="aws.amazon.com", icon="amazonwebservices",
           color="#FF9900", weight=1.3),
    Entity("Google Cloud", "compute", "Hyperscalers",
           "TPU-native cloud; Vertex AI.",
           domain="cloud.google.com", icon="googlecloud",
           color="#4285F4", weight=1.3),
    Entity("Oracle OCI", "compute", "Hyperscalers",
           "Late but aggressive entrant; large frontier-lab contracts.",
           domain="oracle.com", icon="oracle", color="#C74634"),

    Entity("CoreWeave", "compute", "Neoclouds",
           "The archetypal GPU neocloud. Did not register in v1; now a "
           "publicly listed company.",
           domain="coreweave.com", color="#1A1A1A", weight=1.15,
           status="rising"),
    Entity("Nebius", "compute", "Neoclouds",
           "European GPU cloud spun out of Yandex.",
           domain="nebius.com", color="#2B2B2B", status="rising"),
    Entity("Together AI", "compute", "Neoclouds",
           "Open-model training and serving fabric.",
           domain="together.ai", color="#0F6FFF", ring=1),
    Entity("Meta Infra", "compute", "Hyperscalers",
           "Captive, not for sale, and among the largest AI fleets in the "
           "world. Omitted from v2's first cut purely by oversight.",
           domain="meta.com", icon="meta", color="#0866FF", weight=1.2),
    Entity("Stargate", "compute", "Gigawatt Campuses",
           "Named multi-gigawatt build-out programme. NEW IN v2: compute is "
           "now an infrastructure-politics story, not a purchase order.",
           domain="openai.com", icon="openai", color="#10A37F",
           status="rising"),

    # ---------------- 2. Data & Retrieval ----------------------------------
    Entity("Common Crawl", "data", "Corpora",
           "The open web crawl nearly every frontier model starts from. "
           "The most load-bearing dataset that never appears on a slide.",
           domain="commoncrawl.org", color="#2E7D32", weight=1.35),
    Entity("LAION", "data", "Corpora",
           "Open image-text pairs; the substrate of open multimodal work.",
           domain="laion.ai", color="#6D28D9"),
    Entity("Dolma", "data", "Corpora",
           "Ai2's fully open pretraining corpus -- the one you can audit.",
           domain="allenai.org", color="#0FA3A3", status="rising"),
    Entity("CircuitNet", "data", "Corpora",
           "Open dataset for machine learning in EDA -- the reason "
           "AI-for-EDA results can be compared at all.",
           color="#0EA5E9", status="rising", ring=1),
    Entity("Synthetic Data", "data", "Corpora",
           "Model-generated training data. NEW IN v2 and now a first-class "
           "input rather than a curiosity.",
           color="#9333EA", status="rising", ring=1),

    Entity("Scale AI", "data", "Labelling & RLHF",
           "Human annotation and preference data at industrial scale.",
           domain="scale.com", color="#1E293B", weight=1.2),
    Entity("Surge AI", "data", "Labelling & RLHF",
           "High-skill annotation and preference data.",
           domain="surgehq.ai", color="#EA580C"),

    Entity("pgvector", "data", "Retrieval & Vector",
           "Vector search inside Postgres. The default that quietly won.",
           domain="postgresql.org", color="#336791", weight=1.2,
           status="rising"),
    Entity("Pinecone", "data", "Retrieval & Vector",
           "Managed vector database.",
           domain="pinecone.io", color="#1C17FF"),
    Entity("Weaviate", "data", "Retrieval & Vector",
           "Open-source vector database with hybrid search.",
           domain="weaviate.io", color="#00C9A7"),
    Entity("LanceDB", "data", "Retrieval & Vector",
           "Embedded multimodal vector store.",
           domain="lancedb.com", color="#4F46E5", ring=1),

    # ---------------- 3. Foundation Models --------------------------------
    Entity("OpenAI", "models", "US Frontier",
           "GPT family. v1 listed the product ('ChatGPT'); v2 lists the lab, "
           "because the lab is the actor.",
           domain="openai.com", icon="openai", color="#10A37F", weight=1.55),
    Entity("Anthropic", "models", "US Frontier",
           "Claude family. Also authored MCP, which is why it reappears in "
           "the agent layer.",
           domain="anthropic.com", icon="anthropic", color="#D97757",
           weight=1.5),
    Entity("Google DeepMind", "models", "US Frontier",
           "Gemini family; vertically integrated from TPU to product.",
           domain="deepmind.google", icon="googledeepmind",
           color="#1A73E8", weight=1.5),
    Entity("xAI", "models", "US Frontier",
           "Grok family; Colossus training cluster.",
           domain="x.ai", color="#1D1D1F", weight=1.15),
    Entity("Meta Superintelligence Labs", "models", "US Frontier",
           "Reorganised research arm. NEW IN v2: the Llama-as-open-weights "
           "era gave way to a frontier-lab posture.",
           domain="meta.com", icon="meta", color="#0866FF", weight=1.2,
           status="rising"),
    Entity("Microsoft AI", "models", "US Frontier",
           "In-house MAI models alongside the OpenAI partnership.",
           domain="microsoft.com", icon="microsoft", color="#5E5E5E",
           ring=1),

    Entity("DeepSeek", "models", "China",
           "The v1-to-v2 shock: efficient open-weight reasoning models that "
           "reset cost expectations industry-wide.",
           domain="deepseek.com", color="#4D6BFE", weight=1.35,
           status="rising"),
    Entity("Qwen", "models", "China",
           "Alibaba's family; arguably the most-derived-from set of open "
           "weights on earth.",
           domain="alibabacloud.com", icon="alibabacloud", color="#FF6A00",
           weight=1.3, status="rising"),
    Entity("Moonshot / Kimi", "models", "China",
           "Long-context and agentic open-weight models.",
           domain="moonshot.ai", color="#4D4DFF", status="rising"),
    Entity("Z.ai / GLM", "models", "China",
           "Zhipu's GLM family; strong open-weight coding models.",
           domain="z.ai", color="#3859FF", status="rising"),

    Entity("Mistral AI", "models", "Europe",
           "Europe's frontier lab; open-weight and commercial tiers.",
           domain="mistral.ai", color="#FA520F", weight=1.15),
    Entity("Cohere", "models", "Enterprise",
           "Enterprise-first, sovereign-deployment focus.",
           domain="cohere.com", icon="cohere", color="#39594D"),
    Entity("Ai2 / OLMo", "models", "Open Science",
           "Fully open: weights, data and training code. The "
           "reproducibility conscience of the layer.",
           domain="allenai.org", color="#0FA3A3", status="rising"),
    Entity("Hugging Face", "models", "Open Science",
           "Not a lab, but the distribution substrate for all of them.",
           domain="huggingface.co", icon="huggingface", color="#FFD21E",
           weight=1.2),

    # ---------------- 4. Agents, Runtimes & Protocols ----------------------
    Entity("MCP", "agents", "Protocols",
           "Model Context Protocol. The single biggest structural change "
           "since v1: tool access became a standard instead of N bespoke "
           "integrations. Now under open governance.",
           domain="modelcontextprotocol.io", color="#6E56CF", weight=1.5,
           status="rising"),
    Entity("A2A", "agents", "Protocols",
           "Agent-to-agent interop: agents addressing agents.",
           domain="a2a-protocol.org", color="#8B5CF6", status="rising"),

    Entity("Claude Code", "agents", "Coding Agents",
           "Terminal-and-IDE agent with explicit permissioning; the "
           "reference MCP client.",
           domain="claude.com", icon="anthropic", color="#D97757",
           weight=1.3, status="rising"),
    Entity("OpenAI Codex", "agents", "Coding Agents",
           "CLI plus cloud agent; open-source harness.",
           domain="openai.com", icon="openai", color="#10A37F",
           weight=1.2, status="rising"),
    Entity("Cursor", "agents", "Coding Agents",
           "AI-native editor with background cloud agents.",
           domain="cursor.com", color="#0F0F0F", weight=1.15),
    Entity("GitHub Copilot", "agents", "Coding Agents",
           "The incumbent; now agentic rather than autocomplete.",
           domain="github.com", icon="githubcopilot", color="#1F2328",
           weight=1.15),
    Entity("Devin", "agents", "Coding Agents",
           "Async autonomous software-engineering agents in their own VMs.",
           domain="devin.ai", color="#5B4DFF"),
    Entity("Gemini CLI", "agents", "Coding Agents",
           "Google's open-source terminal agent.",
           domain="google.com", icon="googlegemini", color="#1A73E8"),

    Entity("LangGraph", "agents", "Orchestration",
           "Stateful graph orchestration; the successor posture to the "
           "LangChain-as-glue era of v1.",
           domain="langchain.com", icon="langchain", color="#1C3C3C"),
    Entity("n8n", "agents", "Orchestration",
           "Visual workflow automation that became an agent host.",
           domain="n8n.io", icon="n8n", color="#EA4B71", status="rising"),
    Entity("OpenRouter", "agents", "Routing",
           "Model-agnostic routing marketplace. Survives from v1 and grew.",
           domain="openrouter.ai", color="#6467F2"),
    Entity("Perplexity", "agents", "Routing",
           "Answer engine; v1 filed it as a tool, v2 as an agentic surface.",
           domain="perplexity.ai", icon="perplexity", color="#20808D",
           weight=1.1),

    # ---------------- 5. Domain-Specific & Scientific AI -------------------
    Entity("Synopsys.ai", "domain", "Commercial EDA",
           "DSO.ai / VSO.ai / TSO.ai -- AI-driven optimisation across "
           "design, verification and test.",
           domain="synopsys.com", color="#005BAC", weight=1.2),
    Entity("Cadence Cerebrus", "domain", "Commercial EDA",
           "Reinforcement-learning implementation optimisation; the "
           "commercial counterpart to AlphaChip.",
           domain="cadence.com", color="#0C8C4A", weight=1.15),
    Entity("Siemens Solido", "domain", "Commercial EDA",
           "ML for variation analysis and library characterisation. The "
           "third of the big three, missing from v2's first cut.",
           domain="sw.siemens.com", color="#009999", weight=1.1),
    Entity("Empyrean", "domain", "Commercial EDA",
           "China's leading EDA vendor and the sovereign-toolchain "
           "dimension. VERIFY how much of its flow is genuinely AI-driven.",
           domain="empyrean.com.cn", color="#B91C1C", ring=1),

    Entity("AlphaChip", "domain", "Open & Research EDA",
           "RL floorplanning from Google DeepMind, used on TPU layouts. "
           "The most-cited AI-for-EDA result there is, and absent from "
           "v2's first cut.",
           domain="deepmind.google", icon="googledeepmind", color="#1A73E8",
           weight=1.3, status="rising"),
    Entity("OpenROAD", "domain", "Open & Research EDA",
           "Open, autonomous RTL-to-GDS flow. The substrate most academic "
           "AI-for-EDA work is actually built and measured on.",
           domain="theopenroadproject.org", color="#0E7C66", weight=1.25,
           status="rising"),
    Entity("SemiKong", "domain", "Open & Research EDA",
           "Open LLM for semiconductor process and device engineering. "
           "Kept from v1 -- still the flagship of domain-specific EDA AI.",
           domain="semikong.ai", color="#7A5CFF", weight=1.2),
    Entity("ChipNeMo", "domain", "Open & Research EDA",
           "NVIDIA's domain-adapted LLM for chip-design assistance.",
           domain="nvidia.com", icon="nvidia", color="#76B900"),
    Entity("RTL-Coder", "domain", "Open & Research EDA",
           "Open models for RTL generation; the academic line of work on "
           "LLMs that write Verilog.",
           color="#6366F1", ring=1, status="rising"),

    Entity("Med-Gemini", "domain", "Medicine",
           "Successor posture to v1's Med-PaLM: multimodal clinical "
           "reasoning.",
           domain="deepmind.google", icon="googledeepmind", color="#1A73E8",
           weight=1.1),
    Entity("PathAI", "domain", "Medicine",
           "Computational pathology. Survives from v1.",
           domain="pathai.com", color="#2B6CB0"),
    Entity("Tempus AI", "domain", "Medicine",
           "Clinical and molecular data platform.",
           domain="tempus.com", color="#00A3AD", ring=1),

    Entity("AlphaFold / Isomorphic", "domain", "Life Sciences",
           "Structure prediction turned into a drug-discovery company.",
           domain="isomorphiclabs.com", color="#2B4C9B", weight=1.2),
    Entity("Evo / Arc Institute", "domain", "Life Sciences",
           "Genome-scale foundation models. NEW IN v2.",
           domain="arcinstitute.org", color="#1B3A6B", status="rising"),

    Entity("Harvey", "domain", "Law & Finance",
           "Legal-domain agentic workflows. NEW IN v2.",
           domain="harvey.ai", color="#2D3B7A", status="rising"),

    Entity("Elicit", "domain", "Research Tooling",
           "Systematic-review and evidence-synthesis agent.",
           domain="elicit.com", color="#3B82F6"),
    Entity("Litmaps", "domain", "Research Tooling",
           "Citation-graph literature mapping. Survives from v1.",
           domain="litmaps.com", color="#00A3A3", ring=1),
    Entity("NotebookLM", "domain", "Research Tooling",
           "Grounded notebook over your own corpus. Promoted out of v1's "
           "agent-tool list.",
           domain="notebooklm.google.com", icon="google", color="#4285F4"),
    Entity("Earth-2", "domain", "Climate & Earth",
           "NVIDIA's climate and weather emulation stack.",
           domain="nvidia.com", icon="nvidia", color="#0EA5E9",
           status="rising"),
    Entity("GraphCast", "domain", "Climate & Earth",
           "Google DeepMind's learned medium-range weather model.",
           domain="deepmind.google", icon="googledeepmind", color="#1A73E8",
           status="rising", ring=1),

    # ---------------- 6. Embodied AI & Humanoids ---------------------------
    Entity("Tesla Optimus", "embodied", "US Humanoids",
           "Vertically integrated humanoid programme; Fremont lines coming "
           "up. The most-watched and most-disputed numbers in the layer.",
           domain="tesla.com", icon="tesla", color="#E31937", weight=1.4,
           status="rising"),
    Entity("Figure", "embodied", "US Humanoids",
           "Figure 03 generation; among the better-documented commercial "
           "deployment records.",
           domain="figure.ai", color="#111111", weight=1.35,
           status="rising"),
    Entity("Agility Robotics", "embodied", "US Humanoids",
           "Digit, in real warehouse duty. Logistics-first rather than "
           "general-purpose.",
           domain="agilityrobotics.com", color="#0E7C86", weight=1.2,
           status="rising"),
    Entity("Boston Dynamics", "embodied", "US Humanoids",
           "Electric Atlas; Hyundai-backed. The oldest credible locomotion "
           "pedigree.",
           domain="bostondynamics.com", color="#0B5FA5", weight=1.2),
    Entity("Apptronik", "embodied", "US Humanoids",
           "Apollo; NASA and industrial lineage.",
           domain="apptronik.com", color="#F26722"),
    Entity("1X", "embodied", "EU Humanoids",
           "NEO home humanoid; a consumer-first bet.",
           domain="1x.tech", color="#1A1A1A", status="rising"),
    Entity("NEURA Robotics", "embodied", "EU Humanoids",
           "4NE1; cognitive-robotics positioning.",
           domain="neura-robotics.com", color="#E2001A", ring=1),

    Entity("Unitree", "embodied", "China Humanoids",
           "The volume leader by a wide margin. G1 / H2 at prices that "
           "broke the research-platform market open.",
           domain="unitree.com", color="#00A0E9", weight=1.35,
           status="rising"),
    Entity("UBTECH", "embodied", "China Humanoids",
           "Walker series; early industrial orders.",
           domain="ubtrobot.com", color="#0066CC", ring=1),

    Entity("Physical Intelligence", "embodied", "Robot Foundation Models",
           "pi-series generalist robot policies. NEW IN v2 and conceptually "
           "central: the 'LLM moment' for actuation.",
           domain="physicalintelligence.company", color="#E8470A",
           weight=1.25, status="rising"),
    Entity("Skild AI", "embodied", "Robot Foundation Models",
           "Omni-bodied robot brain. NEW IN v2.",
           domain="skild.ai", color="#5B2BD9", status="rising"),
    Entity("NVIDIA GR00T", "embodied", "Robot Foundation Models",
           "Humanoid foundation model plus the Isaac simulation stack -- "
           "the bridge from the silicon layer straight to the body layer.",
           domain="nvidia.com", icon="nvidia", color="#76B900", weight=1.2,
           status="rising"),

    # ---------------- 7. Evaluation, Safety & Governance -------------------
    Entity("LMArena", "governance", "Benchmarks & Arenas",
           "Human-preference leaderboard; the closest thing the field has "
           "to a public scoreboard.",
           domain="lmarena.ai", color="#2563EB", weight=1.25,
           status="rising"),
    Entity("Artificial Analysis", "governance", "Benchmarks & Arenas",
           "Independent intelligence, speed and price benchmarking.",
           domain="artificialanalysis.ai", color="#0EA5E9",
           status="rising"),
    Entity("HELM", "governance", "Benchmarks & Arenas",
           "Stanford CRFM's holistic evaluation framework.",
           domain="crfm.stanford.edu", color="#8C1515"),
    Entity("SWE-bench", "governance", "Benchmarks & Arenas",
           "Real-repository software tasks; what the coding-agent layer is "
           "actually judged on.",
           domain="swebench.com", color="#334155", ring=1),
    Entity("VerilogEval", "governance", "Benchmarks & Arenas",
           "NVIDIA's benchmark for Verilog generation; what the RTL-writing "
           "models are scored on.",
           domain="nvidia.com", icon="nvidia", color="#76B900", ring=1),
    Entity("Epoch AI", "governance", "Benchmarks & Arenas",
           "Compute, cost and capability trend tracking.",
           domain="epoch.ai", color="#0D9488", ring=1),

    Entity("Weights & Biases", "governance", "Observability",
           "Experiment tracking and model lineage.",
           domain="wandb.ai", color="#FFBE00", weight=1.1),
    Entity("LangSmith", "governance", "Observability",
           "Agent tracing and evaluation.",
           domain="langchain.com", icon="langchain", color="#1C3C3C"),

    Entity("METR", "governance", "Safety Evaluation",
           "Dangerous-capability and autonomy evaluations on frontier "
           "models before release.",
           domain="metr.org", color="#DC2626", weight=1.15,
           status="rising"),
    Entity("UK AISI", "governance", "Safety Evaluation",
           "State-backed pre-deployment testing of frontier models.",
           domain="aisi.gov.uk", color="#1D4ED8", status="rising"),
    Entity("Apollo Research", "governance", "Safety Evaluation",
           "Deception and scheming evaluations.",
           domain="apolloresearch.ai", color="#7C3AED", ring=1),

    Entity("EU AI Act", "governance", "Regulation",
           "The first broad binding AI statute; risk-tiered obligations "
           "that reach back down the whole stack.",
           domain="artificialintelligenceact.eu", color="#003399",
           weight=1.35, status="rising"),
    Entity("NIST AI RMF", "governance", "Regulation",
           "The voluntary framework most US enterprise compliance is "
           "written against.",
           domain="nist.gov", color="#1F4E79", weight=1.1),
    Entity("ISO/IEC 42001", "governance", "Regulation",
           "Certifiable AI management-system standard.",
           domain="iso.org", color="#CA8A04", ring=1),

    # ---------------- 8. Humans & Humanoids --------------------------------
    #  These four are drawn as actual vector FIGURES, not logo cards.
    Entity("Human", "human", "People",
           "The end user, and still the only entity in this diagram that "
           "sets the goals.",
           color="#D9A520", weight=2.4),
    Entity("Engineer", "human", "People",
           "Designer, researcher, developer -- the layer that steers the "
           "agent layer directly.",
           color="#BE8E1C", weight=2.0),
    Entity("Smart Humanoid", "human", "Humanoids",
           "Promoted in v2 from a single curiosity node to a peer of the "
           "human: it now consumes the whole stack and acts in the world.",
           color="#AAB4C0", weight=2.4, status="rising"),
    Entity("Robot Fleet", "human", "Humanoids",
           "Many bodies, one policy. The multiplicity is the point.",
           color="#97A2AE", weight=1.9, status="rising"),
]


# --------------------------------------------------------------------------- #
#  Relations.  v1 wired every node of a layer to every node of the next
#  (a complete bipartite hairball, ~400 meaningless edges).  v2 names only
#  real, defensible dependencies -- far fewer edges, far more information.
# --------------------------------------------------------------------------- #

RELATIONS = [
    # --- fabrication ---
    Relation("ASML", "TSMC", "supplies", 1.4),
    Relation("ASML", "Samsung Foundry", "supplies"),
    Relation("ASML", "Intel Foundry", "supplies"),
    Relation("TSMC", "NVIDIA", "fabricates", 1.6),
    Relation("TSMC", "AMD", "fabricates", 1.2),
    Relation("TSMC", "Google TPU", "fabricates", 1.2),
    Relation("TSMC", "AWS Trainium", "fabricates"),
    Relation("TSMC", "Cerebras", "fabricates"),
    Relation("TSMC", "Groq", "fabricates"),
    Relation("TSMC", "Broadcom", "fabricates"),
    Relation("SK hynix", "NVIDIA", "supplies", 1.3),
    Relation("Micron", "NVIDIA", "supplies"),
    Relation("Micron", "AMD", "supplies"),
    Relation("SK hynix", "Google TPU", "supplies"),
    Relation("SK hynix", "AWS Trainium", "supplies"),
    Relation("Broadcom", "Google TPU", "codesigns", 1.2),

    # --- silicon -> compute ---
    Relation("NVIDIA", "Microsoft Azure", "powers", 1.5),
    Relation("NVIDIA", "AWS", "powers", 1.3),
    Relation("NVIDIA", "Oracle OCI", "powers", 1.2),
    Relation("NVIDIA", "CoreWeave", "powers", 1.4),
    Relation("NVIDIA", "Nebius", "powers"),
    Relation("NVIDIA", "Together AI", "powers"),
    Relation("NVIDIA", "Stargate", "powers", 1.3),
    Relation("AMD", "Microsoft Azure", "powers"),
    Relation("AMD", "Oracle OCI", "powers"),
    Relation("Google TPU", "Google Cloud", "powers", 1.5),
    Relation("AWS Trainium", "AWS", "powers", 1.4),

    # --- compute -> labs ---
    Relation("Microsoft Azure", "OpenAI", "hosts", 1.6),
    Relation("Stargate", "OpenAI", "hosts", 1.4),
    Relation("AWS", "Anthropic", "hosts", 1.5),
    Relation("Google Cloud", "Anthropic", "hosts", 1.2),
    Relation("Google Cloud", "Google DeepMind", "hosts", 1.5),
    Relation("Oracle OCI", "xAI", "hosts"),
    Relation("CoreWeave", "OpenAI", "hosts", 1.1),
    Relation("CoreWeave", "Mistral AI", "hosts"),
    Relation("Microsoft Azure", "Microsoft AI", "hosts"),
    Relation("Nebius", "Mistral AI", "hosts"),
    Relation("Together AI", "Hugging Face", "hosts"),
    Relation("Huawei Ascend", "DeepSeek", "powers", 0.7),
    Relation("Huawei Ascend", "Qwen", "powers", 0.7),

    # --- labs -> agent layer ---
    Relation("Anthropic", "MCP", "authored", 1.6),
    Relation("Google DeepMind", "A2A", "authored", 1.2),
    Relation("Anthropic", "Claude Code", "builds", 1.5),
    Relation("OpenAI", "OpenAI Codex", "builds", 1.4),
    Relation("Google DeepMind", "Gemini CLI", "builds", 1.2),
    Relation("Microsoft AI", "GitHub Copilot", "builds", 1.2),
    Relation("OpenAI", "GitHub Copilot", "serves", 1.1),
    Relation("Anthropic", "GitHub Copilot", "serves"),
    Relation("Anthropic", "Cursor", "serves", 1.2),
    Relation("OpenAI", "Cursor", "serves"),
    Relation("Anthropic", "Devin", "serves"),
    Relation("OpenAI", "Perplexity", "serves"),
    Relation("Anthropic", "OpenRouter", "serves"),
    Relation("OpenAI", "OpenRouter", "serves"),
    Relation("Cerebras", "OpenRouter", "serves"),
    Relation("Groq", "OpenRouter", "serves"),
    Relation("DeepSeek", "OpenRouter", "serves", 1.1),
    Relation("Qwen", "OpenRouter", "serves", 1.1),
    Relation("Mistral AI", "OpenRouter", "serves"),
    Relation("Moonshot / Kimi", "OpenRouter", "serves"),
    Relation("Z.ai / GLM", "OpenRouter", "serves"),
    Relation("Hugging Face", "LangGraph", "serves"),
    Relation("Hugging Face", "n8n", "serves"),
    Relation("Ai2 / OLMo", "Hugging Face", "publishes"),
    Relation("Cohere", "LangGraph", "serves"),
    Relation("Cohere", "OpenRouter", "serves"),
    Relation("xAI", "OpenRouter", "serves"),
    Relation("Meta Superintelligence Labs", "OpenRouter", "serves"),
    Relation("Meta Superintelligence Labs", "Hugging Face", "publishes"),

    # --- protocol spine (the v2 story) ---
    Relation("MCP", "Claude Code", "standardises", 1.5),
    Relation("MCP", "OpenAI Codex", "standardises", 1.3),
    Relation("MCP", "Cursor", "standardises", 1.2),
    Relation("MCP", "GitHub Copilot", "standardises", 1.2),
    Relation("MCP", "Gemini CLI", "standardises"),
    Relation("MCP", "Devin", "standardises"),
    Relation("MCP", "LangGraph", "standardises"),
    Relation("MCP", "n8n", "standardises"),
    Relation("A2A", "LangGraph", "standardises"),

    # --- agents -> domain ---
    Relation("Claude Code", "Harvey", "operates"),
    Relation("LangGraph", "Elicit", "operates"),
    Relation("LangGraph", "Harvey", "operates"),
    Relation("Perplexity", "Elicit", "adjacent"),
    Relation("n8n", "Tempus AI", "operates"),

    # --- labs -> domain (direct grounding) ---
    Relation("Google DeepMind", "Med-Gemini", "builds", 1.3),
    Relation("Google DeepMind", "AlphaFold / Isomorphic", "builds", 1.3),
    Relation("Google DeepMind", "NotebookLM", "builds", 1.1),
    Relation("NVIDIA", "Earth-2", "builds"),
    Relation("Google DeepMind", "GraphCast", "builds"),
    Relation("Mistral AI", "Harvey", "serves", 0.8),
    Relation("NotebookLM", "Litmaps", "adjacent"),

    # --- domain / labs -> embodied ---
    Relation("NVIDIA", "NVIDIA GR00T", "builds", 1.4),
    Relation("NVIDIA GR00T", "Figure", "enables"),
    Relation("NVIDIA GR00T", "Agility Robotics", "enables"),
    Relation("NVIDIA GR00T", "Apptronik", "enables"),
    Relation("NVIDIA GR00T", "Unitree", "enables"),
    Relation("NVIDIA GR00T", "Boston Dynamics", "enables"),
    Relation("Physical Intelligence", "Figure", "policies", 1.2),
    Relation("Physical Intelligence", "1X", "policies"),
    Relation("Skild AI", "Apptronik", "policies"),
    Relation("Google DeepMind", "Physical Intelligence", "research", 0.7),
    Relation("Claude Code", "Physical Intelligence", "tooling", 0.6),

    # --- embodied -> humanoid figure ---
    Relation("Tesla Optimus", "Smart Humanoid", "embodies", 1.5),
    Relation("Figure", "Smart Humanoid", "embodies", 1.4),
    Relation("Unitree", "Robot Fleet", "embodies", 1.4),
    Relation("Agility Robotics", "Robot Fleet", "embodies", 1.3),
    Relation("Boston Dynamics", "Smart Humanoid", "embodies", 1.2),
    Relation("Apptronik", "Robot Fleet", "embodies"),
    Relation("1X", "Smart Humanoid", "embodies", 1.1),
    Relation("UBTECH", "Robot Fleet", "embodies"),
    Relation("NEURA Robotics", "Robot Fleet", "embodies"),
    Relation("Physical Intelligence", "Smart Humanoid", "minds", 1.3),

    # --- everything -> people ---
    Relation("Claude Code", "Engineer", "serves", 1.5),
    Relation("OpenAI Codex", "Engineer", "serves", 1.3),
    Relation("Cursor", "Engineer", "serves", 1.2),
    Relation("GitHub Copilot", "Engineer", "serves", 1.2),
    Relation("SemiKong", "Engineer", "serves", 1.2),
    Relation("Synopsys.ai", "Engineer", "serves", 1.1),
    Relation("Cadence Cerebrus", "Engineer", "serves", 1.1),
    Relation("Elicit", "Engineer", "serves"),
    Relation("Litmaps", "Engineer", "serves"),
    Relation("Perplexity", "Human", "serves", 1.3),
    Relation("NotebookLM", "Human", "serves", 1.2),
    Relation("Med-Gemini", "Human", "serves", 1.2),
    Relation("PathAI", "Human", "serves"),
    Relation("Tempus AI", "Human", "serves"),
    Relation("Harvey", "Human", "serves"),
    Relation("Earth-2", "Human", "serves"),
    Relation("GraphCast", "Human", "serves"),
    Relation("AlphaFold / Isomorphic", "Human", "serves", 1.1),
    Relation("Evo / Arc Institute", "Human", "serves", 0.9),

    # --- data -> models -------------------------------------------------
    Relation("Common Crawl", "OpenAI", "trains", 1.3),
    Relation("Common Crawl", "Anthropic", "trains", 1.3),
    Relation("Common Crawl", "Google DeepMind", "trains", 1.3),
    Relation("Common Crawl", "Qwen", "trains"),
    Relation("Common Crawl", "DeepSeek", "trains"),
    Relation("Common Crawl", "Mistral AI", "trains"),
    Relation("Common Crawl", "Ai2 / OLMo", "trains"),
    Relation("LAION", "Hugging Face", "trains"),
    Relation("Dolma", "Ai2 / OLMo", "trains", 1.2),
    Relation("Synthetic Data", "OpenAI", "trains"),
    Relation("Synthetic Data", "Anthropic", "trains"),
    Relation("Synthetic Data", "DeepSeek", "trains"),
    Relation("Scale AI", "OpenAI", "labels", 1.2),
    Relation("Scale AI", "Meta Superintelligence Labs", "labels", 1.2),
    Relation("Surge AI", "Anthropic", "labels"),

    # --- retrieval -> agents --------------------------------------------
    Relation("pgvector", "MCP", "indexes", 1.2),
    Relation("pgvector", "LangGraph", "indexes"),
    Relation("Pinecone", "LangGraph", "indexes"),
    Relation("Pinecone", "n8n", "indexes"),
    Relation("Weaviate", "MCP", "indexes"),
    Relation("LanceDB", "Claude Code", "indexes"),

    # --- Meta's captive fleet -------------------------------------------
    Relation("NVIDIA", "Meta Infra", "powers", 1.3),
    Relation("Broadcom", "Meta Infra", "codesigns"),
    Relation("Meta Infra", "Meta Superintelligence Labs", "hosts", 1.4),

    # --- models / agents -> evaluation -----------------------------------
    Relation("OpenAI", "LMArena", "benchmarked", 1.2),
    Relation("Anthropic", "LMArena", "benchmarked", 1.2),
    Relation("Google DeepMind", "LMArena", "benchmarked", 1.2),
    Relation("DeepSeek", "LMArena", "benchmarked"),
    Relation("Qwen", "LMArena", "benchmarked"),
    Relation("xAI", "LMArena", "benchmarked"),
    Relation("Meta Superintelligence Labs", "LMArena", "benchmarked"),
    Relation("OpenAI", "Artificial Analysis", "benchmarked"),
    Relation("Mistral AI", "Artificial Analysis", "benchmarked"),
    Relation("Moonshot / Kimi", "Artificial Analysis", "benchmarked"),
    Relation("Z.ai / GLM", "Artificial Analysis", "benchmarked"),
    Relation("Ai2 / OLMo", "HELM", "benchmarked"),
    Relation("Cohere", "HELM", "benchmarked"),
    Relation("Claude Code", "SWE-bench", "benchmarked", 1.2),
    Relation("OpenAI Codex", "SWE-bench", "benchmarked"),
    Relation("Cursor", "SWE-bench", "benchmarked"),
    Relation("GitHub Copilot", "SWE-bench", "benchmarked"),
    Relation("Devin", "SWE-bench", "benchmarked"),
    Relation("Stargate", "Epoch AI", "benchmarked"),

    # --- observability ----------------------------------------------------
    Relation("LangGraph", "LangSmith", "instrumented", 1.3),
    Relation("n8n", "LangSmith", "instrumented"),
    Relation("Ai2 / OLMo", "Weights & Biases", "instrumented"),
    Relation("Mistral AI", "Weights & Biases", "instrumented"),
    Relation("Hugging Face", "Weights & Biases", "instrumented"),

    # --- safety evaluation ------------------------------------------------
    Relation("OpenAI", "METR", "audited", 1.2),
    Relation("Anthropic", "METR", "audited", 1.2),
    Relation("Google DeepMind", "UK AISI", "audited"),
    Relation("OpenAI", "UK AISI", "audited"),
    Relation("Anthropic", "Apollo Research", "audited"),

    # --- what the law actually reaches ------------------------------------
    Relation("Tesla Optimus", "EU AI Act", "in_scope"),
    Relation("Figure", "EU AI Act", "in_scope"),
    Relation("Med-Gemini", "EU AI Act", "in_scope"),
    Relation("Harvey", "EU AI Act", "in_scope"),
    Relation("PathAI", "NIST AI RMF", "in_scope"),
    Relation("Cadence Cerebrus", "ISO/IEC 42001", "in_scope"),

    # --- governance -> people ---------------------------------------------
    Relation("EU AI Act", "Human", "regulates", 1.4),
    Relation("EU AI Act", "Engineer", "regulates", 1.2),
    Relation("NIST AI RMF", "Engineer", "regulates", 1.1),
    Relation("ISO/IEC 42001", "Engineer", "regulates"),
    Relation("LMArena", "Human", "informs", 1.2),
    Relation("Artificial Analysis", "Engineer", "informs"),
    Relation("HELM", "Engineer", "informs"),
    Relation("SWE-bench", "Engineer", "informs"),
    Relation("Epoch AI", "Human", "informs"),
    Relation("METR", "Human", "informs"),
    Relation("UK AISI", "Human", "informs"),
    Relation("Apollo Research", "Engineer", "informs"),
    Relation("Weights & Biases", "Engineer", "informs"),
    Relation("LangSmith", "Engineer", "informs"),
    Relation("Smart Humanoid", "EU AI Act", "in_scope", 1.2),

    # --- EDA: who builds what -------------------------------------------
    Relation("Google DeepMind", "AlphaChip", "builds", 1.3),
    Relation("NVIDIA", "ChipNeMo", "builds"),
    Relation("Qwen", "SemiKong", "basis", 1.1),
    Relation("Hugging Face", "RTL-Coder", "serves"),
    Relation("CircuitNet", "AlphaChip", "trains", 1.1),
    Relation("CircuitNet", "OpenROAD", "trains"),

    # --- EDA: agents driving the flow ------------------------------------
    Relation("Claude Code", "OpenROAD", "operates", 1.1),
    Relation("Claude Code", "SemiKong", "operates", 1.2),
    Relation("OpenAI Codex", "Synopsys.ai", "operates"),
    Relation("Cursor", "ChipNeMo", "operates"),

    # --- EDA: the loop back down to silicon ------------------------------
    #     these tools are what design the chips the whole stack runs on
    Relation("AlphaChip", "Google TPU", "implements", 1.3),
    Relation("Synopsys.ai", "NVIDIA", "implements", 1.2),
    Relation("Cadence Cerebrus", "Broadcom", "implements", 1.1),
    Relation("Siemens Solido", "AMD", "implements"),
    Relation("ChipNeMo", "NVIDIA", "implements"),
    Relation("Empyrean", "Huawei Ascend", "implements"),
    Relation("OpenROAD", "Intel Foundry", "implements", 0.8),

    # --- EDA: how it is measured -----------------------------------------
    Relation("RTL-Coder", "VerilogEval", "benchmarked", 1.1),
    Relation("ChipNeMo", "VerilogEval", "benchmarked"),
    Relation("Claude Code", "VerilogEval", "benchmarked", 0.8),
    Relation("VerilogEval", "Engineer", "informs"),

    # --- EDA: who it serves ----------------------------------------------
    Relation("OpenROAD", "Engineer", "serves", 1.3),
    Relation("AlphaChip", "Engineer", "serves", 1.2),
    Relation("Siemens Solido", "Engineer", "serves", 1.1),
    Relation("RTL-Coder", "Engineer", "serves"),
    Relation("Empyrean", "Engineer", "serves"),
    Relation("Engineer", "OpenROAD", "curates", 1.0),

    # --- the loops that make it an ecosystem, not a pipeline ---
    Relation("Engineer", "SemiKong", "curates", 0.9),
    Relation("Engineer", "MCP", "extends", 1.1),
    Relation("Smart Humanoid", "Human", "assists", 1.6),
    Relation("Robot Fleet", "Engineer", "reports", 1.0),
    Relation("Engineer", "TSMC", "designs", 0.8),
]


# --------------------------------------------------------------------------- #
#  Short on-chart labels.  Long names collide badly on a ring, so anything
#  unwieldy gets an abbreviation here; the full name still shows on hover.
# --------------------------------------------------------------------------- #

SHORT = {
    "Siemens Solido": "Solido",
    "Artificial Analysis": "Artif. Analysis",
    "Weights & Biases": "W&B",
    "Apollo Research": "Apollo",
    "ISO/IEC 42001": "ISO 42001",
    "Synthetic Data": "Synthetic",
    "Common Crawl": "C. Crawl",
    "Samsung Foundry": "Samsung",
    "Intel Foundry": "Intel",
    "Google TPU": "TPU",
    "AWS Trainium": "Trainium",
    "Huawei Ascend": "Ascend",
    "Microsoft Azure": "Azure",
    "Oracle OCI": "Oracle",
    "Together AI": "Together",
    "Google DeepMind": "DeepMind",
    "Meta Superintelligence Labs": "Meta MSL",
    "Microsoft AI": "MAI",
    "Moonshot / Kimi": "Kimi",
    "Z.ai / GLM": "GLM",
    "Mistral AI": "Mistral",
    "Ai2 / OLMo": "OLMo",
    "GitHub Copilot": "Copilot",
    "Synopsys.ai": "Synopsys",
    "Cadence Cerebrus": "Cadence",
    "AlphaFold / Isomorphic": "AlphaFold",
    "Evo / Arc Institute": "Evo / Arc",
    "Tempus AI": "Tempus",
    "Tesla Optimus": "Optimus",
    "Agility Robotics": "Agility",
    "Boston Dynamics": "Boston Dyn.",
    "NEURA Robotics": "NEURA",
    "Physical Intelligence": "Physical Int.",
    "Skild AI": "Skild",
    "NVIDIA GR00T": "GR00T",
    "Inflection AI": "Inflection",
    "Stability AI": "Stability",
}

for _e in ENTITIES:
    if _e.name in SHORT:
        _e.short = SHORT[_e.name]


#: Edge colouring by relation kind.  Anything unlisted falls back to NEUTRAL.
RELATION_COLORS = {
    "supplies":     "#60A5FA",
    "fabricates":   "#38BDF8",
    "codesigns":    "#38BDF8",
    "powers":       "#22D3EE",
    "hosts":        "#818CF8",
    "authored":     "#C084FC",
    "builds":       "#A78BFA",
    "serves":       "#F472B6",
    "publishes":    "#FDA4AF",
    "standardises": "#8B5CF6",
    "underlies":    "#94A3B8",
    "operates":     "#FBBF24",
    "basis":        "#FCD34D",
    "adjacent":     "#FDE68A",
    "enables":      "#FB923C",
    "policies":     "#F97316",
    "minds":        "#FB7185",
    "embodies":     "#FDBA74",
    "research":     "#CBD5E1",
    "tooling":      "#CBD5E1",
    "curates":      "#34D399",
    "extends":      "#34D399",
    "assists":      "#6EE7B7",
    "reports":      "#6EE7B7",
    "designs":      "#A7F3D0",
}
NEUTRAL_EDGE = "#94A3B8"


# --------------------------------------------------------------------------- #
#  Convenience accessors
# --------------------------------------------------------------------------- #

def entities():
    return list(ENTITIES)


def by_name():
    return {e.name: e for e in ENTITIES}


def entities_of(layer_key: str):
    return [e for e in ENTITIES if e.layer == layer_key]


def groups_of(layer_key: str):
    """Sub-cluster names of a layer, in first-appearance order."""
    seen = []
    for e in entities_of(layer_key):
        if e.group not in seen:
            seen.append(e.group)
    return seen


def validate():
    """Fail loudly on typos in RELATIONS -- cheap insurance while curating."""
    known = set(by_name())
    bad = []
    for r in RELATIONS:
        if r.src not in known:
            bad.append("RELATIONS: unknown src %r" % r.src)
        if r.dst not in known:
            bad.append("RELATIONS: unknown dst %r" % r.dst)
    for e in ENTITIES:
        if e.layer not in LAYER_BY_KEY:
            bad.append("%r: unknown layer %r" % (e.name, e.layer))
        if e.status not in STATUSES:
            bad.append("%r: unknown status %r" % (e.name, e.status))
    slugs = {}
    for e in ENTITIES:
        slugs.setdefault(e.slug, []).append(e.name)
    for slug, names in slugs.items():
        if len(names) > 1:
            bad.append("slug collision %r: %s" % (slug, names))
    return bad


STATS = {
    "layers": len(LAYERS),
    "entities": len(ENTITIES),
    "relations": len(RELATIONS),
}


if __name__ == "__main__":
    problems = validate()
    print("v2 taxonomy:", STATS)
    for L in LAYERS:
        print("  z=%4.1f  %-9s %3d entities   groups=%s"
              % (L.z, L.key, len(entities_of(L.key)), groups_of(L.key)))
    if problems:
        print("\nPROBLEMS:")
        for p in problems:
            print("  -", p)
    else:
        print("\nno problems found.")
