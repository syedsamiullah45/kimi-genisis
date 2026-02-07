# communication_overhaul.py
import time
import math
import random
from collections import deque

class Vocalization:
    """
    A vocalization event: frequency components (list), pitch, duration, amplitude.
    For simplicity we model it as a token string (links with language system) plus metadata.
    """
    def __init__(self, token, source_x, source_y, power=1.0, pitch=1.0, duration=0.5, radius=120):
        self.token = token
        self.x = source_x
        self.y = source_y
        self.power = power
        self.pitch = pitch
        self.duration = duration
        self.radius = radius
        self.time = time.time()

class Posture:
    """
    Body language event — holds a posture id and intensity.
    """
    def __init__(self, posture_id, x, y, intensity=1.0, radius=60):
        self.posture_id = posture_id
        self.x = x
        self.y = y
        self.intensity = intensity
        self.radius = radius
        self.time = time.time()

class ScentMark:
    """
    Persistent chemical mark — decays over time, can convey territory, mating readiness, danger.
    """
    def __init__(self, scent_tag, x, y, strength=1.0, decay=0.001, radius=80):
        self.tag = scent_tag
        self.x = x
        self.y = y
        self.strength = strength
        self.decay = decay
        self.radius = radius
        self.time = time.time()

    def decay_tick(self, dt):
        self.strength = max(0.0, self.strength - self.decay * dt)

class Ritual:
    """
    Multi-step behavior that can act as a composite signal (visual + audio + scent)
    Rituals are modeled as state machines that organisms can participate in.
    """
    def __init__(self, ritual_id, anchor_x, anchor_y, steps):
        self.ritual_id = ritual_id
        self.x = anchor_x
        self.y = anchor_y
        self.steps = steps  # list of step descriptors (duration, posture, token)
        self.participants = set()
        self.current_step = 0
        self.step_start = time.time()
        self.active = True

    def tick(self):
        now = time.time()
        step = self.steps[self.current_step]
        if now - self.step_start > step.get("duration", 1.0):
            self.current_step += 1
            self.step_start = now
            if self.current_step >= len(self.steps):
                self.active = False

class CommunicationOverhaul:
    def __init__(self, world):
        self.world = world
        self.vocalizations = []
        self.postures = []
        self.scents = []
        self.rituals = []
        # analytics queue for live graphs
        self.analytics = deque(maxlen=2000)

    # ---- emission methods ----
    def emit_vocal(self, token, source, power=1.0, pitch=None, duration=0.6, radius=None):
        radius = radius or (60 + 60*power)
        pitch = pitch or (0.5 + source.dna.intelligence*1.0)
        v = Vocalization(token, source.x, source.y, power, pitch, duration, radius)
        self.vocalizations.append(v)
        self.analytics.append(("vocal", self.world.current_time, token, source.id, source.tribe.tribe_id if source.tribe else None))
        return v

    def emit_posture(self, posture_id, source, intensity=1.0, radius=60):
        p = Posture(posture_id, source.x, source.y, intensity, radius)
        self.postures.append(p)
        self.analytics.append(("posture", self.world.current_time, posture_id, source.id))
        return p

    def leave_scent(self, tag, source, strength=1.0, decay=0.001, radius=80):
        s = ScentMark(tag, source.x, source.y, strength, decay, radius)
        self.scents.append(s)
        self.analytics.append(("scent", self.world.current_time, tag, source.id))
        return s

    def start_ritual(self, ritual_id, x, y, steps):
        r = Ritual(ritual_id, x, y, steps)
        self.rituals.append(r)
        self.analytics.append(("ritual_start", self.world.current_time, ritual_id))
        return r

    # ---- perception / processing ----
    def tick(self, dt=1.0/60.0):
        # decay scents
        for s in self.scents[:]:
            s.decay_tick(dt)
            if s.strength <= 0:
                self.scents.remove(s)

        # remove expired vocalizations and postures
        now = time.time()
        self.vocalizations = [v for v in self.vocalizations if now - v.time < v.duration]
        self.postures = [p for p in self.postures if now - p.time < 2.0]
        # update rituals
        for r in self.rituals[:]:
            r.tick()
            if not r.active:
                self.rituals.remove(r)
                self.analytics.append(("ritual_end", self.world.current_time, r.ritual_id))

    # ---- perception helpers for organisms ----
    def hear_for(self, organism):
        heard = []
        for v in self.vocalizations:
            dist = math.hypot(organism.x - v.x, organism.y - v.y)
            if dist <= v.radius:
                # perceived strength reduces by distance and hearing sensitivity
                sensitivity = 0.5 + 0.5 * organism.dna.intelligence
                perceived = v.power * max(0, 1 - dist / v.radius) * sensitivity
                heard.append((v.token, perceived, v.pitch))
        return heard

    def smell_for(self, organism):
        marks = []
        for s in self.scents:
            dist = math.hypot(organism.x - s.x, organism.y - s.y)
            if dist <= s.radius:
                perc = s.strength * max(0, 1 - dist / s.radius) * (1 + organism.dna.intelligence*0.2)
                marks.append((s.tag, perc))
        return marks

    def see_postures(self, organism):
        visible = []
        for p in self.postures:
            dist = math.hypot(organism.x - p.x, organism.y - p.y)
            if dist <= p.radius:
                visible.append((p.posture_id, p.intensity))
        return visible

    # ---- analytics export ----
    def export_analytics(self, path):
        with open(path, "w", encoding="utf8") as f:
            for a in list(self.analytics):
                f.write(str(a) + "\n")
