import streamlit as st
import numpy as np

# =========================
# Definitions: Positions & Playstyles
# =========================

positions = [
    "GK", "CB", "RB", "LB", "RWB", "LWB",
    "CM", "CDM", "CAM", "RM", "LM", "ST", "RW", "LW", "SS"
]

playstyles_by_category = {
    "GK": ["Far Throw", "Footwork", "Cross Claimer", "Rush Out", "Far Reach", "Deflector"],
    "Physical": ["Quick Step", "Relentless", "Long Throw", "Bruiser", "Enforcer"],
    "BallControl": ["Technical", "Rapid", "First Touch", "Trickster", "Press Proven"],
    "Defending": ["Jockey", "Block", "Intercept", "Anticipate", "Slide Tackles", "Aerial Fortress"],
    "Passing": ["Incisive Pass", "Pinged Pass", "Long Ball", "Tiki Taka", "Whipped Pass", "Inventive"],
    "Finishing": ["Finesse Shot", "Chip Shot", "Power Shot", "Dead Ball", "Precision Header", "Acrobatic", "Low Driven", "Gamechanger"]
}

playstyle_pluses_by_category = {
    "GK": ["Far Throw+", "Footwork+", "Cross Claimer+", "Rush Out+", "Far Reach+", "Deflector+"],
    "Physical": ["Quick Step+", "Relentless+", "Long Throw+", "Bruiser+", "Enforcer+"],
    "BallControl": ["Technical+", "Rapid+", "First Touch+", "Trickster+", "Press Proven+"],
    "Defending": ["Jockey+", "Block+", "Intercept+", "Anticipate+", "Slide Tackles+", "Aerial Fortress+"],
    "Passing": ["Incisive Pass+", "Pinged Pass+", "Long Ball+", "Tiki Taka+", "Whipped Pass+", "Inventive+"],
    "Finishing": ["Finesse Shot+", "Chip Shot+", "Power Shot+", "Dead Ball+", "Precision Header+", "Acrobatic+", "Low Driven+", "Gamechanger+"]
}

def prefixed_options(cat_dict):
    opts = []
    for cat, lst in cat_dict.items():
        for item in lst:
            opts.append(f"[{cat}] {item}")
    return opts

playstyle_options = prefixed_options(playstyles_by_category)
playstyle_plus_options = prefixed_options(playstyle_pluses_by_category)

# Flatten lists for logic
playstyles = [ps for lst in playstyles_by_category.values() for ps in lst]
playstyle_pluses = [pp for lst in playstyle_pluses_by_category.values() for pp in lst]

# =========================
# Enhanced Logic: Weights, Interactions, Synergies
# =========================

# Base position weight multipliers (how important styles are for that position)
position_weights = {
    "GK": 1.2,
    "CB": 1.1, "RB": 1.0, "LB": 1.0, "RWB": 0.95, "LWB": 0.95,
    "CM": 1.05, "CDM": 1.1, "CAM": 1.05, "RM": 1.0, "LM": 1.0,
    "ST": 1.2, "RW": 1.1, "LW": 1.1, "SS": 1.15
}

# Position‑context multipliers: mapping (attacker_pos, defender_pos) to a scaling factor
position_context_weights = {
    ("ST", "CB"): 1.2,
    ("RW", "LB"): 1.1,
    ("LW", "RB"): 1.1,
    ("CAM", "CDM"): 1.15,
    # Add more if needed
}

# Interaction: how one playstyle counters another
playstyle_interactions = {
    ("Quick Step", "Acrobatic"): 0.4,
    ("Acrobatic", "Quick Step"): -0.3,
    ("Relentless", "Finesse Shot"): 0.3,
    ("Finesse Shot", "Relentless"): -0.25,
    ("Anticipate", "Tiki Taka"): 0.5,
    ("Tiki Taka", "Anticipate"): -0.4,
    ("Intercept", "Incisive Pass"): 0.5,
    ("Incisive Pass", "Intercept"): -0.4,
    ("Block", "Power Shot"): 0.4,
    ("Power Shot", "Block"): -0.35,
    ("Jockey", "Rapid"): 0.3,
    ("Rapid", "Jockey"): -0.25,
    ("Cross Claimer", "Gamechanger"): 0.5,
    ("Gamechanger", "Cross Claimer"): -0.4,
    ("Footwork", "Precision Header"): 0.3,
    ("Precision Header", "Footwork"): -0.25,
    ("Aerial Fortress", "Finesse Shot"): 0.4,
    ("Finesse Shot", "Aerial Fortress"): -0.35,
    ("Quick Step", "Quick Step"): 0.1,
    # You can expand this list further to cover more pairings
}

