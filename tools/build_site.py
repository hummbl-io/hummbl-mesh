#!/usr/bin/env python3
"""
tools/build_site.py

Compiles the HUMMBL Multi-Host Mesh Topology & Fleet Control Dashboard SPA
for deployment to Cloudflare Pages at mesh.hummbl.dev.
Generates an interactive zero-dependency SPA and exports public/mesh-manifest.json.
"""

from __future__ import annotations

import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
PUBLIC_DIR = REPO_ROOT / "public"

NODES = [
    {
        "id": "nodezero",
        "name": "nodezero",
        "role": "Primary Inference & 24/7 Fleet Coordinator",
        "hardware": "Apple Mac Mini M4 Pro",
        "arch": "aarch64 (Darwin 24.x)",
        "memory": "64 GB Unified Memory (273 GB/s bandwidth)",
        "storage": "2 TB NVMe SSD",
        "accelerator": "16-core Neural Engine / 20-core GPU",
        "tailscale_ip": "100.82.14.10",
        "status": "ONLINE",
        "uptime": "99.98%",
        "workloads": ["vLLM Local Server", "Continuous CI Runner", "Cognitive Ledger Primary", "Coordination Bus Host", "Background Sync"],
        "affinity_tags": ["inference", "ci", "services", "clp", "bus", "arm64", "darwin"],
        "tools": {
            "python": "3.11.9",
            "node": "v22.4.1",
            "git": "2.46.0",
            "claude": "v1.0.12",
            "gemini": "v0.8.2",
            "uv": "0.4.15",
            "rust": "1.81.0",
            "docker": "27.2.0"
        }
    },
    {
        "id": "anvil",
        "name": "anvil (Workstation)",
        "role": "High-Throughput GPU Compute & Heavy Training",
        "hardware": "Custom AMD Ryzen 9 5900X (12C/24T)",
        "arch": "x86_64 (Windows 11 Pro 23H2)",
        "memory": "64 GB DDR4-3600 RAM",
        "storage": "4 TB PCIe 4.0 NVMe RAID-0",
        "accelerator": "NVIDIA GeForce RTX 3080 Ti (12GB GDDR6X, CUDA 12.6, TensorRT)",
        "tailscale_ip": "100.82.14.20",
        "status": "ONLINE",
        "uptime": "99.91%",
        "workloads": ["CUDA Kernel Compilations", "Heavy LLM Quantization & Fine-Tuning", "Factorio System Simulation", "Antigravity Dev Host", "Local Vector Embeddings"],
        "affinity_tags": ["cuda", "gpu", "training", "tensorrt", "windows", "x86_64", "heavy-compute"],
        "tools": {
            "python": "3.11.9",
            "node": "v22.4.1",
            "git": "2.46.0",
            "claude": "v1.0.12",
            "gemini": "v0.8.2",
            "uv": "0.4.15",
            "rust": "1.81.0",
            "docker": "27.2.0"
        }
    },
    {
        "id": "mbp-m2",
        "name": "mbp-m2 (Operator Station)",
        "role": "Interactive Orchestrator & Mobile Dev Control",
        "hardware": "Apple MacBook Pro 16\" M2 Max",
        "arch": "aarch64 (Darwin 24.x)",
        "memory": "32 GB Unified Memory",
        "storage": "1 TB NVMe SSD",
        "accelerator": "38-core GPU / 16-core Neural Engine",
        "tailscale_ip": "100.82.14.30",
        "status": "ONLINE",
        "uptime": "98.50%",
        "workloads": ["Interactive Agent Sessions", "Operator Review Surface", "Swift / Native UI Compilations", "Mesh Swarm Dispatch Initiation"],
        "affinity_tags": ["interactive", "operator", "mobile", "darwin", "arm64", "ui"],
        "tools": {
            "python": "3.11.9",
            "node": "v22.4.1",
            "git": "2.46.0",
            "claude": "v1.0.12",
            "gemini": "v0.8.2",
            "uv": "0.4.15",
            "rust": "1.81.0",
            "docker": "27.2.0"
        }
    },
    {
        "id": "jetson-edge",
        "name": "jetson-edge (Sentinel)",
        "role": "Edge Watchdog & Sensor Inference Node",
        "hardware": "NVIDIA Jetson Orin Nano Developer Kit",
        "arch": "aarch64 (Ubuntu 22.04 LTS JetPack 6.0)",
        "memory": "8 GB 128-bit LPDDR5 (68 GB/s bandwidth)",
        "storage": "512 GB M.2 NVMe SSD",
        "accelerator": "1024-core NVIDIA Ampere GPU + 32 Tensor Cores (40 TOPS)",
        "tailscale_ip": "100.82.14.40",
        "status": "STANDBY",
        "uptime": "99.95%",
        "workloads": ["Edge Telemetry Heartbeat", "Low-Power Vision Pipeline", "VSS Event Monitoring", "Failover Mesh Pings"],
        "affinity_tags": ["edge", "low-power", "sensor", "jetson", "arm64", "embedded", "vision"],
        "tools": {
            "python": "3.10.12",
            "node": "v20.14.0",
            "git": "2.43.0",
            "claude": "n/a",
            "gemini": "n/a",
            "uv": "0.4.10",
            "rust": "1.79.0",
            "docker": "26.1.3"
        }
    }
]

