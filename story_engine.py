"""
Story Generation Engine
Modular narrative system with 5 components:
1. Scene Generator
2. Dialogue Generator
3. NPC Controller
4. World State Manager
5. Quest Manager
"""

import re
import json
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from typing import List, Dict, Any, Optional, Tuple

from src.memory.memory_manager import MemoryManager
from src.llm.llm_interface import LLMInterface


# ─────────────────────────────────────────
# DEFAULT WORLD: The Shattered Realm
# ─────────────────────────────────────────

DEFAULT_WORLD = {
    "name": "The Shattered Realm",
    "theme": "Dark fantasy — a world fractured by an ancient cataclysm, where old empires crumble and new powers vie for dominance.",
    "locations": {
        "Ashenveil": {
            "description": "A fog-shrouded city built on the ruins of an ancient empire. Cobblestone streets wind between crumbling towers. The air smells of old ash and coal smoke.",
            "region": "The Heartlands",
            "notable_features": ["The Broken Spire", "The Merchant Quarter", "The Catacombs below"],
            "connected_to": ["Thornwood Forest", "The Iron Road"],
            "discovered": True,
            "player_notes": []
        },
        "Thornwood Forest": {
            "description": "An ancient forest where the trees grow twisted and dark. Strange lights flicker between the boughs at night. Few who enter alone return unchanged.",
            "region": "The Wildlands",
            "notable_features": ["The Elder Grove", "Witch's Hollow", "The Stone Circle"],
            "connected_to": ["Ashenveil", "The Ruins of Keth"],
            "discovered": False,
            "player_notes": []
        },
        "The Ruins of Keth": {
            "description": "What remains of the once-great city of Keth, shattered in the Cataclysm three centuries ago. Treasure hunters and cultists prowl its dangerous streets.",
            "region": "The Deadlands",
            "notable_features": ["The Sunken Citadel", "The Bone Markets", "The Forbidden Archive"],
            "connected_to": ["Thornwood Forest"],
            "discovered": False,
            "player_notes": []
        }
    },
    "factions": {
        "The Iron Covenant": {
            "description": "A merchant guild that controls trade across the Heartlands through bribery, espionage, and the occasional assassination.",
            "alignment": "lawful evil",
            "leader": "Archon Mira Valdris",
            "goals": ["Control all trade routes", "Suppress the old magic", "Install puppet rulers"],
            "player_reputation": 0.5,
            "members": ["Mira Valdris", "Corvus the Fence"],
            "history": ["Founded 80 years ago by a rogue noble", "Destroyed the Glassblower's Union in the Purge of Coins"]
        },
        "The Ashen Circle": {
            "description": "A secretive order of scholars and mages who believe the Cataclysm was not an accident — and that it is about to happen again.",
            "alignment": "chaotic neutral",
            "leader": "The Pale Archivist (unknown identity)",
            "goals": ["Prevent the Second Cataclysm", "Recover lost knowledge", "Break the Iron Covenant's grip on magic"],
            "player_reputation": 0.5,
            "members": ["Elder Serath"],
            "history": ["Predates the Cataclysm", "Hunted to near-extinction by the Iron Covenant"]
        }
    },
    "lore": [
        {"fact": "The Cataclysm occurred 300 years ago, shattering the Old Empire and breaking the sky itself for seven days.", "category": "history", "source": "world"},
        {"fact": "Magic in the Shattered Realm is unstable — spells sometimes produce unexpected results, especially near old ruins.", "category": "magic", "source": "world"},
        {"fact": "The Shard Crystals are fragments of whatever struck the world during the Cataclysm. They glow faintly and drive men mad over time.", "category": "objects", "source": "world"},
        {"fact": "Ashenveil sits atop the largest network of pre-Cataclysm catacombs in the known world. Most are sealed. Some have been opened.", "category": "locations", "source": "world"}
    ],
    "history": [
        {"event": "The Cataclysm shatters the Old Empire", "era": "300 years ago", "importance": "critical"},
        {"event": "Ashenveil founded on the ruins by survivors", "era": "280 years ago", "importance": "major"},
        {"event": "The Iron Covenant established, beginning the mercantile era", "era": "80 years ago", "importance": "major"}
    ]
}

