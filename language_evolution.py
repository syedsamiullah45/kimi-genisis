# language_evolution.py
import random
import math
import json
import heapq
from collections import defaultdict, Counter

class LanguageEvolver:
    """
    Emergent language system:
    - Organisms have 'lexicons' mapping sound-strings (phoneme sequences) -> meanings (tags)
    - New phonemes emerge by sampling environment (noise) and combining existing glyphs
    - Meaning negotiation: co-occurrence + successful outcomes reinforce mappings
    - Dialects: isolated groups (by tribe/region) drift lexicons
    - Grammar: simple templates (agent-action-object) emerge from frequent ordered sequences
    """

    DEFAULT_PHONEMES = list("aeiouvkstmnrlpbgd")  # a quick seed set

    def __init__(self, world, seed_phonemes=None):
        self.world = world
        # REQUIRED FIX: Use a set for phonemes for efficient uniqueness check and match the default implementation
        self.phonemes = set(seed_phonemes or self.DEFAULT_PHONEMES)
        # REQUIRED FIX: Ensure base class attributes are defined to prevent AttributeErrors in Enhanced class
        # global lexicon registry for analysis (not used to force organism usage)
        self.global_lexicon = defaultdict(lambda: {"meaning_counts": Counter(), "examples": []})
        # grammar templates observed (ordered tuples) - Changed to Counter() as per original code's usage
        self.grammar_templates = Counter()
        # history log
        self.log = []

    # ----- organism helpers -----
    def invent_phoneme(self):
        # slight mutation by combining two phonemes or adding random char
        current_phonemes_list = list(self.phonemes)
        if len(current_phonemes_list) < 2:
            # Fallback if too few phonemes to sample
            return random.choice("xyzq")

        if random.random() < 0.7:
            a, b = random.sample(current_phonemes_list, 2)
            new = a + b if random.random() < 0.5 else a
        else:
            new = random.choice("xyzq") + random.choice(current_phonemes_list)

        if new not in self.phonemes and random.random() < 0.5:
            # Add to set for uniqueness
            self.phonemes.add(new)
        return new

    def make_utterance(self, organism, meaning_tag=None, length=2):
        # Generate an utterance string (sequence of phonemes)
        parts = []
        current_phonemes_list = list(self.phonemes)
        if not current_phonemes_list:
             # Fallback if no phonemes exist
            return "ERR"

        for _ in range(length):
            if random.random() < 0.05:
                parts.append(self.invent_phoneme())
            else:
                parts.append(random.choice(current_phonemes_list))
        utt = "-".join(parts)
        # optionally attach a meaning tag for learning contexts
        return utt

    def propose_word(self, organism, context_tags):
        # organism tries to coin or reuse a word for a context (food, danger, mate, action)
        # context_tags is a tuple/list of meaning descriptors
        # NOTE: organism.dna.intelligence is assumed to be defined by the World/Organism classes
        candidate = self.make_utterance(organism, length=max(2, 1 + int(organism.dna.intelligence*2)))
        meaning_key = tuple(sorted(context_tags))
        # register candidate in global lexicon (for monitoring)
        self.global_lexicon[candidate]["meaning_counts"][meaning_key] += 1
        # NOTE: The organism.id is assumed to be defined
        self.global_lexicon[candidate]["examples"].append({"org": organism.id, "context": meaning_key})
        return candidate, meaning_key

    def negotiate_meaning(self, speaker, hearers, token, meaning_key, success):
        """
        When an utterance occurs in a context, hearers update their lexicons.
        success = whether the action (approach food, avoid predator, help) succeeded.
        """
        # speaker reinforces its lexicon
        speaker.lexicon.setdefault(token, Counter())[meaning_key] += 1
        # hearers adopt/reinforce token depending on success & similarity
        for h in hearers:
            # baseline learning probability depends on intelligence & sociability
            # NOTE: h.dna.intelligence and h.dna.sociability are assumed to be defined
            p = 0.05 + 0.45 * (h.dna.intelligence * h.dna.sociability)
            if success:
                p += 0.2
            if random.random() < p:
                # increase mapping confidence
                h.lexicon.setdefault(token, Counter())[meaning_key] += 1
                # small chance to adopt token as primary mapping
                if h.lexicon[token][meaning_key] > 2 and random.random() < 0.3:
                    # NOTE: h.primary_meanings is assumed to be defined
                    h.primary_meanings[token] = meaning_key
        # record grammar template (a simple pattern of tags)
        self.grammar_templates[meaning_key] += 1
        self.log.append({"time": self.world.current_time, "token": token, "meaning": meaning_key, "success": success})

    # ----- intergenerational transmission -----
    def transmit_to_offspring(self, parent, child):
        # child gets sampled lexicon entries from parent with mutation
        sample = list(parent.lexicon.items())
        random.shuffle(sample)
        # NOTE: parent.lexicon is assumed to be defined
        for token, counts in sample[:max(1, int(len(sample)*0.3))]:
            # probabilistic copy with mutation
            if random.random() < 0.9:
                child.lexicon[token] = counts.copy()
            else:
                # mutate token shape
                mutated = token + random.choice(list(self.phonemes))
                child.lexicon[mutated] = counts.copy()
                # also register globally
                # NOTE: child.id and parent.id are assumed to be defined
                self.global_lexicon[mutated]["examples"].append({"org": child.id, "from_parent": parent.id})

    # ----- dialect formation (periodic drift) -----
    def apply_dialect_drift(self, tribe):
        # call occasionally for isolated tribes
        # NOTE: tribe.members is assumed to be defined (list of organisms)
        if not tribe.members:
            return
        cohesion = sum(m.dna.sociability for m in tribe.members) / max(1, len(tribe.members))
        drift_strength = max(0.01, 0.2 * (1 - cohesion))
        for m in tribe.members:
            # mutate a small fraction of lexicon
            for token in list(m.lexicon.keys())[:int(len(m.lexicon)*drift_strength)+1]:
                if random.random() < drift_strength:
                    new_token = token + random.choice(list(self.phonemes))
                    m.lexicon[new_token] = m.lexicon.pop(token)

    # ----- analysis/export -----
    def export_lexicon(self, path):
        export = {t: {"meaning_counts": {str(k): v for k, v in d["meaning_counts"].items()}, "examples": d["examples"]} 
                  for t, d in self.global_lexicon.items()}
        with open(path, "w", encoding="utf8") as f:
            json.dump(export, f, indent=2)

    # REQUIRED UTILITY: Include top_tokens helper
    def top_tokens(self, n=50):
        return Counter({t: sum(d["meaning_counts"].values()) for t, d in self.global_lexicon.items()}).most_common(n)