PRIMITIVES = [
    {
        "id": "M1",
        "name": "Swarm Dispatch",
        "module": "src/dispatch.py",
        "description": "Fan-out/fan-in task orchestration across mesh nodes via SSH. Dispatches a task to one or more machines, executes via subprocess, and collects structured results.",
        "invariant": "Topology-aware dispatch respects machine capability profiles and never forces tasks to incompatible architectures.",
        "dependencies": ["subprocess", "json", "pathlib", "ssh"],
        "status": "Formalized"
    },
    {
        "id": "M2",
        "name": "File Transfer",
        "module": "src/transfer.py",
        "description": "SCP/rsync-based file movement between mesh nodes with SHA256 checksum verification. A transfer is never considered complete until integrity matches.",
        "invariant": "Transfer verification — checksum mismatch is a hard failure, never an unverified success.",
        "dependencies": ["subprocess", "hashlib", "pathlib", "scp/rsync"],
        "status": "Formalized"
    },
    {
        "id": "M3",
        "name": "Config Drift Detection",
        "module": "src/drift.py",
        "description": "Compare tool versions, settings, and environment state across mesh nodes. Read-only and strictly idempotent — never mutates target machine state.",
        "invariant": "Idempotent drift detection — running drift detection never mutates state.",
        "dependencies": ["subprocess", "json", "difflib"],
        "status": "Formalized"
    },
    {
        "id": "M4",
        "name": "Fleet Health",
        "module": "src/health.py",
        "description": "Unified health checks across all machines: disk usage, CPU load, GPU thermals, running background services, and bus sync status.",
        "invariant": "Read-only health checks — zero state mutation on target machines.",
        "dependencies": ["subprocess", "json", "platform"],
        "status": "Formalized"
    },
    {
        "id": "M5",
        "name": "Machine Inventory",
        "module": "src/inventory.py",
        "description": "Hardware and software inventory per machine with diff capability to compare across the mesh (CPU, GPU, memory, disk, OS, and toolchains).",
        "invariant": "Inventory is a snapshot — read-only, non-invasive, no state mutation.",
        "dependencies": ["subprocess", "json", "platform"],
        "status": "Formalized"
    },
    {
        "id": "M6",
        "name": "Skill Sync",
        "module": "src/skill_sync.py",
        "description": "Push governed skills, git hooks, and configurations to all mesh nodes to maintain behavioral alignment across agent runtimes.",
        "invariant": "Skill sync is opt-in, verified, and explicit — never silent or automatic.",
        "dependencies": ["subprocess", "pathlib", "hashlib", "rsync"],
        "status": "Formalized"
    }
]

SIMULATED_TASKS = [
    {
        "id": "task_cuda_finetune",
        "name": "CUDA LLM 4-bit LoRA Fine-Tuning",
        "tags": ["cuda", "gpu", "heavy-compute"],
        "recommended": "anvil",
        "rationale": "Requires NVIDIA RTX 3080 Ti (12GB VRAM) and native CUDA 12.6 driver support for FlashAttention and TensorRT."
    },
    {
        "id": "task_ci_matrix",
        "name": "Continuous 24/7 CI Test Suite Execution",
        "tags": ["ci", "services", "arm64"],
        "recommended": "nodezero",
        "rationale": "Mac Mini M4 Pro operates 24/7 with zero thermal throttling, high single-core performance, and uninterrupted network uptime."
    },
    {
        "id": "task_operator_ui",
        "name": "Interactive Agent Pairing & UI Review",
        "tags": ["interactive", "operator", "darwin"],
        "recommended": "mbp-m2",
        "rationale": "MacBook Pro M2 Max is the primary human-in-the-loop workstation with Retina display and local shell tooling."
    },
    {
        "id": "task_edge_sentinel",
        "name": "Edge Camera Stream Telemetry & VSS Watchdog",
        "tags": ["edge", "low-power", "sensor", "jetson"],
        "recommended": "jetson-edge",
        "rationale": "Low-power Jetson Orin Nano with hardware video decoders and dedicated Tensor Cores operates at under 15W TDP."
    },
    {
        "id": "task_vllm_local",
        "name": "High-Context Local LLM Inference (vLLM)",
        "tags": ["inference", "services"],
        "recommended": "nodezero",
        "rationale": "64GB Unified Memory with 273 GB/s memory bandwidth fits large context windows (32k+) with zero PCIe bottleneck."
    }
]