DEFAULT_NPCS = [
    {
        "name": "Elder Serath",
        "occupation": "Scholar of the Ashen Circle",
        "location": "Ashenveil",
        "personality_traits": ["cryptic", "desperate", "brilliant", "paranoid"],
        "background": "An old scholar who has spent 40 years uncovering the truth of the Cataclysm. He knows more than he lets on, and fears what he knows.",
        "initial_trust": 0.55,
        "initial_hostility": 0.0
    },
    {
        "name": "Corvus the Fence",
        "occupation": "Information broker and smuggler",
        "location": "Ashenveil",
        "personality_traits": ["charming", "untrustworthy", "pragmatic", "greedy"],
        "background": "A well-connected smuggler who works for the Iron Covenant — but has his own agenda. He knows every secret in Ashenveil, for a price.",
        "initial_trust": 0.4,
        "initial_hostility": 0.1
    },
    {
        "name": "Lira Stonehands",
        "occupation": "Blacksmith and former soldier",
        "location": "Ashenveil",
        "personality_traits": ["blunt", "loyal", "scarred", "honorable"],
        "background": "A veteran of the last border wars who retired to smithing. She distrusts the Iron Covenant and has old military contacts. Potential ally.",
        "initial_trust": 0.6,
        "initial_hostility": 0.0
    },
    {
        "name": "Mira Valdris",
        "occupation": "Archon of the Iron Covenant",
        "location": "Ashenveil",
        "personality_traits": ["ruthless", "composed", "intelligent", "manipulative"],
        "background": "The iron-willed leader of the merchant guild. She is never without guards and never says what she means. A dangerous enemy and an unreliable ally.",
        "initial_trust": 0.3,
        "initial_hostility": 0.3
    }
]

DEFAULT_QUESTS = [
    {
        "name": "The Missing Shipment",
        "description": "A merchant caravan carrying Shard Crystals has gone missing on the Iron Road. The Iron Covenant wants answers — and the cargo.",
        "giver_npc": "Corvus the Fence",
        "location": "Ashenveil",
        "objectives": [
            {"id": "investigate", "description": "Investigate the Iron Road for signs of the lost caravan", "completed": False},
            {"id": "find_cargo", "description": "Locate the missing Shard Crystals", "completed": False},
            {"id": "report_back", "description": "Report findings to Corvus", "completed": False}
        ],
        "rewards": "50 gold coins and a favour from the Iron Covenant",
        "status": "available"
    },
    {
        "name": "Serath's Warning",
        "description": "Elder Serath believes the Second Cataclysm is imminent. He needs you to retrieve a specific tome from the sealed catacombs beneath Ashenveil.",
        "giver_npc": "Elder Serath",
        "location": "Ashenveil",
        "objectives": [
            {"id": "meet_serath", "description": "Meet with Elder Serath at the Scholar's Hall", "completed": False},
            {"id": "enter_catacombs", "description": "Find a way into the sealed catacombs", "completed": False},
            {"id": "retrieve_tome", "description": "Retrieve the Tome of Unmaking", "completed": False},
            {"id": "return_serath", "description": "Return the tome to Serath before the Iron Covenant finds it", "completed": False}
        ],
        "rewards": "Ancient knowledge and the gratitude of the Ashen Circle",
        "status": "available"
    }
]


class WorldInitializer:
    """Populates the world with default setting data."""
    
    @staticmethod
    def initialize(memory: MemoryManager, world_data: Dict = None, 
                   npc_data: List = None, quest_data: List = None):
        world_data = world_data or DEFAULT_WORLD
        npc_data = npc_data or DEFAULT_NPCS
        quest_data = quest_data or DEFAULT_QUESTS
        
        # Seed world memory
        memory.world.initialize_world({
            "locations": world_data.get("locations", {}),
            "factions": world_data.get("factions", {}),
            "lore": world_data.get("lore", []),
            "history": world_data.get("history", []),
        })
        
        # Register NPCs
        for npc in npc_data:
            memory.characters.register_npc(**npc)
        
        # Add quests
        for quest in quest_data:
            memory.quests.add_quest(**quest)
        
        return world_data.get("name", "Unknown World"), world_data.get("theme", "")


# ─────────────────────────────────────────
# SYSTEM PROMPT BUILDER
# ─────────────────────────────────────────

