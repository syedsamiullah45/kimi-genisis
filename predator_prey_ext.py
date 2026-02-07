import pygame
import random
import math
import numpy as np
from enum import Enum
from dataclasses import dataclass, field
from typing import List, Dict, Tuple, Optional

# Signal types for communication
class SignalType(Enum):
    DANGER = 0
    FOOD = 1
    MATING = 2
    TERRITORY = 3
    LEADERSHIP = 4 # Used by confident prey to rally, or by predators to coordinate a hunt
    RALLY_SIGNAL = 5 

@dataclass
class Signal:
    signal_type: SignalType
    source_x: float
    source_y: float
    strength: float = 1.0
    radius: float = 100.0
    age: float = 0.0
    max_age: float = 200.0

# Placeholder classes needed for the script to run standalone (assuming the user has them defined elsewhere)
class World:
    def __init__(self, WIDTH=800, HEIGHT=600):
        self.WIDTH = WIDTH
        self.HEIGHT = HEIGHT
        self.foods = []
        self.organisms = [] # Assume Organism instances are here
        
class Food:
    def __init__(self, x, y):
        self.x = x
        self.y = y

@dataclass
class DNA:
    speed: float = 1.0
    vision_radius: float = 80.0
    max_energy: float = 100.0
    
@dataclass
class Emotion:
    fear: float = 0.0
    confidence: float = 0.5

class Organism:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.dna = DNA()
        self.emotion = Emotion()
        self.size = 10
        self.energy = 100
        self.traits = {}
        # 1. State/Intent field added to organism (Prey states: idle, flee, assist, rally)
        self.state = "idle" 
        self.direction = random.uniform(0, 2 * math.pi) # For idle movement

class Predator(Organism):
    def __init__(self, x, y, config):
        super().__init__(x, y)
        self.speed = config['base_speed'] * 1.5
        self.vision_radius = config['base_vision_radius'] * 1.2
        self.size = config['base_size'] * 1.5
        self.attack_cooldown = 0
        self.direction = random.uniform(0, 2 * math.pi)
        self.world = None
        # Predator states: exploratory, hunt_solo, hunt_group
        self.state = "exploratory" 
        self.target = None # The organism it is currently chasing/hunting

# End of placeholder classes