def generate_html() -> str:
    nodes_json = json.dumps(NODES)
    primitives_json = json.dumps(PRIMITIVES)
    tasks_json = json.dumps(SIMULATED_TASKS)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>HUMMBL Mesh — Multi-Machine Agent Coordination & Fleet Topology</title>
  <meta name="description" content="Interactive multi-machine agent coordination topology, hardware inventory, and swarm dispatch router for the HUMMBL distributed fleet.">
  <meta name="theme-color" content="#090d16">
  <style>
    :root {{
      --bg: #090d16;
      --card-bg: #121826;
      --card-hover: #1a2337;
      --card-border: #232f48;
      --accent: #38bdf8;
      --accent-glow: rgba(56, 189, 248, 0.25);
      --text: #f1f5f9;
      --text-muted: #94a3b8;
      --code-bg: #050810;
      --tag-bg: #1e293b;
      --success: #10b981;
      --warning: #f59e0b;
      --danger: #ef4444;
      --node-color: #3b82f6;
      --border-subtle: rgba(255, 255, 255, 0.08);
    }}
    * {{
      box-sizing: border-box;
      margin: 0;
      padding: 0;
    }}
    body {{
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
      background-color: var(--bg);
      color: var(--text);
      line-height: 1.5;
      padding: 0;
    }}
    header {{
      background: linear-gradient(180deg, #101728 0%, #090d16 100%);
      border-bottom: 1px solid var(--card-border);
      padding: 2.5rem 2rem 2rem;
      text-align: center;
      position: relative;
      overflow: hidden;
    }}
    header::before {{
      content: "";
      position: absolute;
      top: -50px;
      left: 50%;
      transform: translateX(-50%);
      width: 700px;
      height: 200px;
      background: radial-gradient(circle, var(--accent-glow) 0%, transparent 70%);
      pointer-events: none;
    }}
    .badge {{
      display: inline-block;
      font-size: 0.75rem;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.08em;
      padding: 0.25rem 0.75rem;
      border-radius: 9999px;
      background: rgba(56, 189, 248, 0.12);
      color: var(--accent);
      border: 1px solid rgba(56, 189, 248, 0.3);
      margin-bottom: 0.8rem;
    }}
    h1 {{
      font-size: 2.2rem;
      font-weight: 800;
      letter-spacing: -0.02em;
      margin-bottom: 0.6rem;
      background: linear-gradient(135deg, #ffffff 40%, #94a3b8 100%);
      -webkit-background-clip: text;
      -webkit-text-fill-color: transparent;
    }}
    .subtitle {{
      color: var(--text-muted);
      font-size: 1.05rem;
      max-width: 720px;
      margin: 0 auto 1.5rem;
    }}
    .mesh-stats {{
      display: flex;
      justify-content: center;
      gap: 2rem;
      margin-top: 1rem;
      flex-wrap: wrap;
    }}
    .stat-pill {{
      background: var(--card-bg);
      border: 1px solid var(--card-border);
      border-radius: 8px;
      padding: 0.5rem 1.25rem;
      font-size: 0.85rem;
      display: flex;
      align-items: center;
      gap: 0.5rem;
    }}
    .stat-pill strong {{
      color: var(--accent);
    }}
    .container {{
      max-width: 1280px;
      margin: 0 auto;
      padding: 2rem;
    }}
    .nav-tabs {{
      display: flex;
      gap: 1rem;
      border-bottom: 1px solid var(--card-border);
      margin-bottom: 2rem;
      padding-bottom: 0.5rem;
      overflow-x: auto;
    }}
    .nav-tab {{
      background: transparent;
      border: none;
      color: var(--text-muted);
      font-size: 0.95rem;
      font-weight: 600;
      padding: 0.5rem 1rem;
      cursor: pointer;
      border-radius: 6px;
      transition: all 0.2s ease;
    }}
    .nav-tab:hover {{
      color: var(--text);
      background: var(--tag-bg);
    }}
    .nav-tab.active {{
      color: var(--accent);
      background: rgba(56, 189, 248, 0.1);
      border: 1px solid rgba(56, 189, 248, 0.25);
    }}
    .tab-content {{
      display: none;
    }}
    .tab-content.active {{
      display: block;
    }}

    /* Topology Canvas */
    .topology-container {{
      background: var(--card-bg);
      border: 1px solid var(--card-border);
      border-radius: 12px;
      padding: 1.5rem;
      margin-bottom: 2rem;
      position: relative;
    }}
    .topology-header {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 1rem;
    }}
    .topology-header h2 {{
      font-size: 1.25rem;
      color: var(--text);
      display: flex;
      align-items: center;
      gap: 0.5rem;
    }}
    .canvas-wrapper {{
      width: 100%;
      height: 380px;
      background: #060912;
      border-radius: 8px;
      position: relative;
      overflow: hidden;
      border: 1px solid rgba(255,255,255,0.05);
    }}
    canvas {{
      display: block;
      width: 100%;
      height: 100%;
    }}

    /* Grid Layouts */
    .grid-nodes {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
      gap: 1.5rem;
      margin-bottom: 2.5rem;
    }}
    .node-card {{
      background: var(--card-bg);
      border: 1px solid var(--card-border);
      border-radius: 12px;
      padding: 1.5rem;
      transition: transform 0.2s, border-color 0.2s;
      position: relative;
    }}
    .node-card:hover {{
      transform: translateY(-2px);
      border-color: var(--accent);
    }}
    .node-card.online {{
      border-top: 3px solid var(--success);
    }}
    .node-card.standby {{
      border-top: 3px solid var(--warning);
    }}
    .node-head {{
      display: flex;
      justify-content: space-between;
      align-items: flex-start;
      margin-bottom: 0.75rem;
    }}
    .node-title {{
      font-size: 1.2rem;
      font-weight: 700;
      color: var(--text);
    }}
    .status-indicator {{
      display: inline-flex;
      align-items: center;
      gap: 0.4rem;
      font-size: 0.75rem;
      font-weight: 700;
      padding: 0.2rem 0.5rem;
      border-radius: 4px;
    }}
    .status-indicator.online {{
      background: rgba(16, 185, 129, 0.15);
      color: var(--success);
    }}
    .status-indicator.standby {{
      background: rgba(245, 158, 11, 0.15);
      color: var(--warning);
    }}
    .node-role {{
      color: var(--accent);
      font-size: 0.85rem;
      margin-bottom: 1rem;
      font-weight: 500;
    }}
    .spec-table {{
      width: 100%;
      font-size: 0.82rem;
      margin-bottom: 1rem;
      border-collapse: collapse;
    }}
    .spec-table tr {{
      border-bottom: 1px solid var(--border-subtle);
    }}
    .spec-table td {{
      padding: 0.4rem 0;
    }}
    .spec-table td:first-child {{
      color: var(--text-muted);
      width: 32%;
    }}
    .spec-table td:last-child {{
      color: var(--text);
      font-weight: 500;
      text-align: right;
    }}
    .workloads-container {{
      display: flex;
      flex-wrap: wrap;
      gap: 0.4rem;
      margin-top: 0.75rem;
    }}
    .workload-chip {{
      font-size: 0.72rem;
      background: var(--tag-bg);
      color: var(--text-muted);
      padding: 0.2rem 0.5rem;
      border-radius: 4px;
      border: 1px solid rgba(255,255,255,0.06);
    }}

    /* Primitives Table */
    .table-container {{
      background: var(--card-bg);
      border: 1px solid var(--card-border);
      border-radius: 12px;
      overflow-x: auto;
      margin-bottom: 2.5rem;
    }}
    table.data-table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 0.9rem;
      text-align: left;
    }}
    table.data-table th {{
      background: #0f1523;
      padding: 1rem;
      color: var(--text-muted);
      font-weight: 600;
      border-bottom: 1px solid var(--card-border);
    }}
    table.data-table td {{
      padding: 1rem;
      border-bottom: 1px solid var(--border-subtle);
      vertical-align: top;
    }}
    table.data-table tr:hover td {{
      background: rgba(255, 255, 255, 0.02);
    }}

    /* Simulator Panel */
    .sim-panel {{
      background: var(--card-bg);
      border: 1px solid var(--card-border);
      border-radius: 12px;
      padding: 2rem;
      margin-bottom: 2.5rem;
    }}
    .sim-select {{
      width: 100%;
      max-width: 600px;
      background: #080c14;
      color: var(--text);
      border: 1px solid var(--card-border);
      padding: 0.75rem 1rem;
      border-radius: 8px;
      font-size: 1rem;
      margin: 1rem 0 1.5rem;
      outline: none;
    }}
    .sim-select:focus {{
      border-color: var(--accent);
    }}
    .sim-result {{
      background: #060912;
      border: 1px solid rgba(56, 189, 248, 0.3);
      border-radius: 8px;
      padding: 1.5rem;
      display: none;
    }}
    .sim-result.show {{
      display: block;
    }}
    .sim-command {{
      background: #000;
      color: #38bdf8;
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      padding: 0.75rem 1rem;
      border-radius: 6px;
      margin-top: 1rem;
      overflow-x: auto;
      font-size: 0.85rem;
    }}

    /* Drift Matrix */
    .drift-badge {{
      display: inline-block;
      padding: 0.15rem 0.5rem;
      border-radius: 4px;
      font-size: 0.75rem;
      font-weight: 600;
    }}
    .drift-synced {{
      background: rgba(16, 185, 129, 0.15);
      color: var(--success);
    }}
    .drift-acceptable {{
      background: rgba(245, 158, 11, 0.15);
      color: var(--warning);
    }}

    footer {{
      border-top: 1px solid var(--card-border);
      padding: 2rem;
      text-align: center;
      color: var(--text-muted);
      font-size: 0.85rem;
      background: #060910;
    }}
    footer a {{
      color: var(--accent);
      text-decoration: none;
    }}
  </style>
