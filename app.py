import streamlit as st
import pandas as pd
import random
import itertools
from collections import Counter

# --- CONFIGURATION (NOW INCLUDES BONUS BALL RULES) ---
# Format: 'pick': Main balls, 'bonus_pick': Bonus balls, 'bonus_max': Max number for bonus
GAME_CONFIG = {
    "Lotto":        {"file": "lotto.csv",      "max": 59, "pick": 6, "bonus_pick": 1, "bonus_max": 59},
    "EuroMillions": {"file": "euro.csv",       "max": 50, "pick": 5, "bonus_pick": 2, "bonus_max": 12},
    "Thunderball":  {"file": "thunder.csv",    "max": 39, "pick": 5, "bonus_pick": 1, "bonus_max": 14},
    "Set For Life": {"file": "setforlife.csv", "max": 47, "pick": 5, "bonus_pick": 1, "bonus_max": 10}
}

class LotteryEngine:
    def __init__(self, settings):
        self.filename = settings['file']
        self.max_num = settings['max']
        self.pick_num = settings['pick']
        self.bonus_pick = settings['bonus_pick']
        self.bonus_max = settings['bonus_max']
        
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
        
        self.load_data()

    def load_data(self):
        try:
            with open(self.filename, 'r') as f:
                for line in f:
                    # Clean line to just numbers
                    parts = line.strip().split(',')
                    raw_nums = []
                    for p in parts:
                        if p.strip().isdigit():
                            raw_nums.append(int(p.strip()))
                    
                    # We need enough numbers for a full draw
                    total_needed = self.pick_num + self.bonus_pick
                    
                    if len(raw_nums) >= total_needed:
                        # 1. SPLIT MAIN vs BONUS
                        # We assume CSV format is: [Main Numbers] then [Bonus Numbers]
                        main_part = raw_nums[:self.pick_num]
                        bonus_part = raw_nums[self.pick_num : self.pick_num + self.bonus_pick]
                        
                        # 2. PROCESS MAIN
                        main_part = sorted(list(set(main_part))) # Remove dupes and sort
                        # Filter invalid main numbers
                        main_part = [n for n in main_part if 1 <= n <= self.max_num]
                        
                        if len(main_part) == self.pick_num:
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
                        # Filter invalid bonus numbers
                        bonus_part = [n for n in bonus_part if 1 <= n <= self.bonus_max]
                        
                        if len(bonus_part) == self.bonus_pick:
                            self.bonus_history.append(bonus_part)
                            self.bonus_frequency.update(bonus_part)

        except FileNotFoundError:
            st.error(f"Could not find {self.filename}")

    def get_tiers(self, elite_count=15):
        # MAIN TIERS
        ranked = [n for n, c in self.frequency.most_common()]
        all_nums = set(range(1, self.max_num + 1))
        unseen = list(all_nums - set(ranked))
        full = ranked + unseen
        main_elite = full[:elite_count]
        main_reserve = full[elite_count:]
        
        return main_elite, main_reserve

    def generate(self, multiplier, elite_pool, reserve_pool):
        # --- GENERATE MAIN NUMBERS ---
        population = []
        weights = []
        
        for n in elite_pool:
            population.append(n)
            weights.append(self.frequency[n] * multiplier) 
        for n in reserve_pool:
            population.append(n)
            weights.append(max(1, self.frequency[n]))

        main_selection = set()
        while len(main_selection) < self.pick_num:
            pick = random.choices(population, weights=weights, k=1)[0]
            main_selection.add(pick)
            
        # --- GENERATE BONUS NUMBERS ---
        # Bonus balls use a simple weighted system (no tiers needed usually as pool is small)
        bonus_population = []
        bonus_weights = []
        
        # Build bonus weights
        for n in range(1, self.bonus_max + 1):
            bonus_population.append(n)
            # Weight = Frequency * Multiplier (give them the same heat)
            freq = self.bonus_frequency.get(n, 0)
            bonus_weights.append(max(1, freq * multiplier))
            
        bonus_selection = set()
        while len(bonus_selection) < self.bonus_pick:
            pick = random.choices(bonus_population, weights=bonus_weights, k=1)[0]
            bonus_selection.add(pick)

        return sorted(list(main_selection)), sorted(list(bonus_selection))

    def calculate_probability(self, ticket):
        if not self.history: return 0, 0
        total_draws = len(self.history)
        
        # Individual Strength
        global_avg = sum(self.frequency.values()) / self.max_num
        global_prob = (global_avg / total_draws) * 100
        
        ticket_freq = sum(self.frequency[num] for num in ticket)
        ticket_avg = ticket_freq / len(ticket)
        ticket_prob = (ticket_avg / total_draws) * 100
        
        strength_score = ((ticket_prob - global_prob) / global_prob) * 100

        # Group Cohesion
        pairs = list(itertools.combinations(ticket, 2))
        total_pair_prob = 0
        for pair in pairs:
            total_pair_prob += (self.pair_frequency.get(pair, 0) / total_draws) * 100
            
        avg_cohesion = total_pair_prob / len(pairs) if pairs else 0
        cohesion_score = ((avg_cohesion - 1.5) / 1.5) * 100
        
        return strength_score, cohesion_score

    def scan_deep_patterns(self, ticket):
        results = {'triplets':[], 'quads':[], 'quints':[], 'sexts':[]}
        def check(size, counter, key):
            if len(ticket) >= size:
                for c in itertools.combinations(ticket, size):
                    if counter[c] > 0: results[key].append((c, counter[c]))
        
        check(3, self.triplet_frequency, 'triplets')
        check(4, self.quad_frequency, 'quads')
        check(5, self.quint_frequency, 'quints')
        check(6, self.sext_frequency, 'sexts')
        return results

