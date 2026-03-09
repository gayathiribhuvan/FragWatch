# 🧠 FragWatch — Memory Allocation Simulator

> An intelligent OS memory management simulator that visualizes dynamic RAM allocation, predicts fragmentation, and recommends optimal strategies in real time.

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=flat&logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?style=flat&logo=streamlit&logoColor=white)
![Plotly](https://img.shields.io/badge/Plotly-3F4F75?style=flat&logo=plotly&logoColor=white)
![Pandas](https://img.shields.io/badge/Pandas-150458?style=flat&logo=pandas&logoColor=white)

---

## 📌 What is FragWatch?

FragWatch simulates exactly what happens inside your computer's RAM when programs open and close. Your OS must constantly find free memory blocks, hand them to processes, and reclaim them when processes exit. Over time, this creates **external fragmentation** — scattered free holes that individually can't satisfy large requests even when total free memory is sufficient.

FragWatch makes this entire process **visible, interactive, and predictable.**

---

## ✨ Features

### Core Simulator
- **Interactive Memory Map** — real-time horizontal bar visualization of every memory block, color-coded per process
- **4 Allocation Strategies** — First Fit, Best Fit, Worst Fit, Next Fit — switchable live
- **Allocate / Deallocate / Compact** — add processes by name & size, free them, compact memory
- **Block Coalescing** — adjacent free blocks auto-merge after every deallocation
- **Strategy Comparison** — runs all 4 strategies on identical workloads and compares fragmentation side by side
- **4 Demo Scenarios** — Fragmentation Demo, Best vs Worst Fit, Compaction Needed, Out of Memory

### 🤖 Intelligence Layer
- **Workload Classifier** — detects your allocation pattern (Uniform, High Variance, Churn Heavy, Sequential) and recommends the optimal strategy using coefficient of variation and churn ratio heuristics
- **Fragmentation Predictor** — uses weighted linear regression on live session data to forecast fragmentation up to 10 operations ahead — no external dataset required
- **Auto-Compaction Engine** — monitors fragmentation trajectory and triggers intelligent alerts before memory failure, with configurable warning/critical thresholds

---

## 🧠 DSA Concepts

### Data Structures
| Structure | Usage |
|---|---|
| Doubly Linked List | Memory blocks — each node holds address, size, status, process info |
| Dynamic Partitioning | Blocks are split on allocation, merged on deallocation |

### Algorithms
| Algorithm | Strategy | Complexity |
|---|---|---|
| First Fit | First block ≥ requested size | O(n) |
| Best Fit | Smallest block ≥ requested size | O(n) |
| Worst Fit | Largest available block | O(n) |
| Next Fit | First Fit from last allocation point | O(n) amortized |
| Block Coalescing | Merge adjacent free blocks | O(n) |
| Memory Compaction | Relocate all processes, consolidate free space | O(n) |
| Weighted Linear Regression | Fragmentation trend prediction | O(n) |
| Workload Classification | CV + churn ratio heuristics | O(n) |

---

## 🚀 Setup & Run

```bash
# 1. Clone the repo
git clone https://github.com/YOUR_USERNAME/FragWatch.git
cd FragWatch

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the app
streamlit run app.py
```

Then open `http://localhost:8501` in your browser.

---

## 📁 Project Structure

```
FragWatch/
├── app.py            # Streamlit frontend — UI, charts, controls, intelligence panel
├── allocator.py      # Core DSA engine — memory block management, all 4 algorithms
├── intelligence.py   # Intelligence layer — classifier, predictor, compaction engine
├── requirements.txt  # Dependencies
└── README.md
```

---

## 🎬 Demo Scenarios

| Scenario | What It Demonstrates |
|---|---|
| 🧩 Fragmentation Demo | Allocate 6 processes, free alternates → scattered holes appear |
| ⚔️ Best vs Worst Fit | How strategy choice affects leftover block sizes |
| 🔧 Compaction Needed | Heavy fragmentation → compact → problem solved instantly |
| 💥 Out of Memory | Fill RAM, then try to over-allocate → allocation failure with log |

---

## 🎯 Intelligence Layer — How It Works

### Workload Classifier
Analyzes your session's allocation history using:
- **Coefficient of Variation (CV)** of process sizes → detects uniformity vs variance
- **Churn ratio** (frees / allocs) → detects high-turnover workloads
- **Consecutive allocation runs** → detects sequential burst patterns

Scores all 4 strategies dynamically and recommends the best fit with a confidence percentage.

### Fragmentation Predictor
Uses **weighted linear regression** where recent operations carry exponentially higher weight than older ones. Projects fragmentation % forward for the next 10 operations. No training data needed — your live session *is* the dataset.

### Auto-Compaction Engine
Combines current fragmentation, predicted trajectory, number of scattered free blocks, and user-configured thresholds to output one of three decisions: **Healthy / Monitor / Compact Now.**

---

## 📸 Screenshots


| Memory Map | Intelligence Panel |
|---|---|
| ![Memory Map](assets/memory_map.png) | ![Intelligence](assets/intelligence_panel.png) |

---

## 🛠️ Tech Stack

| Tool | Purpose |
|---|---|
| Python 3.10+ | Core language |
| Streamlit | Interactive web UI |
| Plotly | Memory map, gauges, forecast charts |
| Pandas | Block table rendering, strategy comparison |

---

## 📄 License

MIT License — free to use, modify, and distribute.