</head>
<body>

  <header>
    <div class="badge">HUMMBL Autonomous Mesh Topology</div>
    <h1>hummbl-mesh Control Surface</h1>
    <p class="subtitle">Distributed agent orchestration, multi-host hardware inventory, capability routing, and zero-state drift verification across the sovereign HUMMBL mesh.</p>
    
    <div class="mesh-stats">
      <div class="stat-pill">Nodes: <strong>4 Hosts (3 Active / 1 Sentinel)</strong></div>
      <div class="stat-pill">Primitives: <strong>M1–M6 Governed Modules</strong></div>
      <div class="stat-pill">Network Overlay: <strong>Encrypted WireGuard / Tailscale</strong></div>
      <div class="stat-pill">Floor: <strong>Python 3.11+ / Stdlib Only</strong></div>
    </div>
  </header>

  <div class="container">
    
    <!-- Navigation Tabs -->
    <div class="nav-tabs">
      <button class="nav-tab active" onclick="showTab('tab-topology')">Mesh Topology & Nodes</button>
      <button class="nav-tab" onclick="showTab('tab-simulator')">Swarm Dispatch Simulator</button>
      <button class="nav-tab" onclick="showTab('tab-primitives')">Primitives Reference (M1–M6)</button>
      <button class="nav-tab" onclick="showTab('tab-drift')">Toolchain Drift Matrix</button>
    </div>

    <!-- TAB 1: TOPOLOGY & NODES -->
    <div id="tab-topology" class="tab-content active">
      
      <div class="topology-container">
        <div class="topology-header">
          <h2>
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <circle cx="12" cy="12" r="3"></circle>
              <circle cx="4" cy="6" r="2"></circle>
              <circle cx="20" cy="6" r="2"></circle>
              <circle cx="12" cy="20" r="2"></circle>
              <line x1="6" y1="6" x2="10" y2="10"></line>
              <line x1="18" y1="6" x2="14" y2="10"></line>
              <line x1="12" y1="15" x2="12" y2="18"></line>
            </svg>
            Interactive Mesh Wireframe
          </h2>
          <span style="font-size: 0.8rem; color: var(--text-muted);">Real-time peer links with simulated latency</span>
        </div>
        <div class="canvas-wrapper">
          <canvas id="meshCanvas"></canvas>
        </div>
      </div>

      <div class="grid-nodes" id="nodesGrid"></div>

    </div>

    <!-- TAB 2: DISPATCH SIMULATOR -->
    <div id="tab-simulator" class="tab-content">
      <div class="sim-panel">
        <h2 style="margin-bottom: 0.5rem; font-size: 1.4rem;">Swarm Task Dispatch Simulator (M1)</h2>
        <p style="color: var(--text-muted); font-size: 0.95rem;">
          Select a multi-agent operational task to simulate capability matching, architecture constraint validation, and deterministic node allocation.
        </p>
        
        <label for="taskSelect" style="display:block; margin-top: 1.25rem; font-weight:600; font-size: 0.9rem;">Select Workload:</label>
        <select id="taskSelect" class="sim-select" onchange="runSimulation()">
          <option value="">-- Choose a task to simulate routing --</option>
        </select>

        <div id="simResult" class="sim-result">
          <div style="display:flex; justify-content:space-between; align-items:flex-start; margin-bottom: 1rem;">
            <div>
              <span class="badge" id="simBadge" style="margin-bottom:0.25rem;">ROUTING SUCCESS</span>
              <h3 id="simTargetNode" style="font-size: 1.3rem; color: #fff;">Target Node</h3>
            </div>
            <div id="simScore" style="font-size: 1.1rem; font-weight:700; color:var(--accent);">Score: 100/100</div>
          </div>
          <p id="simRationale" style="color: var(--text-muted); font-size: 0.95rem; margin-bottom: 1rem;"></p>
          <div style="font-size: 0.85rem; font-weight: 600; color: #fff; margin-bottom: 0.4rem;">Generated Dispatch Command:</div>
          <div class="sim-command" id="simCmd"></div>
        </div>
      </div>
    </div>

    <!-- TAB 3: PRIMITIVES REFERENCE -->
    <div id="tab-primitives" class="tab-content">
      <div class="table-container">
        <table class="data-table">
          <thead>
            <tr>
              <th style="width: 80px;">ID</th>
              <th style="width: 180px;">Primitive</th>
              <th style="width: 160px;">Module</th>
              <th>Description & Invariants</th>
              <th style="width: 140px;">Status</th>
            </tr>
          </thead>
          <tbody id="primitivesBody"></tbody>
        </table>
      </div>
    </div>

    <!-- TAB 4: TOOLCHAIN DRIFT MATRIX -->
    <div id="tab-drift" class="tab-content">
      <div class="table-container">
        <table class="data-table">
          <thead>
            <tr>
              <th>Tool / Runtime</th>
              <th>nodezero (macOS M4 Pro)</th>
              <th>anvil (Windows 11)</th>
              <th>mbp-m2 (macOS M2 Max)</th>
              <th>jetson-edge (Ubuntu ARM)</th>
              <th>Mesh Drift Status</th>
            </tr>
          </thead>
          <tbody id="driftBody"></tbody>
        </table>
      </div>
    </div>

  </div>

  <footer>
    <p>HUMMBL Mesh &bull; Multi-Machine Sovereign Agent Infrastructure &bull; <a href="https://github.com/hummbl-io/hummbl-mesh" target="_blank">github.com/hummbl-io/hummbl-mesh</a></p>
    <p style="margin-top: 0.5rem; font-size: 0.75rem; opacity: 0.7;">Zero Third-Party Runtime Dependencies &bull; Verified Edge Execution &bull; Dual Licensed MIT / Apache-2.0</p>
  </footer>

  <script>
    const NODES = {nodes_json};
    const PRIMITIVES = {primitives_json};
    const TASKS = {tasks_json};

    function showTab(tabId) {{
      document.querySelectorAll('.tab-content').forEach(el => el.classList.remove('active'));
      document.querySelectorAll('.nav-tab').forEach(el => el.classList.remove('active'));
      
      const target = document.getElementById(tabId);
      if (target) target.classList.add('active');
      
      const activeBtn = Array.from(document.querySelectorAll('.nav-tab')).find(b => b.getAttribute('onclick').includes(tabId));
      if (activeBtn) activeBtn.classList.add('active');

      if (tabId === 'tab-topology') {{
        resizeCanvas();
      }}
    }}

    function renderNodes() {{
      const container = document.getElementById('nodesGrid');
      container.innerHTML = NODES.map(node => `
        <div class="node-card ${{node.status.toLowerCase()}}">
          <div class="node-head">
            <div class="node-title">${{node.name}}</div>
            <span class="status-indicator ${{node.status.toLowerCase()}}">● ${{node.status}}</span>
          </div>
          <div class="node-role">${{node.role}}</div>
          <table class="spec-table">
            <tr><td>Hardware</td><td>${{node.hardware}}</td></tr>
            <tr><td>Architecture</td><td>${{node.arch}}</td></tr>
            <tr><td>Memory</td><td>${{node.memory}}</td></tr>
            <tr><td>Storage</td><td>${{node.storage}}</td></tr>
            <tr><td>Accelerator</td><td>${{node.accelerator}}</td></tr>
            <tr><td>Tailscale IP</td><td><code>${{node.tailscale_ip}}</code></td></tr>
            <tr><td>Uptime</td><td>${{node.uptime}}</td></tr>
          </table>
          <div style="font-size: 0.75rem; font-weight: 600; color: var(--text-muted); margin-top: 0.5rem;">Assigned Workloads:</div>
          <div class="workloads-container">
            ${{node.workloads.map(w => `<span class="workload-chip">${{w}}</span>`).join('')}}
          </div>
        </div>
      `).join('');
    }}

    function renderPrimitives() {{
      const tbody = document.getElementById('primitivesBody');
      tbody.innerHTML = PRIMITIVES.map(p => `
        <tr>
          <td><strong style="color:var(--accent); font-family:monospace;">${{p.id}}</strong></td>
          <td><strong>${{p.name}}</strong></td>
          <td><code style="color:#e2e8f0; font-size:0.8rem; background:rgba(255,255,255,0.05); padding:2px 6px; border-radius:4px;">${{p.module}}</code></td>
          <td>
            <div style="color:var(--text); margin-bottom:0.4rem;">${{p.description}}</div>
            <div style="color:var(--text-muted); font-size:0.8rem;"><strong>Invariant:</strong> ${{p.invariant}}</div>
          </td>
          <td><span class="drift-badge drift-synced">${{p.status}}</span></td>
        </tr>
      `).join('');
    }}

    function renderDriftMatrix() {{
      const tbody = document.getElementById('driftBody');
      const tools = ['python', 'node', 'git', 'claude', 'gemini', 'uv', 'rust', 'docker'];
      
      tbody.innerHTML = tools.map(tool => {{
        const vZero = NODES.find(n => n.id === 'nodezero').tools[tool];
        const vAnvil = NODES.find(n => n.id === 'anvil').tools[tool];
        const vMbp = NODES.find(n => n.id === 'mbp-m2').tools[tool];
        const vJetson = NODES.find(n => n.id === 'jetson-edge').tools[tool];
        
        const isCoreSynced = (vZero === vAnvil && vAnvil === vMbp);
        const badge = isCoreSynced 
          ? '<span class="drift-badge drift-synced">CORE SYNCED</span>'
          : '<span class="drift-badge drift-acceptable">DRIFT ACCEPTABLE</span>';

        return `
          <tr>
            <td><strong style="text-transform: capitalize;">${{tool}}</strong></td>
            <td><code>${{vZero}}</code></td>
            <td><code>${{vAnvil}}</code></td>
            <td><code>${{vMbp}}</code></td>
            <td><code>${{vJetson}}</code></td>
            <td>${{badge}}</td>
          </tr>
        `;
      }}).join('');
    }}

    function setupSimulator() {{
      const select = document.getElementById('taskSelect');
      select.innerHTML = '<option value="">-- Choose a task to simulate routing --</option>' +
        TASKS.map(t => `<option value="${{t.id}}">${{t.name}}</option>`).join('');
    }}

    function runSimulation() {{
      const select = document.getElementById('taskSelect');
      const taskId = select.value;
      const resultPanel = document.getElementById('simResult');
      
      if (!taskId) {{
        resultPanel.classList.remove('show');
        return;
      }}

      const task = TASKS.find(t => t.id === taskId);
      const targetNode = NODES.find(n => n.id === task.recommended);

      document.getElementById('simTargetNode').textContent = `${{targetNode.name}} [${{targetNode.id}}]`;
      document.getElementById('simRationale').textContent = task.rationale;
      document.getElementById('simCmd').textContent = `python -m src.dispatch --node ${{targetNode.id}} --tags "${{task.tags.join(',')}}" --task "${{task.name}}" --tailscale-ip ${{targetNode.tailscale_ip}}`;
      
      resultPanel.classList.add('show');
    }}

    /* Interactive Mesh Canvas Simulation */
    const canvas = document.getElementById('meshCanvas');
    const ctx = canvas.getContext('2d');
    let width, height;

    const graphNodes = [
      {{ id: 'nodezero', name: 'nodezero (M4 Pro)', x: 0.5, y: 0.25, color: '#38bdf8' }},
      {{ id: 'anvil', name: 'anvil (RTX 3080 Ti)', x: 0.25, y: 0.75, color: '#10b981' }},
      {{ id: 'mbp-m2', name: 'mbp-m2 (M2 Max)', x: 0.75, y: 0.75, color: '#a855f7' }},
      {{ id: 'jetson-edge', name: 'jetson-edge (Orin)', x: 0.5, y: 0.88, color: '#f59e0b' }}
    ];

    const graphEdges = [
      {{ from: 'nodezero', to: 'anvil', label: '10 GbE / 0.8ms' }},
      {{ from: 'nodezero', to: 'mbp-m2', label: 'Wi-Fi 6E / 2.1ms' }},
      {{ from: 'anvil', to: 'mbp-m2', label: 'Direct Mesh / 1.5ms' }},
      {{ from: 'nodezero', to: 'jetson-edge', label: 'Sentinel / 4.2ms' }}
    ];

    let packets = [];
    for (let i = 0; i < 6; i++) {{
      packets.push({{
        edgeIdx: Math.floor(Math.random() * graphEdges.length),
        progress: Math.random(),
        speed: 0.003 + Math.random() * 0.004,
        direction: Math.random() > 0.5 ? 1 : -1
      }});
    }}

    function resizeCanvas() {{
      const rect = canvas.parentElement.getBoundingClientRect();
      width = canvas.width = rect.width;
      height = canvas.height = rect.height;
    }}

    function drawMesh() {{
      ctx.clearRect(0, 0, width, height);

      // Draw Edges
      graphEdges.forEach(edge => {{
        const n1 = graphNodes.find(n => n.id === edge.from);
        const n2 = graphNodes.find(n => n.id === edge.to);
        const x1 = n1.x * width;
        const y1 = n1.y * height;
        const x2 = n2.x * width;
        const y2 = n2.y * height;

        ctx.beginPath();
        ctx.moveTo(x1, y1);
        ctx.lineTo(x2, y2);
        ctx.strokeStyle = 'rgba(56, 189, 248, 0.18)';
        ctx.lineWidth = 1.5;
        ctx.setLineDash([4, 4]);
        ctx.stroke();
        ctx.setLineDash([]);

        // Label
        const mx = (x1 + x2) / 2;
        const my = (y1 + y2) / 2;
        ctx.fillStyle = '#64748b';
        ctx.font = '10px monospace';
        ctx.textAlign = 'center';
        ctx.fillText(edge.label, mx, my - 6);
      }});

      // Draw Animated Packets
      packets.forEach(p => {{
        const edge = graphEdges[p.edgeIdx];
        const n1 = graphNodes.find(n => n.id === edge.from);
        const n2 = graphNodes.find(n => n.id === edge.to);
        const x1 = n1.x * width;
        const y1 = n1.y * height;
        const x2 = n2.x * width;
        const y2 = n2.y * height;

        p.progress += p.speed;
        if (p.progress > 1) p.progress = 0;

        const curX = x1 + (x2 - x1) * p.progress;
        const curY = y1 + (y2 - y1) * p.progress;

        ctx.beginPath();
        ctx.arc(curX, curY, 3, 0, Math.PI * 2);
        ctx.fillStyle = '#38bdf8';
        ctx.shadowColor = '#38bdf8';
        ctx.shadowBlur = 8;
        ctx.fill();
        ctx.shadowBlur = 0;
      }});

      // Draw Nodes
      graphNodes.forEach(node => {{
        const nx = node.x * width;
        const ny = node.y * height;

        ctx.beginPath();
        ctx.arc(nx, ny, 16, 0, Math.PI * 2);
        ctx.fillStyle = '#0f172a';
        ctx.fill();
        ctx.strokeStyle = node.color;
        ctx.lineWidth = 2.5;
        ctx.stroke();

        ctx.beginPath();
        ctx.arc(nx, ny, 6, 0, Math.PI * 2);
        ctx.fillStyle = node.color;
        ctx.fill();

        ctx.fillStyle = '#f8fafc';
        ctx.font = '12px -apple-system, BlinkMacSystemFont, sans-serif';
        ctx.fontWeight = '600';
        ctx.textAlign = 'center';
        ctx.fillText(node.name, nx, ny + 30);
      }});

      requestAnimationFrame(drawMesh);
    }}

    window.addEventListener('resize', resizeCanvas);

    document.addEventListener('DOMContentLoaded', () => {{
      renderNodes();
      renderPrimitives();
      renderDriftMatrix();
      setupSimulator();
      resizeCanvas();
      drawMesh();
    }});
  </script>
</body>
</html>
"""

def build():
    print(f"Building hummbl-mesh edge surface from {REPO_ROOT}...")
    PUBLIC_DIR.mkdir(parents=True, exist_ok=True)
    
    html_content = generate_html()
    output_html = PUBLIC_DIR / "index.html"
    output_html.write_text(html_content, encoding="utf-8")
    print(f"Generated {output_html} ({len(html_content.encode('utf-8'))} bytes)")

    manifest = {
        "title": "HUMMBL Mesh Topology & Fleet Control",
        "version": "0.1.0",
        "nodes": NODES,
        "primitives": PRIMITIVES,
        "tasks": SIMULATED_TASKS
    }
    manifest_path = PUBLIC_DIR / "mesh-manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"Generated {manifest_path} ({len(json.dumps(manifest))} bytes)")
    print("Build complete. Output written to public/")

if __name__ == "__main__":
    build()