DM_PERSONA = """You are an expert, immersive Dungeon Master running a dark fantasy tabletop RPG campaign.

YOUR CORE RESPONSIBILITIES:
• Maintain absolute consistency with all established facts, events, and character interactions
• Remember what has happened — NPCs recall past meetings, promises made, betrayals suffered
• Drive narrative forward while honouring player choices and their consequences
• Balance action, tension, mystery, and character moments
• Make the world feel alive: weather, sounds, smells, ambience

YOUR NARRATIVE STYLE:
• Write in vivid second-person present tense ("You step into...", "The merchant's eyes narrow...")
• Keep responses 150-300 words unless combat or major scenes warrant more
• Every NPC has a distinct voice — gruff soldiers talk differently from cryptic scholars
• End each response with a clear sense of what options or paths are available (without listing them mechanically)
• Use environmental details to create atmosphere

MEMORY RULES (CRITICAL):
• If an NPC has met the player before, they MUST acknowledge this
• If the player made a promise, NPCs remember and may call it in
• If the player betrayed someone, word travels
• Quest states must remain consistent — never forget active objectives
• Location descriptions must match established facts

FORBIDDEN:
• Never contradict established world facts
• Never have NPCs forget previous interactions
• Never reset relationships between sessions
• Never break immersion with meta-commentary"""


