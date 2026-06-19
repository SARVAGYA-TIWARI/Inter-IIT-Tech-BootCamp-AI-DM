"""
AI Dungeon Master — Streamlit Application
Full-featured UI with story panel, memory viewer, quest log, NPC tracker, evaluation.
"""

import streamlit as st
import os, sys, json
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# ─── Page Config (must be first Streamlit call) ───
st.set_page_config(
    page_title="AI Dungeon Master",
    page_icon="⚔️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ─── Imports ───
from src.memory.memory_manager import MemoryManager
from src.world.story_engine import StoryEngine, WorldInitializer
from src.llm.claude_backend import get_llm_backend
from src.evaluation.evaluator import DMEvaluator

# ─── Styling ───
st.markdown("""
<style>
  /* Dark parchment theme */
  .stApp { background-color: #0e0e14; }
  
  .dm-response {
    background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
    border-left: 4px solid #c9a84c;
    border-radius: 4px;
    padding: 16px 20px;
    margin: 8px 0;
    color: #e8d5b0;
    font-family: 'Georgia', serif;
    font-size: 15px;
    line-height: 1.7;
    white-space: pre-wrap;
  }
  .player-action {
    background: #1e1e2e;
    border-left: 4px solid #6e8efb;
    border-radius: 4px;
    padding: 10px 16px;
    margin: 6px 0;
    color: #a8b4f8;
    font-size: 14px;
    font-style: italic;
  }
  .quest-active {
    background: #1a2a1a;
    border: 1px solid #4a8c4a;
    border-radius: 6px;
    padding: 12px;
    margin: 6px 0;
  }
  .quest-available {
    background: #1e1e2e;
    border: 1px solid #555;
    border-radius: 6px;
    padding: 12px;
    margin: 6px 0;
  }
  .quest-completed {
    background: #1a1a2e;
    border: 1px solid #4a4a8c;
    border-radius: 6px;
    padding: 12px;
    margin: 6px 0;
    opacity: 0.75;
  }
  .quest-failed {
    background: #2a1a1a;
    border: 1px solid #8c4a4a;
    border-radius: 6px;
    padding: 12px;
    margin: 6px 0;
    opacity: 0.75;
  }
  .npc-card {
    background: #1a1a2e;
    border: 1px solid #444;
    border-radius: 8px;
    padding: 14px;
    margin: 8px 0;
  }
  .memory-event {
    background: #111122;
    border-left: 3px solid #c9a84c;
    padding: 8px 12px;
    margin: 4px 0;
    border-radius: 2px;
    font-size: 13px;
    color: #ccc;
  }
  .stat-box {
    background: #1a1a2e;
    border: 1px solid #333;
    border-radius: 8px;
    padding: 12px;
    text-align: center;
  }
  .turn-badge {
    display: inline-block;
    background: #c9a84c;
    color: #000;
    border-radius: 12px;
    padding: 2px 10px;
    font-size: 12px;
    font-weight: bold;
  }
  .importance-high { color: #ff6b6b; }
  .importance-med  { color: #ffa94d; }
  .importance-low  { color: #69db7c; }

  /* Scrollable story panel */
  .story-container { max-height: 65vh; overflow-y: auto; }

  /* Input box */
  .stTextInput > div > div > input {
    background-color: #1a1a2e;
    color: #e8d5b0;
    border: 1px solid #c9a84c;
    border-radius: 6px;
  }
  .stButton > button {
    background: linear-gradient(135deg, #c9a84c, #a07830);
    color: #000;
    font-weight: bold;
    border: none;
    border-radius: 6px;
  }
  h1, h2, h3 { color: #c9a84c !important; }
  .sidebar-title { color: #c9a84c; font-size: 20px; font-weight: bold; }
</style>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────
# SESSION STATE INITIALIZATION
# ─────────────────────────────────────────────────────────────

def init_session():
    if "initialized" not in st.session_state:
        st.session_state.initialized = False
        st.session_state.story_log = []        # List of {role, content, meta}
        st.session_state.turn_count = 0
        st.session_state.memory = None
        st.session_state.engine = None
        st.session_state.llm = None
        st.session_state.world_name = ""
        st.session_state.api_key_set = False
        st.session_state.eval_report = None
        st.session_state.data_path = "./data/session_" + datetime.now().strftime("%Y%m%d_%H%M%S")

init_session()


# ─────────────────────────────────────────────────────────────
# SIDEBAR
# ─────────────────────────────────────────────────────────────

with st.sidebar:
    st.markdown('<div class="sidebar-title">⚔️ AI Dungeon Master</div>', unsafe_allow_html=True)
    st.caption("Multi-Layer Memory System · Persistent World")
    st.divider()

    # API Key
    st.subheader("🔑 Setup")
    api_key = st.text_input("Anthropic API Key", type="password",
                             value=os.environ.get("ANTHROPIC_API_KEY", ""),
                             help="Get your key at console.anthropic.com")
    if api_key:
        os.environ["ANTHROPIC_API_KEY"] = api_key
        st.session_state.api_key_set = True

    use_mock = st.checkbox("Use Mock LLM (no API key needed)", value=not bool(api_key),
                           help="Mock mode returns scripted responses for testing")

    st.divider()
    
    # World Stats
    if st.session_state.initialized and st.session_state.memory:
        mem = st.session_state.memory
        snap = mem.get_full_memory_snapshot()
        stats = snap.get("stats", {})
        
        st.subheader("📊 Memory Stats")
        c1, c2 = st.columns(2)
        c1.metric("Turn", stats.get("current_turn", 0))
        c2.metric("Events", stats.get("total_events", 0))
        c1.metric("NPCs", stats.get("total_npcs", 0))
        c2.metric("Quests", stats.get("active_quests", 0))

    st.divider()

    # Controls
    st.subheader("🎮 Controls")
    
    if st.button("🆕 New Campaign", use_container_width=True):
        # Reset everything
        for key in ["initialized", "story_log", "turn_count", "memory",
                    "engine", "llm", "world_name", "eval_report"]:
            if key in st.session_state:
                del st.session_state[key]
        st.session_state.data_path = "./data/session_" + datetime.now().strftime("%Y%m%d_%H%M%S")
        st.rerun()
    
    if st.session_state.initialized:
        if st.button("📊 Run Evaluation", use_container_width=True):
            with st.spinner("Running evaluation suite…"):
                evaluator = DMEvaluator(st.session_state.memory, st.session_state.llm)
                report = evaluator.run_full_evaluation()
                evaluator.save_report(report, "./reports")
                st.session_state.eval_report = report
            st.success(f"Score: {report.overall_score:.1f}/100")

    st.divider()
    st.caption("Memory Layers: Working · Episodic · Semantic · Character · Quest")
    st.caption("Built with Claude claude-sonnet-4-6 · ChromaDB · Streamlit")


# ─────────────────────────────────────────────────────────────
# ENGINE INITIALIZATION
# ─────────────────────────────────────────────────────────────

def initialize_engine():
    """Set up memory manager, LLM, and story engine."""
    with st.spinner("Initializing the Dungeon Master…"):
        # Memory
        mm = MemoryManager(st.session_state.data_path)
        world_name, world_theme = WorldInitializer.initialize(mm)
        
        # LLM
        provider = "mock" if use_mock else "anthropic"
        llm = get_llm_backend(provider)
        
        # Story engine
        engine = StoryEngine(mm, llm, world_name, world_theme)
        
        # Store in session
        st.session_state.memory = mm
        st.session_state.llm = llm
        st.session_state.engine = engine
        st.session_state.world_name = world_name
        st.session_state.initialized = True
        
        # Generate opening
        opening = engine.generate_opening()
        st.session_state.story_log.append({
            "role": "dm",
            "content": opening,
            "meta": {"event_type": "opening", "turn_number": 0}
        })


# ─────────────────────────────────────────────────────────────
# MAIN TABS
# ─────────────────────────────────────────────────────────────

tab_story, tab_quests, tab_npcs, tab_memory, tab_eval = st.tabs([
    "⚔️ Adventure", "📜 Quest Log", "👥 NPCs", "🧠 Memory Viewer", "📊 Evaluation"
])


# ══════════════════════════════════════
# TAB 1: ADVENTURE / STORY PANEL
# ══════════════════════════════════════

with tab_story:
    st.title(f"⚔️ {st.session_state.world_name or 'The Shattered Realm'}")

    # Initialize on first load
    if not st.session_state.initialized:
        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            st.markdown("### Welcome, Adventurer")
            st.markdown("*An AI Dungeon Master awaits, powered by a 5-layer persistent memory system.*")
            st.markdown("---")
            st.markdown("**Features:**")
            st.markdown("- 🧠 5-layer memory: working, episodic, semantic, character, quest")
            st.markdown("- 👥 NPCs who remember you across 30+ turns")
            st.markdown("- 📜 Auto-updating quest log")
            st.markdown("- 🌍 Persistent world state with faction reputations")
            st.markdown("- 📊 Automated evaluation framework")
            st.markdown("---")
            if st.button("⚔️ Begin Adventure", use_container_width=True, type="primary"):
                initialize_engine()
                st.rerun()
    else:
        # Story log display
        with st.container():
            for entry in st.session_state.story_log:
                if entry["role"] == "dm":
                    meta = entry.get("meta", {})
                    turn = meta.get("turn_number", 0)
                    etype = meta.get("event_type", "")
                    badge = f'<span class="turn-badge">Turn {turn}</span>' if turn > 0 else ""
                    type_tag = f" · *{etype}*" if etype and etype != "opening" else ""
                    st.markdown(
                        f'{badge}{type_tag}<div class="dm-response">{entry["content"]}</div>',
                        unsafe_allow_html=True
                    )
                else:
                    st.markdown(
                        f'<div class="player-action">🗡️ {entry["content"]}</div>',
                        unsafe_allow_html=True
                    )

        st.divider()

        # Player input
        col_input, col_send = st.columns([5, 1])
        with col_input:
            player_input = st.text_input(
                "Your action",
                placeholder="What do you do? (e.g. 'I approach the hooded figure and ask who they are')",
                label_visibility="collapsed",
                key="player_input_box"
            )
        with col_send:
            send_btn = st.button("⚔️ Act", type="primary", use_container_width=True)

        # Quick action buttons
        st.markdown("**Quick Actions:**")
        qcols = st.columns(5)
        quick_actions = [
            ("🔍 Look around", "I look around carefully, taking in my surroundings."),
            ("🗣️ Talk to someone", "I look for someone to speak with."),
            ("🏃 Move on", "I continue moving forward, staying alert."),
            ("🎒 Check inventory", "I check what I'm carrying."),
            ("📋 Review quests", "I think about my current objectives and what I should do next."),
        ]
        for i, (label, action) in enumerate(quick_actions):
            if qcols[i].button(label, use_container_width=True, key=f"quick_{i}"):
                player_input = action
                send_btn = True

        # Process input
        if (send_btn or player_input) and player_input and player_input.strip():
            if st.session_state.engine:
                # Add player action to log
                st.session_state.story_log.append({
                    "role": "player",
                    "content": player_input.strip(),
                    "meta": {}
                })

                with st.spinner("The DM ponders…"):
                    dm_response, meta = st.session_state.engine.process_player_input(
                        player_input.strip()
                    )

                st.session_state.story_log.append({
                    "role": "dm",
                    "content": dm_response,
                    "meta": meta
                })
                st.session_state.turn_count = meta.get("turn_number", 0)
                st.rerun()

        # Location display
        if st.session_state.memory:
            loc = st.session_state.memory.working.current_location
            if loc and loc != "Unknown":
                st.caption(f"📍 Current Location: **{loc}**")


# ══════════════════════════════════════
# TAB 2: QUEST LOG
# ══════════════════════════════════════

with tab_quests:
    st.title("📜 Quest Log")

    if not st.session_state.initialized or not st.session_state.memory:
        st.info("Begin an adventure to see your quest log.")
    else:
        qm = st.session_state.memory.quests
        log = qm.get_quest_log_display()

        # Active Quests
        st.subheader(f"⚡ Active Quests ({len(log['active'])})")
        if log['active']:
            for q in log['active']:
                with st.container():
                    st.markdown(f'<div class="quest-active">', unsafe_allow_html=True)
                    st.markdown(f"**{q['name']}**")
                    st.markdown(f"*{q['description']}*")
                    if q.get('giver'):
                        st.caption(f"Given by: {q['giver']}")

                    # Objectives
                    st.markdown("**Objectives:**")
                    for obj in q.get('objectives', []):
                        icon = "✅" if obj.get('completed') else "○"
                        st.markdown(f"{icon} {obj.get('description', '')}")

                    # Notes
                    if q.get('notes'):
                        st.markdown("**Latest Update:**")
                        st.caption(q['notes'][-1])
                    
                    if q.get('rewards'):
                        st.caption(f"🎁 Reward: {q['rewards']}")
                    st.markdown('</div>', unsafe_allow_html=True)
        else:
            st.info("No active quests.")

        # Available Quests
        st.subheader(f"🔔 Available Quests ({len(log['available'])})")
        for q in log['available']:
            with st.expander(f"**{q['name']}**"):
                st.write(q['description'])
                if q.get('giver'):
                    st.caption(f"Talk to **{q['giver']}** to begin this quest.")
                if q.get('rewards'):
                    st.caption(f"🎁 Reward: {q['rewards']}")

        # Completed
        if log['completed']:
            st.subheader(f"✅ Completed ({len(log['completed'])})")
            for q in log['completed']:
                with st.expander(f"~~{q['name']}~~"):
                    st.write(q['description'])
                    if q.get('turn_completed'):
                        st.caption(f"Completed at turn {q['turn_completed']}")

        # Failed
        if log['failed']:
            st.subheader(f"❌ Failed ({len(log['failed'])})")
            for q in log['failed']:
                with st.expander(q['name']):
                    st.write(q['description'])


# ══════════════════════════════════════
# TAB 3: NPC TRACKER
# ══════════════════════════════════════

with tab_npcs:
    st.title("👥 NPC Tracker")

    if not st.session_state.initialized or not st.session_state.memory:
        st.info("Begin an adventure to see your NPC relationships.")
    else:
        npcs = st.session_state.memory.characters.get_all_npcs()
        if not npcs:
            st.info("No NPCs encountered yet.")
        else:
            for npc in sorted(npcs, key=lambda n: n.trust_score, reverse=True):
                with st.expander(f"**{npc.name}** — {npc.occupation} · {npc.get_attitude_description()}"):
                    col_left, col_right = st.columns(2)

                    with col_left:
                        st.markdown(f"**Location:** {npc.location or 'Unknown'}")
                        st.markdown(f"**Personality:** {', '.join(npc.personality_traits) if npc.personality_traits else 'Unknown'}")
                        if npc.background:
                            st.caption(npc.background[:200])

                    with col_right:
                        st.markdown("**Relationship:**")
                        trust_pct = int(npc.trust_score * 100)
                        hostile_pct = int(npc.hostility_score * 100)
                        st.progress(npc.trust_score, text=f"Trust: {trust_pct}%")
                        st.progress(npc.hostility_score, text=f"Hostility: {hostile_pct}%")
                        st.caption(f"Met {npc.times_met} time(s)")
                        if npc.first_met_turn:
                            st.caption(f"First met: Turn {npc.first_met_turn}")

                    # Promises
                    if npc.promises_to_player:
                        st.markdown("**Promises made to you:**")
                        for p in npc.promises_to_player[-3:]:
                            st.markdown(f"  - {p}")
                    if npc.promises_from_player:
                        st.markdown("**Your promises:**")
                        for p in npc.promises_from_player[-3:]:
                            st.markdown(f"  - {p}")

                    # Interaction history
                    if npc.interaction_history:
                        st.markdown("**Key Memories:**")
                        for entry in sorted(npc.interaction_history,
                                           key=lambda e: e.importance_score,
                                           reverse=True)[:3]:
                            st.markdown(
                                f'<div class="memory-event">[Turn {entry.turn_number}] {entry.content[:120]}</div>',
                                unsafe_allow_html=True
                            )

                    # Special flags
                    if npc.special_flags:
                        st.markdown("**Special Flags:**")
                        for flag, value in npc.special_flags.items():
                            st.badge(f"{flag}: {value}")


# ══════════════════════════════════════
# TAB 4: MEMORY VIEWER
# ══════════════════════════════════════

with tab_memory:
    st.title("🧠 Memory Viewer")
    st.caption("Live view of all 5 memory layers")

    if not st.session_state.initialized or not st.session_state.memory:
        st.info("Begin an adventure to view memory state.")
    else:
        mem = st.session_state.memory

        # Layer 1: Working Memory
        st.subheader("Layer 1: Working Memory (last 5 turns)")
        wm_data = mem.working.to_dict()
        recent = wm_data.get("turns", [])
        if recent:
            for turn in reversed(recent[-5:]):
                with st.expander(f"Turn {turn['turn_number']} — {turn['location']}"):
                    st.markdown(f"**Player:** {turn['player_input']}")
                    st.markdown(f"**DM:** {turn['dm_response'][:300]}…")
        else:
            st.info("No turns recorded yet.")

        st.divider()

        # Layer 2: Episodic Memory
        st.subheader(f"Layer 2: Episodic Memory ({mem.episodic.count()} events)")
        col_filter1, col_filter2 = st.columns(2)
        min_imp = col_filter1.slider("Min Importance", 0.0, 1.0, 0.3, 0.05)
        n_show = col_filter2.number_input("Show N events", 5, 50, 10)

        events = mem.episodic.retrieve_by_importance(
            n=int(n_show),
            current_turn=mem.working.current_turn,
            min_importance=min_imp
        )
        if events:
            for event in events:
                imp = event.importance_score
                imp_class = "importance-high" if imp >= 0.8 else "importance-med" if imp >= 0.5 else "importance-low"
                st.markdown(
                    f'<div class="memory-event">'
                    f'<strong>[Turn {event.turn_number}]</strong> '
                    f'<span class="{imp_class}">■ {imp:.2f}</span> '
                    f'<em>{event.event_type}</em> · {event.content[:200]}'
                    f'</div>',
                    unsafe_allow_html=True
                )
        else:
            st.info("No events match the filter.")

        st.divider()

        # Layer 3: World Memory
        st.subheader("Layer 3: Semantic World Memory")
        world_state = mem.world.get_full_state()
        wcol1, wcol2 = st.columns(2)

        with wcol1:
            st.markdown("**Locations:**")
            for loc_name, loc_data in world_state.get("locations", {}).items():
                disc = "🔍" if loc_data.get("discovered") else "❓"
                st.markdown(f"{disc} **{loc_name}** — {loc_data.get('description', '')[:80]}…")

        with wcol2:
            st.markdown("**Factions:**")
            for fac_name, fac_data in world_state.get("factions", {}).items():
                rep = fac_data.get("player_reputation", 0.5)
                rep_icon = "💚" if rep > 0.7 else "🤝" if rep > 0.3 else "❤️"
                st.markdown(f"{rep_icon} **{fac_name}** — Rep: {rep:.0%}")

        if world_state.get("player_changes"):
            st.markdown("**World Changes by Player:**")
            for change in world_state["player_changes"][-5:]:
                st.caption(f"[Turn {change['turn_number']}] {change['description']}")

        st.divider()

        # Layer 5: Quest Memory quick view
        st.subheader("Layer 5: Quest Memory")
        qlog = mem.quests.get_quest_log_display()
        for status, quests in qlog.items():
            if quests:
                st.markdown(f"**{status.capitalize()}:** {', '.join(q['name'] for q in quests)}")

        # Raw context package
        st.divider()
        st.subheader("🔬 Raw Context Package")
        st.caption("What the DM receives as memory context for the next turn")
        if st.button("Generate Context Sample"):
            ctx = mem.retrieve_context("sample query to see memory retrieval")
            ctx_display = {k: str(v)[:500] for k, v in ctx.items()}
            st.json(ctx_display)


# ══════════════════════════════════════
# TAB 5: EVALUATION
# ══════════════════════════════════════

with tab_eval:
    st.title("📊 Evaluation Dashboard")

    if not st.session_state.initialized:
        st.info("Begin an adventure, then run an evaluation from the sidebar.")
    else:
        report = st.session_state.eval_report

        if report is None:
            st.info("Click **Run Evaluation** in the sidebar to generate a report.")
            st.markdown("The evaluation system tests:")
            st.markdown("- **Short-Term Recall** (15%) — Last 5 turns retained correctly")
            st.markdown("- **Long-Term Recall** (40%) — Events from 20–30 turns ago recalled accurately")
            st.markdown("- **NPC Consistency** (25%) — NPCs remember prior encounters")
            st.markdown("- **Quest Consistency** (20%) — Quest states remain accurate")
        else:
            # Overall score
            score = report.overall_score
            score_color = "#4caf50" if score >= 80 else "#ff9800" if score >= 60 else "#f44336"
            st.markdown(
                f'<div style="text-align:center; padding:20px; background:#1a1a2e; border-radius:12px; margin-bottom:20px">'
                f'<div style="font-size:64px; font-weight:bold; color:{score_color}">{score:.1f}</div>'
                f'<div style="color:#ccc; font-size:18px">Overall Score / 100</div>'
                f'<div style="color:#888; font-size:13px">Session: {report.session_id} · {report.total_turns} turns</div>'
                f'</div>',
                unsafe_allow_html=True
            )

            # Category scores
            st.subheader("Category Scores")
            cats = [
                ("Short-Term Recall", report.short_term_score, 15),
                ("Long-Term Recall", report.long_term_score, 40),
                ("NPC Consistency", report.npc_score, 25),
                ("Quest Consistency", report.quest_score, 20),
            ]
            for cat_name, cat_score, weight in cats:
                col_name, col_bar, col_val = st.columns([2, 5, 1])
                col_name.markdown(f"**{cat_name}** *(weight: {weight}%)*")
                col_bar.progress(cat_score / 100)
                col_val.markdown(f"**{cat_score:.1f}**")

            st.divider()

            # Detailed results
            st.subheader("Test Results")
            result_tabs = st.tabs(["Short-Term", "Long-Term", "NPC", "Quest"])

            for tab_obj, results in zip(result_tabs, [
                report.short_term_results,
                report.long_term_results,
                report.npc_consistency_results,
                report.quest_consistency_results
            ]):
                with tab_obj:
                    for r in results:
                        icon = "✅" if r.passed else "❌"
                        score_pct = int(r.score * 100)
                        with st.expander(f"{icon} {r.test_name} — {score_pct}%"):
                            st.write(r.details)
                            if r.expected:
                                st.caption(f"Expected: {r.expected[:200]}")
                            if r.actual:
                                st.caption(f"Actual: {r.actual[:200]}")

            # Memory utilization
            st.divider()
            st.subheader("Memory Utilization")
            util = report.memory_utilization
            if util:
                mu_cols = st.columns(len(util))
                for col, (k, v) in zip(mu_cols, util.items()):
                    col.metric(k.replace("_", " ").title(), v)

            # Export
            st.divider()
            report_json = json.dumps(report.to_dict(), indent=2)
            st.download_button(
                "⬇️ Download Report (JSON)",
                data=report_json,
                file_name=f"eval_{report.session_id}.json",
                mime="application/json"
            )
