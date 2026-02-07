# language_monitor.py - Unified implementation combining both provided texts.
import time
import json
from collections import defaultdict, Counter
import math
import csv
import os

# NOTE: The LanguageAnalyzer class is referenced in the second block 
# but not defined. This code will assume it is imported/defined elsewhere.
# For this unified file, we will define a placeholder for LanguageAnalyzer
# if necessary, or just include the methods that call it.
# The second block uses an 'evolver' object, while the first uses a 'world' object.
# The combined __init__ will include both to accommodate all methods.

class LanguageMonitor:
    """
    Tracks lexicon evolution and provides basic translation heuristics
    - build family trees by lexical overlap between tribes/organisms
    - "translate" by mapping tokens to highest-confidence meanings in listener
    - log everything to CSV/JSON for post-hoc analysis
    
    Includes dashboard and comprehensive data export capabilities 
    from the second block's definition.
    """

    def __init__(self, world, evolver=None, LanguageAnalyzer=None, export_dir="language_logs"):
        # Attributes from the first block
        self.world = world 
        self.export_dir = export_dir
        os.makedirs(self.export_dir, exist_ok=True)
        self.events = []  # time-indexed events for live visualization
        self.snapshot_index = 0
        
        # Attributes from the second block (assuming evolver and analyzer are provided/initialized)
        self.evolver = evolver
        # If LanguageAnalyzer class is provided, instantiate it. Otherwise, self.analyzer remains None.
        if LanguageAnalyzer:
            # The original second block's __init__ was: self.analyzer = LanguageAnalyzer(evolver)
            self.analyzer = LanguageAnalyzer(evolver) 
        else:
            self.analyzer = None # Placeholder or missing dependency
            
    def record_event(self, event_type, payload):
        e = {"time": self.world.current_time, "type": event_type, "payload": payload}
        self.events.append(e)
        # append to file (rolling)
        fname = f"{self.export_dir}/events.log"
        with open(fname, "a", encoding="utf8") as f:
            f.write(json.dumps(e) + "\n")

    def translate_for(self, listener, token):
        """
        naive translator: prefer listener.primary_meanings[token] if present,
        else fallback to global top mapping.
        """
        if token in listener.primary_meanings:
            return listener.primary_meanings[token]
        # fallback: use majority mapping in listener lexicon
        if token in listener.lexicon:
            return max(listener.lexicon[token].items(), key=lambda kv: kv[1])[0]
        return None

    def build_family_tree(self):
        """
        Build quick similarity graph between tribes based on token overlap.
        Return a list of edges (tribe_a, tribe_b, similarity_score).
        """
        tribe_tokens = {}
        for tribe in self.world.tribes:
            tokens = Counter()
            for member in tribe.members:
                tokens.update({t: sum(c.values()) for t, c in getattr(member, "lexicon", {}).items()})
            tribe_tokens[tribe.tribe_id] = tokens

        edges = []
        ids = list(tribe_tokens.keys())
        for i in range(len(ids)):
            for j in range(i+1, len(ids)):
                a = ids[i]; b = ids[j]
                A = set(tribe_tokens[a].keys()); B = set(tribe_tokens[b].keys())
                if not A and not B:
                    s = 0.0
                else:
                    s = len(A & B) / max(1, len(A | B))
                edges.append((a, b, s))
        return edges

    def snapshot(self):
        # write a snapshot of global lexicon and grammar templates
        path = f"{self.export_dir}/snapshot_{self.snapshot_index}.json"
        data = {
            "time": self.world.current_time,
            "organisms": [{ "id": o.id, "lexicon": {k: dict(v) for k,v in o.lexicon.items()}, "primary": o.primary_meanings} for o in self.world.organisms],
            "tribes": [t.tribe_id for t in self.world.tribes],
        }
        with open(path, "w", encoding="utf8") as f:
            json.dump(data, f, indent=2)
        self.snapshot_index += 1
        return path

    def export_events_csv(self, filename=None):
        filename = filename or f"{self.export_dir}/events_{int(time.time())}.csv"
        with open(filename, "w", newline='', encoding="utf8") as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow(["time","type","payload"])
            for e in self.events:
                writer.writerow([e["time"], e["type"], json.dumps(e["payload"])])
        return filename

    # Methods from the second block

    def generate_dashboard(self):
        """Generate a comprehensive language evolution dashboard"""
        if not self.evolver or not self.analyzer:
             return {"error": "Evolver or Analyzer not initialized for dashboard generation."}

        dashboard = {
            'vocabulary_size': len(self.evolver.global_lexicon),
            'top_tokens': self.evolver.top_tokens(20),
            'grammar_patterns': self.evolver.emergent_grammar_analysis(),
            'consensus_scores': self.analyzer.meaning_consensus_analysis(),
            'communication_network': dict(self.evolver.communication_network),
            'phoneme_inventory_size': len(self.evolver.phonemes)
        }
        return dashboard
        
    def export_comprehensive_data(self, path):
        """Export all language data for external analysis"""
        if not self.evolver:
             return f"Error: Evolver not initialized for comprehensive data export to {path}."

        data = {
            'global_lexicon': dict(self.evolver.global_lexicon),
            'grammar_templates': dict(self.evolver.grammar_templates),
            'phonemes': self.evolver.phonemes,
            'dashboard': self.generate_dashboard(),
            'log': self.evolver.log[-1000:] # Last 1000 events
        }
        
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        return f"Comprehensive data exported to {path}"

# The second block's original code which was mostly an identical
# class definition is already integrated into the class above.
# The placeholder for LanguageAnalyzer is assumed to be handled
# by the user providing a class to the __init__.