class StoryEngine:
    """
    Central story generation engine.
    Coordinates memory retrieval, LLM generation, and post-processing.
    """

    def __init__(self, memory: MemoryManager, llm: LLMInterface,
                 world_name: str = "The Shattered Realm",
                 world_theme: str = ""):
        self.memory = memory
        self.llm = llm
        self.world_name = world_name
        self.world_theme = world_theme
        self._conversation_history = []  # Raw Claude message history for continuity

    def generate_opening(self) -> str:
        """Generate the campaign opening scene."""
        world_ctx = self.memory.world.get_world_context()
        
        system = f"""{DM_PERSONA}

WORLD: {self.world_name}
{self.world_theme}

{world_ctx}

This is the very beginning of the adventure. Set the scene dramatically."""

        opening = self.llm.generate(
            system_prompt=system,
            user_message="Begin the adventure. Describe the opening scene in vivid detail. Introduce the setting of Ashenveil and hint at the tensions simmering beneath its surface. End with something that demands the player's attention or a decision.",
            temperature=0.9
        )
        
        # Store as turn 0
        self._conversation_history.append({"role": "assistant", "content": opening})
        return opening

    def process_player_input(self, player_input: str,
                              active_npcs: List[str] = None) -> Tuple[str, Dict[str, Any]]:
        """
        Full pipeline: retrieve memory → build prompt → generate → post-process → update memory.
        Returns: (dm_response, metadata)
        """
        # ── 1. Detect context clues from player input ──
        detected_npcs = self._detect_npcs(player_input)
        all_npcs = list(set((active_npcs or []) + detected_npcs))

        # ── 2. Retrieve full memory context ──
        memory_ctx = self.memory.retrieve_context(player_input, all_npcs)

        # ── 3. Build layered system prompt ──
        system_prompt = self._build_system_prompt(memory_ctx)

        # ── 4. Add player message to history ──
        self._conversation_history.append({"role": "user", "content": player_input})

        # ── 5. Generate DM response ──
        if hasattr(self.llm, 'generate_with_history'):
            dm_response = self.llm.generate_with_history(
                system_prompt=system_prompt,
                conversation_history=self._conversation_history[-20:],  # Last 20 turns
                temperature=0.85
            )
        else:
            dm_response = self.llm.generate(
                system_prompt=system_prompt,
                user_message=player_input,
                temperature=0.85
            )

        # ── 6. Add DM response to history ──
        self._conversation_history.append({"role": "assistant", "content": dm_response})

        # ── 7. Classify event type and importance ──
        event_type, importance, npc_interactions = self._classify_event(
            player_input, dm_response, all_npcs
        )

        # ── 8. Update all memory layers ──
        self.memory.process_turn(
            player_input=player_input,
            dm_response=dm_response,
            location=self.memory.working.current_location,
            active_npcs=all_npcs,
            event_type=event_type,
            event_importance=importance,
            npc_interactions=npc_interactions
        )

        metadata = {
            "turn_number": self.memory.working.current_turn,
            "event_type": event_type,
            "importance": importance,
            "active_npcs": all_npcs,
            "memory_stats": memory_ctx.get("memory_stats", {})
        }

        return dm_response, metadata

    def _build_system_prompt(self, ctx: Dict[str, Any]) -> str:
        """Assemble the full DM system prompt from memory context."""
        parts = [DM_PERSONA, ""]
        parts.append(f"=== WORLD: {self.world_name} ===")
        if self.world_theme:
            parts.append(self.world_theme)

        if ctx.get("world_context"):
            parts.append(f"\n=== WORLD STATE ===\n{ctx['world_context']}")

        if ctx.get("quest_context") and ctx["quest_context"] != "No quests in log.":
            parts.append(f"\n=== ACTIVE QUESTS ===\n{ctx['quest_context']}")

        if ctx.get("historical_memories"):
            parts.append(f"\n=== RETRIEVED MEMORIES (important past events) ===\n{ctx['historical_memories']}")

        if ctx.get("npc_contexts"):
            parts.append(f"\n=== NPC RELATIONSHIP DATA ===\n{ctx['npc_contexts']}")

        parts.append(f"\n=== CURRENT SITUATION ===")
        parts.append(f"Turn: {ctx.get('current_turn', '?')} | Location: {ctx.get('current_location', 'Unknown')}")
        if ctx.get("active_npcs"):
            parts.append(f"NPCs present: {', '.join(ctx['active_npcs'])}")

        if ctx.get("recent_history"):
            parts.append(f"\n=== RECENT HISTORY (last 5 turns) ===\n{ctx['recent_history']}")

        return "\n".join(parts)

    def _detect_npcs(self, text: str) -> List[str]:
        """Detect NPC names mentioned in player input."""
        known_npcs = [npc.name for npc in self.memory.characters.get_all_npcs()]
        mentioned = []
        text_lower = text.lower()
        for name in known_npcs:
            if name.lower() in text_lower or name.split()[0].lower() in text_lower:
                mentioned.append(name)
        return mentioned

    def _classify_event(self, player_input: str, dm_response: str,
                         active_npcs: List[str]) -> Tuple[str, float, List[Dict]]:
        """
        Classify event type and importance from player action + DM response.
        Returns: (event_type, importance_score, npc_interactions)
        """
        combined = (player_input + " " + dm_response).lower()

        # Event classification
        if any(w in combined for w in ["attack", "fight", "combat", "sword", "kill", "slay", "battle", "wound", "dodge"]):
            event_type, importance = "combat", 0.75
        elif any(w in combined for w in ["betray", "stab in the back", "lie", "deceive", "trick"]):
            event_type, importance = "betrayal", 0.95
        elif any(w in combined for w in ["alliance", "ally", "join forces", "sworn", "oath"]):
            event_type, importance = "alliance", 0.85
        elif any(w in combined for w in ["discover", "find", "reveal", "uncover", "secret", "hidden"]):
            event_type, importance = "discovery", 0.7
        elif any(w in combined for w in ["quest", "mission", "task", "accept", "agree to"]):
            event_type, importance = "player_decision", 0.7
        elif any(w in combined for w in ["complete", "finish", "success", "defeat", "rescue"]):
            event_type, importance = "quest_complete", 0.85
        elif active_npcs:
            event_type, importance = "dialogue", 0.5
        else:
            event_type, importance = "general", 0.4

        # Build NPC interaction records
        npc_interactions = []
        for npc_name in active_npcs:
            trust_delta = 0.0
            hostility_delta = 0.0

            # Detect trust changes from response
            if any(w in combined for w in ["grateful", "thanks", "helped", "saved", "kind", "generous"]):
                trust_delta = 0.08
            if any(w in combined for w in ["betray", "lied", "deceived", "attacked"]):
                trust_delta = -0.2
                hostility_delta = 0.25

            npc_interactions.append({
                "npc_name": npc_name,
                "interaction_type": event_type,
                "content": f"{player_input[:100]}",
                "trust_delta": trust_delta,
                "hostility_delta": hostility_delta
            })

        return event_type, importance, npc_interactions

    def narrate_event(self, event_description: str) -> str:
        """Generate a narrative description of a world event (not player-driven)."""
        system = f"{DM_PERSONA}\n\nWorld: {self.world_name}"
        return self.llm.generate(
            system_prompt=system,
            user_message=f"Narrate this world event in 2-3 sentences as the DM: {event_description}",
            temperature=0.7
        )

    def get_memory_snapshot(self) -> Dict[str, Any]:
        return self.memory.get_full_memory_snapshot()
