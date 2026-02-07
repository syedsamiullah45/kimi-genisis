# enhanced_learning_core.py
# Enhanced hybrid learning with persistent memory logs and artificial society patterns

import random, math, collections, time, json, os, pickle, heapq
from typing import Dict, Iterable, List, Tuple, Any, Optional
from datetime import datetime
from enum import Enum
import numpy as np

class MemoryType(Enum):
    EPISODIC = "episodic"      # Specific events (ate at x,y)
    SEMANTIC = "semantic"      # General knowledge (berries = food)
    PROCEDURAL = "procedural"  # Skills (hunting technique)
    SOCIAL = "social"          # Relationships (allies/enemies)

# ----------------------------
# Enhanced Hyperparameters
# ----------------------------
DEFAULT_PARAMS = {
    # RL / reward (Sugarscape-inspired)
    "survival_reward": 0.02,
    "eat_reward": 1.0,
    "mate_reward": 2.0,
    "wound_penalty": -0.8,
    "discovery_bonus": 0.5,    # Sugarscape: exploring new areas
    "trade_bonus": 0.7,        # Sugarscape: successful exchanges
    
    # Social learning (Cultural transmission)
    "social_copy_rate": 0.08,
    "prestige_bias": 0.15,     # Copy high-status agents more
    "conformity_bias": 0.1,    # Copy common behaviors
    "knowledge_share_factor": 0.15,
    
    # GA / evolution
    "mutation_sigma": 0.03,
    "large_mutation_prob": 0.005,
    "large_mutation_sigma": 0.12,
    
    # Memory system (ChatGPT-like patterns)
    "memory_consolidation_rate": 0.1,  # Move important memories to long-term
    "memory_retrieval_strength": 0.3,  # How much memories influence decisions
    "forgetting_curve": 0.995,         # Natural memory decay
    
    # Decision/exploration
    "softmax_T_init": 0.6,
    "softmax_T_decay": 0.99995,
    
    # Artificial Society parameters
    "vision_importance": 0.3,  # Sugarscape: vision range matters
    "metabolism_impact": 0.2,  # Sugarscape: metabolism affects survival
}

# ----------------------------
# Persistent Memory System
# ----------------------------
class PersistentMemory:
    """
    ChatGPT-like memory system with episodic, semantic, and procedural memory
    Saves to disk for continuous learning across simulation runs
    """
    
    def __init__(self, agent_id: str, memory_dir: str = "agent_memories"):
        self.agent_id = agent_id
        self.memory_dir = memory_dir
        self.episodic_memory = collections.deque(maxlen=1000)  # Specific events
        self.semantic_memory = {}                              # General knowledge
        self.procedural_memory = collections.defaultdict(list) # Skills/patterns
        self.social_memory = {}                                # Relationships
        
        # Memory importance weights (learned)
        self.importance_weights = {
            "survival_event": 2.0,
            "social_interaction": 1.5,
            "resource_find": 1.8,
            "danger_encounter": 2.2,
            "learning_event": 1.3
        }
        
        os.makedirs(memory_dir, exist_ok=True)
        self.load_memory()
    
    def record_episode(self, event_type: str, data: Dict, reward: float = 0.0):
        """Record an episodic memory with importance scoring"""
        importance = self.importance_weights.get(event_type, 1.0) * abs(reward)
        
        memory = {
            "timestamp": time.time(),
            "type": event_type,
            "data": data,
            "reward": reward,
            "importance": importance,
            "retrieval_strength": 1.0  # Starts strong, decays over time
        }
        
        self.episodic_memory.append(memory)
        self.consolidate_important_memories()
    
    def consolidate_important_memories(self):
        """Move important episodic memories to semantic/procedural memory"""
        if not self.episodic_memory:
            return
            
        # Find highly important recent memories
        important_memories = [
            m for m in list(self.episodic_memory)[-50:]  # Recent 50
            if m["importance"] > 1.5
        ]
        
        for memory in important_memories:
            if memory["type"] == "resource_find" and memory["reward"] > 0:
                # Convert to semantic knowledge
                location = memory["data"].get("location")
                resource_type = memory["data"].get("resource_type")
                if location and resource_type:
                    key = f"{resource_type}_locations"
                    if key not in self.semantic_memory:
                        self.semantic_memory[key] = []
                    if location not in self.semantic_memory[key]:
                        self.semantic_memory[key].append(location)
            
            elif memory["type"] == "social_interaction":
                # Learn social patterns
                partner = memory["data"].get("partner_id")
                interaction_type = memory["data"].get("interaction_type")
                if partner and interaction_type:
                    key = f"social_pattern_{interaction_type}"
                    self.procedural_memory[key].append({
                        "partner": partner,
                        "success_rate": memory["reward"],
                        "timestamp": memory["timestamp"]
                    })
    
    def retrieve_relevant_memories(self, context: Dict, memory_type: MemoryType = None) -> List[Dict]:
        """Retrieve memories relevant to current context (like ChatGPT retrieval)"""
        relevant = []
        
        # Search episodic memories for similar contexts
        for memory in self.episodic_memory:
            if self._memory_matches_context(memory, context):
                # Adjust by retrieval strength (forgetting curve)
                memory["retrieval_strength"] *= DEFAULT_PARAMS["forgetting_curve"]
                if memory["retrieval_strength"] > 0.1:  # Only if reasonably strong
                    relevant.append(memory)
        
        return sorted(relevant, key=lambda x: x["importance"] * x["retrieval_strength"], reverse=True)[:5]
    
    def _memory_matches_context(self, memory: Dict, context: Dict) -> bool:
        """Check if memory matches current context"""
        # Simple keyword matching - could be enhanced with embeddings
        memory_data = str(memory["data"]).lower()
        context_str = str(context).lower()
        
        # Check for common keywords
        common_terms = set(memory_data.split()) & set(context_str.split())
        return len(common_terms) > 2
    
    def save_memory(self):
        """Save all memory to disk"""
        memory_file = os.path.join(self.memory_dir, f"{self.agent_id}_memory.pkl")
        with open(memory_file, 'wb') as f:
            pickle.dump({
                "episodic": list(self.episodic_memory),
                "semantic": self.semantic_memory,
                "procedural": dict(self.procedural_memory),
                "social": self.social_memory,
                "importance_weights": self.importance_weights,
                "last_updated": datetime.now().isoformat()
            }, f)
    
    def load_memory(self):
        """Load memory from disk"""
        memory_file = os.path.join(self.memory_dir, f"{self.agent_id}_memory.pkl")
        if os.path.exists(memory_file):
            try:
                with open(memory_file, 'rb') as f:
                    data = pickle.load(f)
                    self.episodic_memory = collections.deque(data["episodic"], maxlen=1000)
                    self.semantic_memory = data["semantic"]
                    self.procedural_memory = collections.defaultdict(list, data["procedural"])
                    self.social_memory = data["social"]
                    self.importance_weights.update(data.get("importance_weights", {}))
            except Exception as e:
                print(f"Failed to load memory for {self.agent_id}: {e}")