# --- FRONT END UI ---
st.set_page_config(page_title="Lotto AI", page_icon="🎰", layout="wide")

st.title("🎰 Professional Lottery AI")
st.markdown("### Weighted Probability Engine (Main + Bonus)")

# 1. SIDEBAR
st.sidebar.header("⚙️ Game Settings")
game_choice = st.sidebar.selectbox("Select Game", list(GAME_CONFIG.keys()))

settings = GAME_CONFIG[game_choice]
engine = LotteryEngine(settings)

if len(engine.history) > 0:
    st.sidebar.success(f"Loaded {len(engine.history)} draws.")
    
    st.sidebar.markdown("---")
    mode = st.sidebar.radio("Operation Mode", ["🎲 Generate Ticket", "✍️ Test My Numbers"])
    
    main_ticket = []
    bonus_ticket = []

    if mode == "🎲 Generate Ticket":
        st.sidebar.subheader("Strategy")
        multiplier = st.sidebar.slider("Aggression Level", 1, 20, 2)
        elite_size = st.sidebar.number_input("Elite Pool Size", 10, 25, 15)
        
        if st.sidebar.button("Generate Ticket", type="primary"):
            elite, reserve = engine.get_tiers(elite_size)
            main_ticket, bonus_ticket = engine.generate(multiplier, elite, reserve)

    elif mode == "✍️ Test My Numbers":
        st.info(f"Enter {settings['pick']} Main Numbers + {settings['bonus_pick']} Bonus")
        colA, colB = st.columns(2)
        with colA:
            user_main = st.text_input("Main Numbers (comma sep)", "")
        with colB:
            user_bonus = st.text_input("Bonus Numbers (comma sep)", "")
            
        if st.button("Analyze Custom Numbers", type="primary"):
            try:
                # Parse Main
                m = [int(x.strip()) for x in user_main.split(',')]
                m = sorted(list(set(m)))
                # Parse Bonus
                b = [int(x.strip()) for x in user_bonus.split(',')]
                b = sorted(list(set(b)))
                
                # Check valid count
                valid_main = len(m) == settings['pick']
                valid_bonus = len(b) == settings['bonus_pick']
                
                if valid_main and valid_bonus:
                    main_ticket, bonus_ticket = m, b
                else:
                    st.error(f"Error: Required {settings['pick']} Main and {settings['bonus_pick']} Bonus numbers.")
            except:
                st.error("Invalid numbers entered. Please use commas.")

    # 3. DISPLAY RESULTS
    if main_ticket:
        st.markdown("---")
        
        # --- VISUAL TICKET DISPLAY ---
        st.subheader("🎫 Generated Ticket")
        
        # Dynamic Columns: Main Balls + Separator + Bonus Balls
        total_cols = len(main_ticket) + len(bonus_ticket) + 1
        cols = st.columns(total_cols)
        
        # Draw Main Balls
        elite_pool, _ = engine.get_tiers(15)
        for i, num in enumerate(main_ticket):
            lbl = "🔥 Hot" if num in elite_pool else "Main"
            cols[i].metric(label=lbl, value=num)
            
        # Draw Separator
        cols[len(main_ticket)].markdown("### ⚡")
        
        # Draw Bonus Balls
        for i, num in enumerate(bonus_ticket):
            col_idx = len(main_ticket) + 1 + i
            cols[col_idx].metric(label="BONUS", value=num, delta_color="off")

        # --- ANALYSIS (On Main Numbers) ---
        strength, cohesion = engine.calculate_probability(main_ticket)
        patterns = engine.scan_deep_patterns(main_ticket)

        st.markdown("### 📊 Statistical Probability")
        
        # --- YOUR SPECIFIC TITLE ---
        st.info(f"**Based on statistical historical data these numbers have a {strength:+.1f}% chance of appearing (compared to a standard random selection).**")
        
        if cohesion > 0:
            st.success(f"🔗 **Group Connection:** {cohesion:+.1f}% more likely to appear together.")
        else:
            st.warning(f"🔗 **Group Connection:** Weak connection ({cohesion:+.1f}%).")

        st.markdown("### 🕸️ Deep Pattern Scan (Main Numbers)")
        if patterns['sexts']: st.error(f"🚨 IMPOSSIBLE: Full ticket repeat ({patterns['sexts'][0][1]}x)")
        if patterns['quints']: st.warning(f"⚠️ JACKPOT MATCH: 5-number group found ({len(patterns['quints'])}x)")
        
        c1, c2 = st.columns(2)
        with c1:
            if patterns['quads']:
                st.write(f"**💎 Quads Found:** {len(patterns['quads'])}")
                for p, c in patterns['quads']: st.caption(f"{p} ({c}x)")
            else: st.caption("No Quads found.")
        with c2:
            if patterns['triplets']:
                st.write(f"**✅ Triplets Found:** {len(patterns['triplets'])}")
                for p, c in patterns['triplets'][:5]: st.caption(f"{p} ({c}x)")
            else: st.caption("No Triplets found.")
            
else:
    st.error(f"Could not load data. Check '{settings['file']}' exists.")