class PredatorPreySystem:
    def __init__(self, world, config=None):
        self.world = world
        self.predators = []
        self.signals = []
        self.leader_organisms = []  # Track dominant organisms
        
        # Enhanced configuration
        self.config = {
            'food_spawn_rate': 0.1,
            'predator_spawn_chance': 0.001,
            'base_vision_radius': 80,
            'base_speed': 1.5,
            'base_size': 12,
            'predator_energy_gain': 40,
            'predator_energy_decay': 0.08,
            'predator_attack_cooldown': 45,
            'predator_reproduction_threshold': 120,
            'predator_reproduction_cost': 80,
            'signal_radius': 120,
            'prey_fear_response': 0.8,
            'prey_breeding_cost': 50,
            'prey_breeding_threshold': 70,
            'mutation_rate': 0.1,
            'territorial_radius': 150,
            'group_formation_threshold': 0.7,
            'leadership_threshold': 0.8,  # When organisms become dominant
            'evolution_rate': 0.05,  # How fast organisms adapt
        }
        
        if config:
            self.config.update(config)

    def emit_signal(self, signal_type, x, y, strength=1.0, radius=None):
        """Helper function to emit a new signal"""
        rad = radius if radius is not None else self.config['signal_radius']
        self.signals.append(Signal(signal_type, x, y, strength, rad))
    
    def update(self, dt):
        # Enhanced food system - grows in areas with fewer organisms
        self.update_food_system(dt)
        
        # Natural predator emergence based on ecosystem balance
        self.update_predator_population(dt)
        
        # Update and age signals
        self.update_signals(dt)
        
        # Process signals for all creatures to set intent/state
        self.process_signals()      # Sets PREY states
        self.process_predator_signals() # Sets PREDATOR states from signals
        
        # Update organisms (Prey) behaviors based on state/intent
        self.update_organisms(dt)

        # Update predators with ecosystem awareness (executes PREDATOR states)
        self.update_predators(dt)
        
        # Evolve organisms based on survival
        self.evolve_organisms(dt)
        
        # Update leadership hierarchy
        self.update_leadership()

    def update_signals(self, dt):
        """Ages and removes old signals"""
        for signal in self.signals[:]:
            signal.age += dt
            if signal.age > signal.max_age:
                self.signals.remove(signal)

    def process_signals(self):
        """Process signals for all prey organisms to set their state."""
        for org in self.world.organisms:
            self.process_signals_for_organism(org)
            
    def process_predator_signals(self):
        """Predator response to signals (for pack hunting)."""
        for pred in self.predators:
            if pred.traits['social'] < 0.3 or pred.state == "hunt_solo":
                continue
                
            for signal in self.signals:
                if signal.signal_type == SignalType.LEADERSHIP:
                    dist = math.sqrt((pred.x - signal.source_x)**2 + (pred.y - signal.source_y)**2)
                    if dist < signal.radius * 1.5: # Wider range for social call
                        # Predator approaches the leader to join the hunt
                        pred.state = "hunt_group"

    def update_organisms(self, dt):
        """Processes behavior for all prey organisms based on their current state."""
        for organism in self.world.organisms[:]:
            if organism.energy <= 0:
                self.world.organisms.remove(organism)
                continue
            
            # Decay fear and confidence
            organism.emotion.fear = max(0, organism.emotion.fear - 0.01 * dt)
            organism.emotion.confidence = min(1.0, organism.emotion.confidence + 0.005 * dt)
            
            # 3. Apply state behavior
            self.update_behavior(organism, dt)
            
            # Reset state to idle after movement unless condition persists (signals will reset it next tick)
            organism.state = "idle" 
            
            self.keep_in_bounds(organism)

    # 3. Handle each state in a separate behavior update
    def update_behavior(self, organism, dt):
        """Dispatches behavior based on the organism's current state."""
        if organism.state == "flee":
            self.flee_behavior(organism, dt)
        elif organism.state == "assist":
            self.group_defense_behavior(organism, dt)
        elif organism.state == "rally":
            self.follow_leader(organism, dt)
        else:
            self.idle_behavior(organism, dt)

    def get_nearest_predator(self, organism):
        """Finds the nearest predator to an organism."""
        return min(self.predators, key=lambda p: (p.x - organism.x)**2 + (p.y - organism.y)**2, default=None)

    def get_nearest_leader(self, organism):
        """Finds the nearest leader organism (Prey leader for rally)."""
        return min(self.leader_organisms, 
                   key=lambda l: (l.x - organism.x)**2 + (l.y - organism.y)**2 
                   if l != organism else float('inf'), 
                   default=None)

    # --- Prey Behavior Implementations ---
    
    def flee_behavior(self, organism, dt):
        """Moves organism away from the nearest predator (flee state)."""
        nearest_pred = self.get_nearest_predator(organism)
        if not nearest_pred:
            return

        # Flee directly away from the nearest predator
        flee_angle = math.atan2(organism.y - nearest_pred.y, organism.x - nearest_pred.x)
        
        flee_intensity = organism.dna.speed * (1.0 + organism.emotion.fear * 0.5)
        
        organism.x += math.cos(flee_angle) * flee_intensity * dt
        organism.y += math.sin(flee_angle) * flee_intensity * dt

    # 4. Add a simple group defense behavior
    def group_defense_behavior(self, organism, dt):
        """Moves organism toward the nearest predator for defense (assist state)."""
        # Look for nearest predator
        nearest_pred = self.get_nearest_predator(organism)
        
        if not nearest_pred:
            return
            
        dist = math.sqrt((organism.x - nearest_pred.x)**2 + (organism.y - nearest_pred.y)**2)
        
        if dist < 100:
            # Move toward predator (defense/confrontation)
            angle = math.atan2(nearest_pred.y - organism.y, nearest_pred.x - organism.x)
            
            # Confident organisms approach faster
            defense_speed = organism.dna.speed * 0.7 * (organism.emotion.confidence + 0.1) 
            
            organism.x += math.cos(angle) * defense_speed * dt
            organism.y += math.sin(angle) * defense_speed * dt
        else:
            # If not close enough, stay put or wander
            self.idle_behavior(organism, dt)

    def follow_leader(self, organism, dt):
        """Moves organism toward the nearest leader (rally state)."""
        nearest_leader = self.get_nearest_leader(organism)
        
        if not nearest_leader:
            return
            
        # Move toward leader
        angle = math.atan2(nearest_leader.y - organism.y, nearest_leader.x - organism.x)
        
        # Follow speed is moderate
        follow_speed = organism.dna.speed * 0.5 
        
        organism.x += math.cos(angle) * follow_speed * dt
        organism.y += math.sin(angle) * follow_speed * dt

    def idle_behavior(self, organism, dt):
        """Organism wanders and looks for food when idle (default state)."""
        
        # Simple random movement
        organism.direction += random.uniform(-0.1, 0.1)
        speed = organism.dna.speed * 0.3 * dt
        organism.x += math.cos(organism.direction) * speed
        organism.y += math.sin(organism.direction) * speed
        
        # Simplified food consumption (finding nearest food)
        nearest_food = min(self.world.foods, key=lambda f: (f.x - organism.x)**2 + (f.y - organism.y)**2, default=None)
        if nearest_food:
            dist = math.sqrt((organism.x - nearest_food.x)**2 + (organism.y - nearest_food.y)**2)
            if dist < 20:
                self.world.foods.remove(nearest_food)
                organism.energy = min(organism.dna.max_energy, organism.energy + 20)
            elif dist < organism.dna.vision_radius:
                # Move towards food if seen
                angle = math.atan2(nearest_food.y - organism.y, nearest_food.x - organism.x)
                organism.x += math.cos(angle) * organism.dna.speed * 0.5 * dt
                organism.y += math.sin(angle) * organism.dna.speed * 0.5 * dt

    # --- End Prey Behaviors ---

    def update_food_system(self, dt):
        # Food grows in areas with lower organism density
        for _ in range(int(self.config['food_spawn_rate'] * dt * 100)):
            # Prefer areas with fewer organisms
            x, y = self.find_low_density_area()
            self.world.foods.append(Food(x, y))
    
    def find_low_density_area(self):
        # Find areas with few organisms for food growth
        attempts = 0
        while attempts < 10:
            x = random.randint(20, self.world.WIDTH - 20)
            y = random.randint(20, self.world.HEIGHT - 20)
            
            # Count organisms in vicinity
            nearby_organisms = 0
            for org in self.world.organisms:
                dist = math.sqrt((org.x - x)**2 + (org.y - y)**2)
                if dist < 100:  # Check 100 pixel radius
                    nearby_organisms += 1
            
            if nearby_organisms < 3:  # Low density area
                return x, y
            attempts += 1
        
        # Fallback to random position
        return (random.randint(20, self.world.WIDTH - 20), 
                random.randint(20, self.world.HEIGHT - 20))

    def update_predator_population(self, dt):
        # Natural predator emergence based on prey population and ecosystem health
        prey_count = len(self.world.organisms)
        if prey_count < 5:
            return  # Not enough prey to sustain predators
        
        # Spawn chance increases with prey population but decreases with too many predators
        predator_count = len(self.predators)
        ecosystem_balance = prey_count / max(1, predator_count * 10)
        
        spawn_chance = self.config['predator_spawn_chance'] * dt * ecosystem_balance
        
        if random.random() < spawn_chance and predator_count < 15:
            x = random.randint(50, self.world.WIDTH - 50)
            y = random.randint(50, self.world.HEIGHT - 50)
            self.predators.append(self.create_predator(x, y))

    def create_predator(self, x, y):
        predator = Predator(x, y, self.config)
        predator.world = self.world
        
        # Natural trait variation based on current ecosystem
        avg_prey_speed = self.get_average_prey_speed()
        traits = {
            'speed': max(0.8, random.normalvariate(avg_prey_speed * 1.2, 0.2)),
            'size': max(0.7, random.normalvariate(1.0, 0.15)),
            'vision': max(0.8, random.normalvariate(1.0, 0.25)),
            'aggression': random.uniform(0.4, 1.0),
            'social': random.uniform(0.1, 0.9),
            'stealth': random.uniform(0.2, 0.8),
            'endurance': random.uniform(0.5, 1.0),  # How long they can chase
        }
        
        predator.apply_traits(traits)
        return predator

    def get_average_prey_speed(self):
        if not self.world.organisms:
            return 1.0
        speeds = [org.dna.speed for org in self.world.organisms]
        return sum(speeds) / len(speeds)

    def keep_in_bounds(self, organism):
        """Keeps an organism within the world boundaries (simplified)"""
        margin = 10
        if organism.x < margin: organism.x = margin
        if organism.x > self.world.WIDTH - margin: organism.x = self.world.WIDTH - margin
        if organism.y < margin: organism.y = margin
        if organism.y > self.world.HEIGHT - margin: organism.y = self.world.HEIGHT - margin
        
    def get_nearby_prey(self, predator):
        """Gets prey within vision range (simplified)"""
        nearby = []
        for prey in self.world.organisms:
            dist = math.sqrt((predator.x - prey.x)**2 + (predator.y - prey.y)**2)
            if dist < predator.vision_radius:
                nearby.append(prey)
        return nearby

    def get_nearby_predators(self, predator):
        """Gets other predators within social range (simplified)"""
        nearby = []
        for other in self.predators:
            if other != predator:
                dist = math.sqrt((predator.x - other.x)**2 + (predator.y - other.y)**2)
                if dist < 100:
                    nearby.append(other)
        return nearby

    def social_behavior(self, predator, nearby_predators, dt):
        """Simple attraction to other predators"""
        center_x = sum(p.x for p in nearby_predators) / len(nearby_predators)
        center_y = sum(p.y for p in nearby_predators) / len(nearby_predators)
        
        angle = math.atan2(center_y - predator.y, center_x - predator.x)
        speed = predator.speed * predator.traits['social'] * 0.5 * dt
        
        predator.x += math.cos(angle) * speed
        predator.y += math.sin(angle) * speed

    def exploratory_behavior(self, predator, dt):
        """Random wandering behavior for predators (Predator idle state)"""
        # Small random change in direction
        predator.direction += random.uniform(-0.1, 0.1)
        
        # Move forward
        speed = predator.speed * 0.5 * dt
        predator.x += math.cos(predator.direction) * speed
        predator.y += math.sin(predator.direction) * speed

    def predator_reproduce(self, predator):
        """Simplified predator reproduction (assuming a Predator.reproduce method is available)"""
        predator.energy -= self.config['predator_reproduction_cost']
        
    def natural_population_control(self, dt):
        """Placeholder for natural population control (e.g., old age death)"""
        pass
        
    def update_predators(self, dt):
        for predator in self.predators[:]:
            # Energy management
            base_decay = self.config['predator_energy_decay'] * dt
            endurance_factor = 1.5 - predator.traits['endurance'] 
            energy_decay = base_decay * endurance_factor
            predator.energy -= energy_decay
            
            # Natural death
            if predator.energy <= 0:
                self.predators.remove(predator)
                continue
                
            # Update attack cooldown
            if predator.attack_cooldown > 0:
                predator.attack_cooldown -= dt
            
            # Determine/Set Predator State
            self.predator_set_state(predator)

            # Execute behavior based on state
            if predator.state == "hunt_solo":
                self.hunting_behavior(predator, dt)
            elif predator.state == "hunt_group":
                self.pack_hunting_behavior(predator, dt)
            else: # exploratory/idle/social
                nearby_predators = self.get_nearby_predators(predator)
                if nearby_predators and predator.traits['social'] > 0.4:
                    self.social_behavior(predator, nearby_predators, dt)
                else:
                    self.exploratory_behavior(predator, dt)

            # Keep within bounds
            self.keep_in_bounds(predator)
            
            # Natural reproduction
            if (predator.energy > self.config['predator_reproduction_threshold'] and
                random.random() < 0.01 * dt):
                self.predator_reproduce(predator)

    def predator_set_state(self, predator):
        """Predator decides its next state (hunt, social, exploratory)"""
        nearby_prey = self.get_nearby_prey(predator)
        hunger_urgency = max(0, 1 - predator.energy / 80)
        
        # If currently pack hunting, don't change state unless target is gone
        if predator.state == "hunt_group":
            return 
        
        if nearby_prey and hunger_urgency > 0.2:
            target = self.select_weakest_prey(predator, nearby_prey)
            predator.target = target # Set target
            
            # 6. Give predators a simple call signal for pack hunts
            if predator.traits['social'] > 0.6 and random.random() < 0.03:
                # Emit leadership signal to call others
                self.emit_signal(SignalType.LEADERSHIP, predator.x, predator.y, strength=0.9)
                predator.state = "hunt_group"
            else:
                predator.state = "hunt_solo"
        else: 
            predator.state = "exploratory"
            predator.target = None

    def pack_hunting_behavior(self, predator, dt):
        """Predator moves towards a social call or attempts to join the hunt."""
        
        # If the predator has a target, switch to direct hunting
        if predator.target and predator.target.energy > 0:
            self.hunting_behavior(predator, dt)
            return

        # Try to find the source of the nearest LEADERSHIP signal
        leader_signal = next((s for s in self.signals if s.signal_type == SignalType.LEADERSHIP), None)
        
        if leader_signal:
            # Move towards the signal source to join the pack
            angle = math.atan2(leader_signal.source_y - predator.y, leader_signal.source_x - predator.x)
            
            speed = predator.speed * predator.traits['social'] * 0.8 * dt
            
            predator.x += math.cos(angle) * speed
            predator.y += math.sin(angle) * speed
            
            # If close to the signal source, look for prey
            dist_to_signal = math.sqrt((predator.x - leader_signal.source_x)**2 + (predator.y - leader_signal.source_y)**2)
            if dist_to_signal < 80:
                # Once close, if prey is spotted, start solo hunt on that target
                nearby_prey = self.get_nearby_prey(predator)
                if nearby_prey:
                    target = self.select_weakest_prey(predator, nearby_prey)
                    predator.target = target
                    predator.state = "hunt_solo" # Switch to direct hunting behavior
                # If no prey, stay in group hunt state, following the social signal
        else:
            # Signal vanished, go back to exploring
            predator.state = "exploratory"


    def select_weakest_prey(self, predator, nearby_prey):
        """Target the most vulnerable prey - natural selection in action"""
        best_target = None
        best_vulnerability = -1
        
        for prey in nearby_prey:
            vulnerability = self.calculate_prey_vulnerability(predator, prey)
            
            if vulnerability > best_vulnerability:
                best_vulnerability = vulnerability
                best_target = prey
        
        return best_target

    def calculate_prey_vulnerability(self, predator, prey):
        """Calculate how vulnerable prey is to this predator"""
        # Distance factor (closer = more vulnerable)
        dist = math.sqrt((predator.x - prey.x)**2 + (predator.y - prey.y)**2)
        dist_score = 1 - (dist / predator.vision_radius)
        
        # Speed difference (slower prey = more vulnerable)
        speed_ratio = prey.dna.speed / predator.speed
        speed_score = 1 - min(1.0, speed_ratio)
        
        # Size difference (smaller prey = easier to catch)
        size_ratio = prey.size / predator.size
        size_score = 1 - min(1.0, size_ratio)
        
        # Fear level (more scared = worse decisions)
        fear_score = prey.emotion.fear
        
        # Isolation (alone = more vulnerable)
        isolation = self.calculate_isolation(prey)
        
        # Overall vulnerability score
        vulnerability = (
            dist_score * 0.3 +
            speed_score * 0.25 +
            size_score * 0.15 +
            fear_score * 0.2 +
            isolation * 0.1
        )
        
        return vulnerability

    def calculate_isolation(self, prey):
        """Calculate how isolated this prey is from others"""
        nearby_allies = 0
        for other in self.world.organisms:
            if other != prey:
                dist = math.sqrt((prey.x - other.x)**2 + (prey.y - other.y)**2)
                if dist < 80:  # Ally within 80 pixels
                    nearby_allies += 1
        
        # More isolated = more vulnerable
        return max(0, 1 - nearby_allies / 5)

    # Modified to use predator.target and calculate urgency internally
    def hunting_behavior(self, predator, dt):
        """Handles solo hunting and target pursuit (hunt_solo state)."""
        target = predator.target
        if not target or target.energy <= 0:
            predator.state = "exploratory"
            predator.target = None
            return
            
        hunger_urgency = max(0, 1 - predator.energy / 80)

        # Enhanced hunting with endurance tracking
        angle = math.atan2(target.y - predator.y, target.x - predator.x)
        
        # Add hunting error based on predator traits
        error = (1 - predator.traits['aggression']) * 0.4 * random.uniform(-1, 1)
        angle += error
        
        # Speed based on hunger and endurance
        base_speed = predator.speed * (0.6 + hunger_urgency * 0.6)
        endurance_bonus = predator.traits['endurance'] * 0.3
        speed_multiplier = base_speed + endurance_bonus
        
        predator.direction = angle
        predator.x += math.cos(angle) * speed_multiplier * dt
        predator.y += math.sin(angle) * speed_multiplier * dt
        
        # Attack if close enough
        dist = math.sqrt((predator.x - target.x)**2 + (predator.y - target.y)**2)
        if dist < predator.size and predator.attack_cooldown <= 0:
            self.predator_attack(predator, target)

    def predator_attack(self, predator, prey):
        # Realistic attack success based on relative capabilities
        speed_advantage = predator.speed / max(0.1, prey.dna.speed)
        size_advantage = predator.size / max(1, prey.size)
        
        base_success = 0.6
        success_chance = min(0.95, base_success + 
                           (speed_advantage - 1) * 0.2 +
                           (size_advantage - 1) * 0.1 -
                           prey.emotion.confidence * 0.3)  # Confident prey escape more
        
        if random.random() < success_chance:
            # Successful hunt - remove prey
            prey.energy = 0
            
            # 5. Make predator attacks actually kill
            if prey in self.world.organisms:
                self.world.organisms.remove(prey)
            
            # Energy gain based on prey quality
            energy_gain = self.config['predator_energy_gain'] * (prey.size / 15)
            predator.energy = min(200, predator.energy + energy_gain)
            
            # Strong danger signal
            self.emit_signal(SignalType.DANGER, prey.x, prey.y, strength=1.2)
            
            # Cooldown based on effort
            effort = 1 + (1 - success_chance)  # Failed attempts are more tiring
            predator.attack_cooldown = self.config['predator_attack_cooldown'] * effort
            
            # Reset state and target after successful kill
            predator.state = "exploratory" 
            predator.target = None
            
        else:
            # Failed attack - prey escapes
            predator.energy -= 15  # Energy cost for failure
            predator.attack_cooldown = self.config['predator_attack_cooldown'] * 0.8
            
            # Prey gains confidence from escape
            prey.emotion.confidence = min(1.0, prey.emotion.confidence + 0.2)
            
            # Weaker danger signal
            self.emit_signal(SignalType.DANGER, prey.x, prey.y, strength=0.6)

    def evolve_organisms(self, dt):
        """Organisms evolve based on survival experiences"""
        for organism in self.world.organisms:
            # Learning from near-death experiences
            if organism.emotion.fear > 0.7 and random.random() < 0.1 * dt:
                # Become faster after surviving danger
                organism.dna.speed *= 1.02
                organism.emotion.confidence += 0.1
            
            # Evolve better vision if often hungry
            if organism.energy < 30 and random.random() < 0.05 * dt:
                organism.dna.vision_radius *= 1.01
            
            # REWARD FOR GROUP BEHAVIOR / SURVIVAL
            if organism.emotion.confidence > 0.6 and random.random() < 0.02 * dt:
                # Increase social trait for successful, confident organisms
                organism.traits['social'] = min(1.0, organism.traits.get('social', 0.5) + 0.01)

            # Natural trait drift
            if random.random() < self.config['evolution_rate'] * dt:
                self.mutate_organism(organism)

    def mutate_organism(self, organism):
        """Small random mutations in organisms"""
        mutation_strength = 0.05
        
        # Mutate various traits
        organism.dna.speed *= random.uniform(1 - mutation_strength, 1 + mutation_strength)
        organism.dna.vision_radius *= random.uniform(1 - mutation_strength, 1 + mutation_strength)
        organism.dna.max_energy *= random.uniform(1 - mutation_strength/2, 1 + mutation_strength/2)
        
        # Keep within reasonable bounds
        organism.dna.speed = max(0.5, min(3.0, organism.dna.speed))
        organism.dna.vision_radius = max(30, min(150, organism.dna.vision_radius))

    def update_leadership(self):
        """Identify dominant organisms that lead others"""
        self.leader_organisms.clear()
        
        for organism in self.world.organisms:
            # Check if organism has a 'social' trait (initialize if missing)
            if 'social' not in organism.traits:
                organism.traits['social'] = 0.5
                
            # Calculate leadership score based on multiple factors
            leadership_score = (
                organism.dna.speed * 0.3 +
                organism.size * 0.2 +
                organism.emotion.confidence * 0.3 +
                (1 - organism.emotion.fear) * 0.2
            )
            
            if leadership_score > self.config['leadership_threshold']:
                self.leader_organisms.append(organism)
                
                # Leaders occasionally emit guidance signals
                if random.random() < 0.02:
                    self.emit_signal(SignalType.LEADERSHIP, organism.x, organism.y, 
                                   strength=0.8, radius=150)

    def process_signals_for_organism(self, organism):
        """2. Modify your signal processing to set state instead of instantly moving"""
        # Ensure social trait exists before using it
        if 'social' not in organism.traits:
            organism.traits['social'] = 0.5
            
        for signal in self.signals:
            dist = math.sqrt((organism.x - signal.source_x)**2 + (organism.y - signal.source_y)**2)
            if dist < signal.radius:
                effective_strength = signal.strength * (1 - dist/signal.radius)
                
                if signal.signal_type == SignalType.DANGER:
                    self.process_danger_signal(organism, signal, effective_strength)
                elif signal.signal_type == SignalType.LEADERSHIP:
                    self.process_leadership_signal(organism, signal, effective_strength)
                # Removed old RALLY_SIGNAL movement logic.

    def process_danger_signal(self, organism, signal, strength):
        # Enhanced fear response based on organism traits
        fear_susceptibility = 1.0 - organism.emotion.confidence
        fear_increase = 0.5 * strength * fear_susceptibility
        organism.emotion.fear = min(1.0, organism.emotion.fear + fear_increase)
        
        # Set state based on confidence
        if organism.emotion.confidence < 0.4:
            organism.state = "flee"
        else:
            organism.state = "assist"

    def process_leadership_signal(self, organism, signal, strength):
        # Less confident organisms follow leaders
        if organism.emotion.confidence < 0.6 and organism.emotion.fear > 0.3:
            # Sets state to rally, which is handled by follow_leader
            organism.state = "rally" 
            
            # Gain slight confidence from following leader
            organism.emotion.confidence = min(1.0, organism.emotion.confidence + 0.005)

    def draw_ecosystem_info(self, screen_surface, font, camera_x, camera_y, zoom):
        """Display ecosystem statistics (This method requires a pygame setup to work)"""
        prey_count = len(self.world.organisms)
        predator_count = len(self.predators)
        leader_count = len(self.leader_organisms)
        
        info_text = [
            f"Prey: {prey_count}",
            f"Predators: {predator_count}",
            f"Leaders: {leader_count}",
            f"Avg Prey Speed: {self.get_average_prey_speed():.2f}"
        ]
        
        for i, text in enumerate(info_text):
            text_surface = font.render(text, True, (255, 255, 255))
            screen_surface.blit(text_surface, (10, 10 + i * 25))

        # Highlight leader organisms (This method requires a pygame setup to work)
        for leader in self.leader_organisms:
            # Placeholder for drawing logic that requires pygame objects
            # display_x = leader.x * zoom + camera_x
            # display_y = leader.y * zoom + camera_y
            # display_size = leader.size * zoom
            
            # pygame.draw.circle(screen_surface, (255, 215, 0), 
            #                  (int(display_x), int(display_y - display_size - 5)), 
            #                  int(display_size * 0.3))
            pass