# ----------------------------
# Enhanced Agent Mixin
# ----------------------------
class EnhancedLearningMixin:
    """
    Enhanced mixin with Sugarscape-inspired rules and persistent memory
    """
    
    def init_enhanced_learning(self, params: Dict = None):
        params = params or DEFAULT_PARAMS
        self._learn_params = dict(params)
        self.total_reward = 0.0
        self.cultural_traits = {}  # Sugarscape: cultural attributes
        self.social_status = 1.0   # Sugarscape: prestige/status
        
        # Initialize persistent memory
        self.persistent_memory = PersistentMemory(getattr(self, 'id', str(id(self))))
        
        # Short-term working memory
        self.working_memory = collections.deque(maxlen=50)
        
        self._softmax_T = float(self._learn_params["softmax_T_init"])
        
        # Sugarscape-inspired attributes
        self.vision_range = getattr(self, 'vision_range', 1.0)
        self.metabolism = getattr(self, 'metabolism', 1.0)

    def tick_enhanced_learning(self):
        """Enhanced tick with memory consolidation"""
        self.enhanced_reward(self._learn_params["survival_reward"], event_type="survival_event")
        
        # Decay exploration temperature
        self._softmax_T *= self._learn_params["softmax_T_decay"]
        self._softmax_T = max(0.12, self._softmax_T)
        
        # Record survival episode
        self.persistent_memory.record_episode(
            "survival_event",
            {"age": getattr(self, 'age', 0), "energy": getattr(self, 'energy', 100)},
            self._learn_params["survival_reward"]
        )
        
        # Auto-save memory periodically
        if random.random() < 0.01:  # 1% chance per tick
            self.persistent_memory.save_memory()

    def enhanced_reward(self, value: float, event_type: str = "general", context: Dict = None):
        """Enhanced reward with memory recording"""
        self.total_reward += value
        
        # Record in episodic memory
        if context is None:
            context = {}
        
        self.persistent_memory.record_episode(event_type, context, value)
        
        # Update social status based on rewards (Sugarscape prestige)
        if value > 0:
            self.social_status = min(10.0, self.social_status + value * 0.1)
        else:
            self.social_status = max(0.1, self.social_status + value * 0.05)

    def enhanced_social_learn_from(self, neighbors: Iterable[Any]):
        """
        Enhanced social learning with prestige bias and cultural transmission
        Based on Sugarscape cultural diffusion
        """
        if not neighbors:
            return
            
        # Sort by success (prestige bias)
        sorted_neighbors = sorted(neighbors, 
                                key=lambda n: getattr(n, 'social_status', 1.0) * getattr(n, "total_reward", 0.0),
                                reverse=True)
        
        best = sorted_neighbors[0]
        if getattr(best, "total_reward", 0.0) <= getattr(self, "total_reward", 0.0) * 1.02:
            return

        # Copy traits with prestige weighting
        copy_rate = self._learn_params["social_copy_rate"] 
        prestige_bonus = self._learn_params["prestige_bias"] * (getattr(best, 'social_status', 1.0) - self.social_status)
        effective_rate = copy_rate + max(0, prestige_bonus)

        for trait, val in getattr(best, 'dna', {}).items():
            if trait not in getattr(self, 'dna', {}):
                continue
            delta = (val - self.dna[trait]) * effective_rate
            self.dna[trait] = clamp(self.dna[trait] + delta)

        # Cultural trait transmission (Sugarscape)
        for trait, val in getattr(best, 'cultural_traits', {}).items():
            if random.random() < effective_rate:
                self.cultural_traits[trait] = val

        # Enhanced knowledge sharing
        share_factor = self._learn_params["knowledge_share_factor"]
        for k, v in getattr(best, 'persistent_memory', PersistentMemory("dummy")).semantic_memory.items():
            if random.random() < share_factor:
                if k not in self.persistent_memory.semantic_memory:
                    self.persistent_memory.semantic_memory[k] = v
                else:
                    # Merge knowledge
                    if isinstance(v, list) and isinstance(self.persistent_memory.semantic_memory[k], list):
                        self.persistent_memory.semantic_memory[k].extend(
                            x for x in v if x not in self.persistent_memory.semantic_memory[k]
                        )

    def memory_informed_decision(self, context: Dict, available_actions: List[str]) -> str:
        """
        Make decisions informed by persistent memory (ChatGPT-style retrieval)
        """
        # Retrieve relevant memories
        relevant_memories = self.persistent_memory.retrieve_relevant_memories(context)
        
        # Calculate base scores for each action
        action_scores = {action: random.uniform(0, 0.1) for action in available_actions}
        
        # Bias scores based on past successful actions from memory
        for memory in relevant_memories:
            past_action = memory["data"].get("action")
            if past_action in action_scores:
                # Boost score based on past success and memory strength
                boost = memory["reward"] * memory["retrieval_strength"] * self._learn_params["memory_retrieval_strength"]
                action_scores[past_action] += boost
        
        # Apply softmax selection
        scores = [action_scores[action] for action in available_actions]
        chosen_index = softmax_sample(scores, self._softmax_T)
        return available_actions[chosen_index]

    def get_learning_summary(self) -> Dict:
        """Get comprehensive learning summary for analysis"""
        return {
            "agent_id": getattr(self, 'id', 'unknown'),
            "total_reward": self.total_reward,
            "social_status": self.social_status,
            "episodic_memories": len(self.persistent_memory.episodic_memory),
            "semantic_knowledge": len(self.persistent_memory.semantic_memory),
            "cultural_traits": len(self.cultural_traits),
            "exploration_temp": self._softmax_T,
            "memory_strength": sum(m["retrieval_strength"] for m in self.persistent_memory.episodic_memory)
        }