# Synergies: combos of playstyle + style (+) that boost performance
playstyle_synergies = {
    ("Rapid", "Quick Step+"): 0.25,
    ("Precision Header", "Aerial Fortress+"): 0.3,
    ("Incisive Pass", "Inventive+"): 0.2,
    ("Tiki Taka", "Whipped Pass+"): 0.2,
    ("Gamechanger", "Power Shot+"): 0.25,
    ("Enforcer", "Bruiser+"): 0.2,
    ("Quick Step", "Quick Step+"): 0.15,
}

# Category synergy: bonus for stacking multiple styles in same category
def category_synergy_bonus(styles):
    counts = {cat: 0 for cat in playstyles_by_category}
    for ps in styles:
        for cat, lst in playstyles_by_category.items():
            if ps in lst:
                counts[cat] += 1
    bonus = 0.0
    for cat, c in counts.items():
        if c > 1:
            bonus += (c - 1) * 0.05  # incremental bonus
    return bonus

# Overstack penalty: too many from one category becomes less efficient
def overstack_penalty(styles):
    counts = {cat: 0 for cat in playstyles_by_category}
    for ps in styles:
        for cat, lst in playstyles_by_category.items():
            if ps in lst:
                counts[cat] += 1
    penalty = 0.0
    for c in counts.values():
        if c > 3:
            penalty -= (c - 3) * 0.03
    return penalty

# Clutch bonus: if lower rated but has style extras
def clutch_bonus(rating_self, rating_opp, plus_count):
    if rating_self < rating_opp:
        diff = rating_opp - rating_self
        return min(0.2, plus_count * 0.05 * (diff / 10))
    return 0.0

# =========================
# Battle Logic Functions
# =========================

def calc_interaction_score(attacker_ps, defender_ps, pos_a, pos_d):
    score = 0.0
    context = position_context_weights.get((pos_a, pos_d), 1.0)
    for a in attacker_ps:
        for d in defender_ps:
            score += playstyle_interactions.get((a, d), 0.0)
    return score * context

def calc_synergy_score(ps_list, ps_plus_list):
    return playstyle_synergies.get((None, None), 0.0) if False else sum(
        playstyle_synergies.get((ps, psp + "+"), 0.0)
        for ps in ps_list
        for psp in ps_plus_list
    )

def final_score(pos_a, ps_a, ps_plus_a, rating_a,
                pos_d, ps_d, ps_plus_d, rating_d):
    weight_a = position_weights.get(pos_a, 1.0)
    weight_d = position_weights.get(pos_d, 1.0)

    interaction = calc_interaction_score(ps_a + ps_plus_a, ps_d + ps_plus_d, pos_a, pos_d)
    synergy = calc_synergy_score(ps_a, ps_plus_a)
    cat_bonus = category_synergy_bonus(ps_a + ps_plus_a)
    penalty = overstack_penalty(ps_a + ps_plus_a)
    rating_diff = rating_a - rating_d
    rating_term = np.tanh(rating_diff / 20)

    raw = weight_a * (interaction + synergy + cat_bonus) + rating_term + penalty - (weight_d * 0)  # defender synergy effect omitted for attacker
    normalized = np.tanh(raw) + 1
    normalized = max(0, min(2, normalized))
    return round(normalized, 2)

def explanation_builder(s1, s2, name1, name2):
    diff = s1 - s2
    if abs(diff) < 0.1:
        return f"{name1} and {name2} are neck and neck — style, rating, and position nearly match."
    elif diff > 0:
        return f"{name1}'s combination of styles, synergies, and rating edge out {name2}'s."
    else:
        return f"{name2}'s combination of styles, synergies, and rating edge out {name1}'s."

