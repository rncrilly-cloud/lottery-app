import csv
import random
import itertools
from collections import Counter

# --- CONFIGURATION (UPDATED FOR BONUS BALLS) ---
# Format: 'pick': Main balls, 'bonus_pick': Bonus balls, 'bonus_max': Max number for bonus
GAME_CONFIG = {
    '1': {'name': 'Lotto',        'file': 'lotto.csv',      'max': 59, 'pick': 6, 'bonus_pick': 1, 'bonus_max': 59},
    '2': {'name': 'EuroMillions', 'file': 'euro.csv',       'max': 50, 'pick': 5, 'bonus_pick': 2, 'bonus_max': 12},
    '3': {'name': 'Thunderball',  'file': 'thunder.csv',    'max': 39, 'pick': 5, 'bonus_pick': 1, 'bonus_max': 14},
    '4': {'name': 'Set For Life', 'file': 'setforlife.csv', 'max': 47, 'pick': 5, 'bonus_pick': 1, 'bonus_max': 10}
}

class LotteryEngine:
    def __init__(self, config):
        self.name = config['name']
        self.filename = config['file']
        self.max_number = config['max']
        self.numbers_to_pick = config['pick']
        self.bonus_pick = config['bonus_pick']
        self.bonus_max = config['bonus_max']
        
        self.history = []
        self.bonus_history = []
        
        self.frequency = Counter()       # Main numbers
        self.bonus_frequency = Counter() # Bonus numbers
        
        # Deep Patterns (Main Numbers Only)
        self.pair_frequency = Counter()
        self.triplet_frequency = Counter()
        self.quad_frequency = Counter()
        self.quint_frequency = Counter()
        self.sext_frequency = Counter()

    def load_data(self):
        print(f"\n--- Loading {self.name} Data ---")
        try:
            with open(self.filename, 'r') as f:
                reader = csv.reader(f)
                for row in reader:
                    # Clean row to just integers
                    raw_nums = []
                    for item in row:
                        try:
                            if item.strip().isdigit():
                                raw_nums.append(int(item.strip()))
                        except ValueError: continue
                    
                    # We need enough numbers for a full draw
                    total_needed = self.numbers_to_pick + self.bonus_pick
                    
                    if len(raw_nums) >= total_needed:
                        # 1. SPLIT MAIN vs BONUS
                        main_part = raw_nums[:self.numbers_to_pick]
                        bonus_part = raw_nums[self.numbers_to_pick : self.numbers_to_pick + self.bonus_pick]
                        
                        # 2. PROCESS MAIN
                        main_part = sorted(list(set(main_part)))
                        main_part = [n for n in main_part if 1 <= n <= self.max_number]
                        
                        if len(main_part) == self.numbers_to_pick:
                            self.history.append(main_part)
                            self.frequency.update(main_part)
                            
                            # Deep Patterns
                            self.pair_frequency.update(itertools.combinations(main_part, 2))
                            self.triplet_frequency.update(itertools.combinations(main_part, 3))
                            self.quad_frequency.update(itertools.combinations(main_part, 4))
                            if len(main_part) >= 5:
                                self.quint_frequency.update(itertools.combinations(main_part, 5))
                            if len(main_part) >= 6:
                                self.sext_frequency.update(itertools.combinations(main_part, 6))

                        # 3. PROCESS BONUS
                        bonus_part = [n for n in bonus_part if 1 <= n <= self.bonus_max]
                        if len(bonus_part) == self.bonus_pick:
                            self.bonus_history.append(bonus_part)
                            self.bonus_frequency.update(bonus_part)
                            
            print(f"✅ Loaded {len(self.history)} draws.")
            
        except FileNotFoundError:
            print(f"❌ Error: Could not find '{self.filename}'")

    def get_tiers(self, elite_count=15):
        ranked = [num for num, count in self.frequency.most_common()]
        all_nums = set(range(1, self.max_number + 1))
        unseen = list(all_nums - set(ranked))
        full = ranked + unseen
        return full[:elite_count], full[elite_count:]

    def generate(self, multiplier, elite_pool, reserve_pool):
        # --- GENERATE MAIN NUMBERS ---
        population = []
        weights = []
        
        for num in elite_pool:
            population.append(num)
            weights.append(self.frequency[num] * multiplier)
            
        for num in reserve_pool:
            population.append(num)
            weights.append(max(1, self.frequency[num]))

        main_selection = set()
        while len(main_selection) < self.numbers_to_pick:
            pick = random.choices(population, weights=weights, k=1)[0]
            main_selection.add(pick)
            
        # --- GENERATE BONUS NUMBERS ---
        bonus_population = []
        bonus_weights = []
        for n in range(1, self.bonus_max + 1):
            bonus_population.append(n)
            freq = self.bonus_frequency.get(n, 0)
            bonus_weights.append(max(1, freq * multiplier))
            
        bonus_selection = set()
        while len(bonus_selection) < self.bonus_pick:
            pick = random.choices(bonus_population, weights=bonus_weights, k=1)[0]
            bonus_selection.add(pick)
            
        return sorted(list(main_selection)), sorted(list(bonus_selection))

    def analyze_probability(self, ticket):
        if not self.history: return

        # 1. INDIVIDUAL STRENGTH
        total_draws = len(self.history)
        global_avg = sum(self.frequency.values()) / self.max_number
        global_prob = (global_avg / total_draws) * 100
        
        ticket_freq = sum(self.frequency[num] for num in ticket)
        ticket_avg = ticket_freq / len(ticket)
        ticket_prob = (ticket_avg / total_draws) * 100
        
        strength_improvement = ((ticket_prob - global_prob) / global_prob) * 100

        # 2. GROUP COHESION
        ticket_pairs = list(itertools.combinations(ticket, 2))
        total_pair_prob = 0
        for pair in ticket_pairs:
            count = self.pair_frequency.get(pair, 0)
            total_pair_prob += (count / total_draws) * 100

        avg_cohesion = total_pair_prob / len(ticket_pairs) if ticket_pairs else 0
        cohesion_improvement = ((avg_cohesion - 1.5) / 1.5) * 100

        print(f"\n📊 STATISTICAL BREAKDOWN (Main Numbers Only)")
        # --- SPECIFIC TITLE ---
        print(f"   Based on statistical historical data these numbers have a {strength_improvement:+.1f}% chance of appearing")
        print(f"   (compared to a standard random selection).")
        print("-" * 50)
        
        if cohesion_improvement > 0:
            print(f"   🔗 Group Connection: {cohesion_improvement:+.1f}% more likely to appear together")
        else:
            print(f"   🔗 Group Connection: {cohesion_improvement:+.1f}% (Below average connection)")

    def analyze_deep_patterns(self, ticket):
        print(f"\n🔍 DEEP PATTERN SCAN")
        
        def check_pattern(size, counter, label):
            if len(ticket) >= size:
                found = []
                combos = list(itertools.combinations(ticket, size))
                for c in combos:
                    count = counter.get(c, 0)
                    if count > 0:
                        found.append((c, count))
                
                if found:
                    print(f"   👉 {label} Found ({len(found)}):")
                    for c, count in found:
                        print(f"      • {c} appeared {count} times.")

        check_pattern(6, self.sext_frequency, "SEXTUPLETS (6 Numbers)")
        check_pattern(5, self.quint_frequency, "QUINTS (5 Numbers)")
        check_pattern(4, self.quad_frequency, "QUADS (4 Numbers)")
        check_pattern(3, self.triplet_frequency, "TRIPLETS (3 Numbers)")
        
        self.analyze_probability(ticket)

    def analyze_user_numbers(self):
        print(f"\n✍️  MANUAL ENTRY")
        print(f"   Enter {self.numbers_to_pick} MAIN numbers (e.g. 5, 12, 33...)")
        user_input = input("   Main Numbers: ")
        
        try:
            ticket = [int(x.strip()) for x in user_input.split(',')]
            ticket = sorted(list(set(ticket)))
            
            if len(ticket) != self.numbers_to_pick:
                print(f"⚠️  Error: You need {self.numbers_to_pick} main numbers.")
                return
            if any(n > self.max_number or n < 1 for n in ticket):
                print(f"⚠️  Error: Numbers must be between 1 and {self.max_number}.")
                return

            print(f"\n🎫 ANALYZING: {ticket}")
            self.analyze_deep_patterns(ticket)
            
        except ValueError:
            print("⚠️  Error: Invalid numbers.")

# --- EXECUTION ---
print("Select Game:")
for key, config in GAME_CONFIG.items():
    print(f"{key}: {config['name']}")

choice = input("\nEnter number (1-4): ")

if choice in GAME_CONFIG:
    lotto = LotteryEngine(GAME_CONFIG[choice])
    lotto.load_data()
    
    if lotto.history:
        print("\nMode:")
        print("1: 🎲 Generate Ticket")
        print("2: ✍️  Test My Own Numbers")
        mode = input("Enter 1 or 2: ")
        
        if mode == '1':
            print("\n⚙️  STRATEGY")
            print("   1 = Natural | 2 = Weighted | 10 = Aggressive")
            try:
                mult = int(input("   Aggression (Default 2): ") or 2)
            except: mult = 2

            elite, reserve = lotto.get_tiers(15)
            main_ticket, bonus_ticket = lotto.generate(mult, elite, reserve)
            
            print(f"\n🎫 GENERATED TICKET")
            print(f"   MAIN:  {main_ticket}")
            print(f"   BONUS: {bonus_ticket}")
            
            lotto.analyze_deep_patterns(main_ticket)
            
        elif mode == '2':
            lotto.analyze_user_numbers()
    else:
        print("Check CSV files.")
else:
    print("Invalid Selection.")