# ----------------------------
# Enhanced Population Manager
# ----------------------------
class EnhancedLearningManager:
    """
    Manages population-level learning with Sugarscape-inspired rules
    """
    
    def __init__(self, params: Dict = None, memory_dir: str = "population_memories"):
        self.params = dict(DEFAULT_PARAMS)
        if params:
            self.params.update(params)
        self.memory_dir = memory_dir
        self.generation = 0
        os.makedirs(memory_dir, exist_ok=True)

    def sugarscape_reproduction(self, parent_a, parent_b, environment_richness: float = 1.0):
        """
        Sugarscape-inspired reproduction considering environment
        """
        child_genome = {}
        
        # Get DNA attributes from dataclass
        dna_attributes = [attr for attr in dir(parent_a.dna) 
                         if not attr.startswith('_') and not callable(getattr(parent_a.dna, attr))]
        
        # Base inheritance
        for trait in dna_attributes:
            # Skip non-numeric attributes and complex objects
            if trait in ['preferred_biome', 'disease_resistance']:
                continue
                
            a_val = getattr(parent_a.dna, trait, 0.5)
            b_val = getattr(parent_b.dna, trait, 0.5)
            
            # Only process numeric traits
            if isinstance(a_val, (int, float)) and isinstance(b_val, (int, float)):
                # Sugarscape: better environment -> more stable inheritance
                inheritance_stability = 0.5 + (environment_richness * 0.3)
                base = (a_val * inheritance_stability + b_val * (1 - inheritance_stability))
                
                # Mutation based on environment stability
                mutation_strength = self.params["mutation_sigma"] * (2 - environment_richness)
                val = base + random.gauss(0, mutation_strength)
                
                if random.random() < self.params["large_mutation_prob"]:
                    val += random.gauss(0, self.params["large_mutation_sigma"])
                    
                # Apply appropriate clamping based on trait type
                if trait == 'limb_count':
                    val = max(2, min(8, round(val)))  # Limb count should be integer
                elif trait == 'shape':
                    # Preserve shape from one parent
                    val = random.choice([a_val, b_val])
                elif trait == 'color':
                    # Blend colors with some mutation
                    r = (a_val[0] + b_val[0]) / 2 + random.randint(-10, 10)
                    g = (a_val[1] + b_val[1]) / 2 + random.randint(-10, 10)
                    b = (a_val[2] + b_val[2]) / 2 + random.randint(-10, 10)
                    val = (
                        max(0, min(255, r)),
                        max(0, min(255, g)),
                        max(0, min(255, b))
                    )
                else:
                    # For other numeric traits, clamp between reasonable bounds
                    if trait in ['size', 'speed', 'vision_range']:
                        val = max(0.1, val)  # Minimum values for these traits
                    else:
                        val = clamp(val)  # Clamp between 0-1 for normalized traits
                        
                child_genome[trait] = val
        
        # Handle special cases
        child_genome['preferred_biome'] = random.choice([
            parent_a.dna.preferred_biome, 
            parent_b.dna.preferred_biome
        ])
        
        # Inherit and merge disease resistance
        child_genome['disease_resistance'] = {
            **getattr(parent_a.dna, 'disease_resistance', {}),
            **getattr(parent_b.dna, 'disease_resistance', {})
        }
        
        return child_genome

    def save_population_snapshot(self, agents: List[Any], filename: str = None):
        """Save population learning state for continuous evolution"""
        if filename is None:
            filename = f"population_gen_{self.generation}_{int(time.time())}.json"
        
        snapshot = {
            "timestamp": datetime.now().isoformat(),
            "generation": self.generation,
            "population_size": len(agents),
            "agents": [agent.get_learning_summary() for agent in agents if hasattr(agent, 'get_learning_summary')],
            "population_stats": self.get_population_stats(agents)
        }
        
        filepath = os.path.join(self.memory_dir, filename)
        with open(filepath, 'w') as f:
            json.dump(snapshot, f, indent=2)
        
        return filepath

    def load_best_practices(self, snapshot_file: str) -> Dict:
        """Load and analyze successful strategies from previous runs"""
        try:
            with open(snapshot_file, 'r') as f:
                snapshot = json.load(f)
            
            # Analyze successful agents
            successful_agents = [a for a in snapshot["agents"] if a["total_reward"] > snapshot["population_stats"]["avg_reward"]]
            
            best_practices = {
                "high_reward_traits": {},
                "common_knowledge": set(),
                "successful_cultural_traits": {}
            }
            
            # Extract patterns from successful agents
            for agent in successful_agents:
                # Could add more sophisticated pattern extraction here
                pass
                
            return best_practices
            
        except Exception as e:
            print(f"Failed to load best practices: {e}")
            return {}

    def get_population_stats(self, agents: Iterable[Any]) -> Dict:
        """Enhanced population statistics"""
        agents_list = list(agents)
        n = len(agents_list)
        if n == 0:
            return {}
        
        # Helper function to get the average of a simple numerical attribute
        def avg_attr(attr):
            # This works fine for 'total_reward' or 'social_status' (numbers)
            return sum(getattr(a, attr, 0) for a in agents_list) / n
        
        # --- FIX FOR avg_memory_count ---
        avg_memory_count = 0
        if hasattr(agents_list[0], 'persistent_memory'):
            # This calculates the sum of the LENGTHS of the memory queues/dicts
            total_memory_count = sum(len(a.persistent_memory.episodic_memory) for a in agents_list) 
            # Note: We're using episodic_memory size as the primary count
            avg_memory_count = total_memory_count / n
        # --- END FIX ---

        return {
            "N": n,
            "avg_total_reward": avg_attr("total_reward"),
            "avg_social_status": avg_attr("social_status"),
            "cultural_diversity": len(set(
                tuple(agent.cultural_traits.items()) 
                for agent in agents_list 
                if hasattr(agent, 'cultural_traits')
            )),
            # Now we use the corrected, pre-calculated variable
            "avg_memory_count": avg_memory_count
        }

# ----------------------------
# Utility Functions
# ----------------------------
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))

def softmax_sample(scores: List[float], T: float):
    exps = [math.exp(s / max(1e-9, T)) for s in scores]
    total = sum(exps)
    if total == 0:
        return random.randrange(len(scores))
    probs = [e / total for e in exps]
    return random.choices(range(len(scores)), weights=probs, k=1)[0]