# Enhanced language_evolution.py
class EnhancedLanguageEvolver(LanguageEvolver):
    """
    Enhanced language system with better analysis, network effects, and context intensity.
    """
    def __init__(self, world, seed_phonemes=None):
        super().__init__(world, seed_phonemes)
        # Additional tracking for enhanced analysis
        self.dialect_regions = defaultdict(set)  # tribe -> set of unique tokens
        self.meaning_clusters = defaultdict(list)  # context_type -> [tokens]
        self.communication_network = defaultdict(Counter)  # org_id -> {other_org: comm_count}
        
    def enhanced_negotiate_meaning(self, speaker, hearers, token, meaning_key, success, context_intensity=1.0):
        """
        Enhanced version with context intensity and network effects
        """
        # Original reinforcement
        speaker.lexicon.setdefault(token, Counter())[meaning_key] += context_intensity
        
        # Track communication patterns
        # NOTE: speaker.id and h.id are assumed to be defined
        for h in hearers:
            self.communication_network[speaker.id][h.id] += 1
            self.communication_network[h.id][speaker.id] += 1
            
            # Enhanced learning probability with context intensity
            # NOTE: h.dna.intelligence and h.dna.sociability are assumed to be defined
            base_p = 0.05 + 0.45 * (h.dna.intelligence * h.dna.sociability)
            if success:
                base_p += 0.2 * context_intensity
                
            if random.random() < base_p:
                h.lexicon.setdefault(token, Counter())[meaning_key] += context_intensity
                if h.lexicon[token][meaning_key] > 2 and random.random() < 0.3:
                    # NOTE: h.primary_meanings is assumed to be defined
                    h.primary_meanings[token] = meaning_key
                    
        # Track meaning clusters
        self.meaning_clusters[meaning_key].append(token)
        
    def calculate_dialect_similarity(self, tribe_a, tribe_b):
        """Calculate linguistic similarity between two tribes"""
        if not tribe_a.members or not tribe_b.members:
            return 0.0
            
        # Get all tokens from both tribes
        tokens_a = set()
        for org in tribe_a.members:
            # NOTE: org.lexicon is assumed to be defined
            tokens_a.update(org.lexicon.keys())
            
        tokens_b = set()
        for org in tribe_b.members:
            # NOTE: org.lexicon is assumed to be defined
            tokens_b.update(org.lexicon.keys())
            
        if not tokens_a and not tokens_b:
            return 1.0
        elif not tokens_a or not tokens_b:
            return 0.0
            
        intersection = tokens_a.intersection(tokens_b)
        union = tokens_a.union(tokens_b)
        
        return len(intersection) / len(union)
    
    def emergent_grammar_analysis(self):
        """Analyze emerging grammatical patterns"""
        grammar_patterns = defaultdict(Counter)
        
        for meaning_key in self.grammar_templates:
            if len(meaning_key) > 1:  # Only multi-word utterances
                # Track transitions between meaning types
                for i in range(len(meaning_key) - 1):
                    pattern = (meaning_key[i], meaning_key[i+1])
                    grammar_patterns[pattern] += self.grammar_templates[meaning_key]
                    
        return grammar_patterns.most_common(10)
    
    def get_context_intensity(self, event_type):
        """Determine how intense/important an event is for learning"""
        intensity_map = {
            'predator': 2.0,
            'food': 1.5,
            'mate': 1.3,
            'cooperation': 1.2,
            'exploration': 1.0
        }
        return intensity_map.get(event_type, 1.0)

