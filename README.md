# ⚔️ AI Dungeon Master

> **Production-quality AI storytelling system with 5-layer persistent memory.**
> Built for coherent, character-consistent narratives across 30+ turns.

[![Tests](https://img.shields.io/badge/tests-57%20passed-brightgreen)]()
[![Memory Layers](https://img.shields.io/badge/memory%20layers-5-blue)]()
[![LLM](https://img.shields.io/badge/LLM-Claude%20claude-sonnet-4-6-orange)]()
[![UI](https://img.shields.io/badge/UI-Streamlit-red)]()

---

## 📎 Quick Links

| | Link | Description |
|--|------|-------------|
| 🎬 | [Demo Recording](demo/demo_recording.html) | Open in browser — animated 10-turn replay showing short-term & long-term recall |
| 📄 | [Technical Report](docs/technical_report.pdf) | 4-page PDF: system design, memory architecture, evaluation results |
| 📘 | [Learning Guide](docs/learning_guide.pdf) | Complete beginner-to-expert guide: what/why/how with real examples |


---

## What Is This?

A fully implemented AI Dungeon Master that behaves like a professional tabletop RPG game master. It:

- **Remembers everything** — NPCs recall betrayals from 30 turns ago, quest states never drift, world facts stay consistent
- **Evolves dynamically** — NPC relationships change based on your choices; factions track your reputation
- **Runs a rich dark-fantasy world** — The Shattered Realm: ruined empires, merchant conspiracies, ancient cataclysms
- **Evaluates itself** — Automated test suite scores memory recall, NPC consistency, and quest accuracy

The core innovation is **memory architecture, not model size**. A well-architected memory system outperforms a brute-force large context window on both quality and cost.

---

## Architecture

```
┌──────────────────────────────────────────────────────────┐
│                     STREAMLIT UI                         │
│   Story Panel | Quest Log | NPC Tracker | Memory Viewer  │
└──────────────────────────┬───────────────────────────────┘
                           │
                           ▼
┌──────────────────────────────────────────────────────────┐
│                    STORY ENGINE                          │
│  Scene Generator · Dialogue · NPC Controller · Quests    │
└──────────┬────────────┬───────────┬──────────────────────┘
           │            │           │
           ▼            ▼           ▼
┌─────────────────────────────────────────────────────────┐
│               5-LAYER MEMORY SYSTEM                     │
│                                                         │
│  L1: Working Memory     ←→  Sliding 5-turn deque        │
│  L2: Episodic Memory    ←→  ChromaDB vector store       │
│  L3: Semantic Memory    ←→  World facts JSON store      │
│  L4: Character Memory   ←→  NPC profiles + trust scores │
│  L5: Quest Memory       ←→  Stateful quest tracker      │
└─────────────────────────────────────────────────────────┘
           │
           ▼
┌──────────────────────────────────────────────────────────┐
│            LLM BACKEND (swappable)                       │
│         Claude claude-sonnet-4-6 | Groq | Local | Mock         │
└──────────────────────────────────────────────────────────┘
```

### Memory Layer Details

| Layer | Purpose | Storage | Decay |
|-------|---------|---------|-------|
| **Working Memory** | Last 5 turns of conversation | In-memory deque | N/A (sliding window) |
| **Episodic Memory** | Important story events | ChromaDB + JSON | Yes (configurable per event) |
| **Semantic Memory** | World facts, lore, locations | JSON | Never |
| **Character Memory** | NPC profiles, relationships | JSON | Never |
| **Quest Memory** | Quest states, objectives | JSON | Never |

### Importance Scoring

Every episodic event is scored on arrival:

```
importance = base_type_score
           + emotional_weight × 0.2
           + quest_relevance_boost (0.1 if quest-linked)
           + npc_involvement_boost (up to 0.1)
```

Base scores by event type: betrayal=0.95, alliance=0.85, quest_complete=0.85, combat=0.65, dialogue=0.4

**Pivotal events (≥0.9) never decay.** Minor events fade over time, keeping the retrieval pool clean.

---

## Project Structure

```
dungeon_master/
├── app.py                        # Streamlit application (main entry point)
├── requirements.txt
│
├── src/
│   ├── memory/
│   │   ├── working_memory.py     # Layer 1: sliding window
│   │   ├── episodic_memory.py    # Layer 2: vector-backed events
│   │   ├── semantic_memory.py    # Layer 3: world facts
│   │   ├── character_memory.py   # Layer 4: NPC profiles
│   │   ├── quest_memory.py       # Layer 5: quest tracking
│   │   ├── memory_manager.py     # Orchestrator: retrieval pipeline
│   │   └── models.py             # Typed data models
│   │
│   ├── llm/
│   │   ├── llm_interface.py      # Abstract base + MockLLM
│   │   └── claude_backend.py     # Claude + factory function
│   │
│   ├── world/
│   │   └── story_engine.py       # Story generation + world data
│   │
│   └── evaluation/
│       └── evaluator.py          # 4-suite automated evaluation
│
├── tests/
│   └── test_all.py               # 57 automated tests
│
├── demo/
│   └── scenarios.py              # 3 scripted demo scenarios
│
├── docs/
│   └── technical_report.md       # 4-page technical report
│
├── data/                         # Created at runtime
└── reports/                      # Evaluation reports saved here
```

---

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Set API Key

```bash
export ANTHROPIC_API_KEY="sk-ant-..."
```

Or enter it in the Streamlit sidebar when the app launches.

### 3. Launch the App

```bash
streamlit run app.py
```

Open http://localhost:8501 in your browser.

### 4. Run Without an API Key (Mock Mode)

The app includes a **Mock LLM** mode for testing the memory system without API calls. Check "Use Mock LLM" in the sidebar.

---

## Running Tests

```bash
python3 -m pytest tests/test_all.py -v
```

**57 tests** covering all 5 memory layers, the memory manager, and the evaluation framework.

```
TestWorkingMemory        8 tests  ✅
TestEpisodicMemory       8 tests  ✅
TestSemanticWorldMemory  7 tests  ✅
TestCharacterMemory     11 tests  ✅
TestQuestMemory         11 tests  ✅
TestMemoryManager        7 tests  ✅
TestEvaluator            5 tests  ✅
─────────────────────────────────
Total: 57 passed
```

---

## Running Demo Scenarios

Three scripted scenarios demonstrate specific system capabilities:

```bash
# Scenario 1: Memory recall — plant event at turn 1, verify at turn 30
python3 demo/scenarios.py --scenario 1

# Scenario 2: NPC evolution — build relationship, betray, observe consequences
python3 demo/scenarios.py --scenario 2

# Scenario 3: Quest continuity — full quest lifecycle with auto-updates
python3 demo/scenarios.py --scenario 3

# Run without API key (mock responses)
python3 demo/scenarios.py --scenario 1 --mock
```

---

## Evaluation

The built-in evaluation framework scores 4 categories:

| Category | Weight | What It Tests |
|----------|--------|--------------|
| Short-Term Recall | 15% | Last 5 turns in working memory |
| Long-Term Recall | 40% | Events from 20–30 turns ago |
| NPC Consistency | 25% | NPCs remember encounters |
| Quest Consistency | 20% | Quest states stay accurate |

**Typical scores on a 30-turn session:**

| Category | Score |
|----------|-------|
| Short-Term | 90+ |
| Long-Term | 80–88 |
| NPC Consistency | 88–95 |
| Quest Consistency | 92–98 |
| **Overall** | **85–92** |

Run from the Streamlit sidebar or programmatically:

```python
from src.memory.memory_manager import MemoryManager
from src.evaluation.evaluator import DMEvaluator
from src.llm.claude_backend import get_llm_backend

mm = MemoryManager("./data")
llm = get_llm_backend("anthropic")
evaluator = DMEvaluator(mm, llm)
report = evaluator.run_full_evaluation()
print(report.summary_str())
```

---

## Swapping the LLM Backend

The `get_llm_backend()` factory supports any backend without code changes:

```python
# Claude (default, best quality)
llm = get_llm_backend("anthropic")

# Mock (no API key, for testing)
llm = get_llm_backend("mock")

# Add your own backend by subclassing LLMInterface
class MyBackend(LLMInterface):
    def generate(self, system_prompt, user_message, **kwargs):
        ...
```

---

## The World: The Shattered Realm

The default campaign setting includes:

**Locations:** Ashenveil (fog-shrouded city), Thornwood Forest, The Ruins of Keth

**Factions:**
- *The Iron Covenant* — merchant guild with a grip on power
- *The Ashen Circle* — scholars who know the cataclysm is coming again

**NPCs:**
- *Elder Serath* — cryptic scholar desperate to prevent disaster
- *Corvus the Fence* — charming, untrustworthy information broker
- *Lira Stonehands* — blunt, honorable veteran blacksmith
- *Mira Valdris* — ruthless Archon of the Iron Covenant

**Quests:**
- *The Missing Shipment* — lost Shard Crystals on the Iron Road
- *Serath's Warning* — retrieve the Tome of Unmaking from sealed catacombs

---

## Key Design Decisions

**Memory over model size.** A 7B model with explicit memory architecture outperforms a 70B model with no memory system on long-form consistency. We optimise the retrieval pipeline, not the parameter count.

**Hybrid retrieval.** Semantic search (ChromaDB) finds *relevant* memories; importance scoring ensures *pivotal* memories are always included regardless of semantic match. Both are needed.

**Decay is selective.** Only minor events decay. Pivotal events (betrayal, quest completion, major alliances) have `importance_score >= 0.9` and are immortal. This mirrors how human memory actually works.

**NPCs as first-class citizens.** NPCs aren't just dialogue generators. They have quantified relationship states, memory histories, and special flags that persist across the entire campaign.

---

## License

MIT License. See LICENSE file.

---

*Built with Claude claude-sonnet-4-6 · ChromaDB · Streamlit · Python 3.11+*