def counter_suggestion(winner_ps, winner_ps_plus, winner_rating):
    suggested_rating = min(99, int(winner_rating * 1.1) + 1)
    counters = []
    for (atk, defn), val in playstyle_interactions.items():
        if atk in winner_ps and val < 0:
            counters.append(defn)
    counters = list(set(counters))[:3]
    if not counters:
        counters = ["No clear counter style found. Increase rating or diversify playstyles."]
    return suggested_rating, counters

# =========================
# UI: Streamlit
# =========================

st.set_page_config(page_title="FC26 Playstyle Battle Simulator v2", layout="wide")

# Names input
col0, col1, col2 = st.columns([1, 4, 4])
with col0:
    st.header("Player Names")
    p1_name = st.text_input("Player 1 Name", "Player1")
    p2_name = st.text_input("Player 2 Name", "Player2")

with col1:
    st.header(f"{p1_name} Setup")
    p1_pos = st.selectbox(f"{p1_name} Position", positions, key="p1_pos")
    p1_ps_pref = st.multiselect(f"{p1_name} Playstyles", playstyle_options, key="p1_ps")
    p1_ps = [ps.split("] ")[1] for ps in p1_ps_pref]
    p1_ps_plus_pref = st.multiselect(f"{p1_name} Playstyle (+)", playstyle_plus_options, key="p1_ps_plus")
    p1_ps_plus = [pp.split("] ")[1].replace("+","") for pp in p1_ps_plus_pref]
    p1_rating = st.slider(f"{p1_name} Rating", 50, 99, 85, key="p1_rating")

with col2:
    st.header(f"{p2_name} Setup")
    p2_pos = st.selectbox(f"{p2_name} Position", positions, key="p2_pos")
    p2_ps_pref = st.multiselect(f"{p2_name} Playstyles", playstyle_options, key="p2_ps")
    p2_ps = [ps.split("] ")[1] for ps in p2_ps_pref]
    p2_ps_plus_pref = st.multiselect(f"{p2_name} Playstyle (+)", playstyle_plus_options, key="p2_ps_plus")
    p2_ps_plus = [pp.split("] ")[1].replace("+","") for pp in p2_ps_plus_pref]
    p2_rating = st.slider(f"{p2_name} Rating", 50, 99, 85, key="p2_rating")

st.markdown("---")

if st.button("🔥 Simulate Battle"):
    with st.spinner("Analyzing match..."):
        s1 = final_score(p1_pos, p1_ps, p1_ps_plus, p1_rating, p2_pos, p2_ps, p2_ps_plus, p2_rating)
        s2 = final_score(p2_pos, p2_ps, p2_ps_plus, p2_rating, p1_pos, p1_ps, p1_ps_plus, p1_rating)

    st.subheader("🏆 Battle Results")
    c1, c2 = st.columns([1, 3])
    c1.metric(f"{p1_name} Score", s1)
    c2.progress(min(s1 / 2, 1.0))

    c3, c4 = st.columns([1, 3])
    c3.metric(f"{p2_name} Score", s2)
    c4.progress(min(s2 / 2, 1.0))

    if abs(s1 - s2) < 0.1:
        st.info(f"🤝 It's very close — {p1_name} and {p2_name} are nearly even.")
    elif s1 > s2:
        st.success(f"✅ {p1_name} Wins!")
        suggested, counters = counter_suggestion(p1_ps + p1_ps_plus, p1_ps_plus, p1_rating)
        st.markdown(f"To counter {p1_name}, aim for rating ≥ **{suggested}**, and consider playstyles: {', '.join(counters)}")
    else:
        st.success(f"✅ {p2_name} Wins!")
        suggested, counters = counter_suggestion(p2_ps + p2_ps_plus, p2_ps_plus, p2_rating)
        st.markdown(f"To counter {p2_name}, aim for rating ≥ **{suggested}**, and consider playstyles: {', '.join(counters)}")

    st.markdown("### Explanation")
    st.write(explanation_builder(s1, s2, p1_name, p2_name))

st.markdown("---")
# Footer styled as code comment
#st.markdown(
  #  "<p style='color:gray; font-family: monospace;'># Designed by ChatGPT‑enhanced FC26 Simulator v2 — built for FUT Champs insight</p>",
   # unsafe_allow_html=True
#)