# Additional utility class for real-time analysis
class LanguageAnalyzer:
    def __init__(self, evolver):
        self.evolver = evolver
        
    def vocabulary_growth_over_time(self):
        """Track how vocabulary expands over time"""
        growth_data = []
        # NOTE: self.evolver.world.current_time is assumed to be defined
        current_time = self.evolver.world.current_time
        unique_tokens = len(self.evolver.global_lexicon)
        growth_data.append((current_time, unique_tokens))
        return growth_data
    
    def meaning_consensus_analysis(self):
        """Analyze how much consensus exists for each token"""
        consensus_scores = {}
        
        for token, data in self.evolver.global_lexicon.items():
            meaning_counts = data["meaning_counts"]
            total_uses = sum(meaning_counts.values())
            
            if total_uses > 0:
                # Calculate entropy (lower = more consensus)
                entropy = 0
                for count in meaning_counts.values():
                    p = count / total_uses
                    if p > 0:
                        # math.log uses natural logarithm (base e)
                        entropy -= p * math.log(p)
                
                # Convert to consensus score (higher = more consensus)
                # math.log(len(meaning_counts)) is max entropy for that number of meanings
                max_possible_entropy = math.log(len(meaning_counts)) if len(meaning_counts) > 1 else 1
                consensus = 1 - (entropy / max_possible_entropy) if max_possible_entropy > 0 else 1.0
                consensus_scores[token] = consensus
                
        return consensus_scores