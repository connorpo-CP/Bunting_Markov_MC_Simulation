"""
markov_sim.py
Run Monte Carlo simulation of baseball innings using Markov chain approach.
"""

import random
from collections import Counter
from prob_adjustment import adjust_probs, compute_league_woba
from state_update import update_state


def sample_outcome(probs):
    """
    Sample a single outcome from probability distribution using RNG.
    
    Args:
        probs: Dictionary of {outcome: probability}
    
    Returns:
        str: Sampled outcome
    """
    # Create cumulative distribution
    outcomes = list(probs.keys())
    probabilities = list(probs.values())
    
    # Normalize if needed
    total = sum(probabilities)
    if total > 0:
        probabilities = [p / total for p in probabilities]
    
    # Generate random number and find corresponding outcome
    r = random.random()
    cumulative = 0.0
    
    for outcome, prob in zip(outcomes, probabilities):
        cumulative += prob
        if r <= cumulative:
            return outcome
    
    # Fallback (shouldn't reach here if probs are valid)
    return outcomes[-1] if outcomes else 'other_out'


def simulate_half_inning(lineup, start_state, batter_index, probs_dict, 
                          n_sims=10000, verbose=False):
    """
    Simulate a half-inning multiple times using Monte Carlo method.
    
    Args:
        lineup: List of 9 xwOBA values for batters
        start_state: Tuple of (outs, bases, runs)
        batter_index: Index of current batter (0-8)
        probs_dict: Nested dict {(outs, bases): {outcome: probability}}
        n_sims: Number of simulations to run
        verbose: If True, print details of first simulation
    
    Returns:
        dict: {runs: probability} distribution
    """
    outcomes = []
    
    for sim in range(n_sims):
        outs, bases, runs = start_state
        current_batter = batter_index
        
        if verbose and sim == 0:
            print(f"Starting simulation: {outs} outs, bases {bases}, {runs} runs")
        
        iteration = 0
        max_iterations = 100  # Safety limit to prevent infinite loops
        
        while outs < 3 and iteration < max_iterations:
            # Get batter stats
            batter_xwoba = lineup[current_batter]
            ondeck_xwoba = lineup[(current_batter + 1) % 9]
            
            # Get base probabilities for current state
            state_key = (outs, bases)
            if state_key not in probs_dict:
                # Default to empty bases if state not found
                state_key = (outs, (False, False, False))
            
            base_probs = probs_dict.get(state_key, {})
            
            if not base_probs:
                # Emergency fallback - shouldn't happen with proper data
                base_probs = {
                    'single': 0.16, 'double': 0.05, 'hr': 0.03,
                    'walk': 0.09, 'strikeout': 0.23, 'groundout': 0.28,
                    'flyout': 0.15, 'other_out': 0.01
                }
            
            # Adjust probabilities for this batter
            adjusted_probs = adjust_probs(base_probs, batter_xwoba, ondeck_xwoba)
            
            # Sample outcome
            outcome = sample_outcome(adjusted_probs)
            
            if verbose and sim == 0:
                print(f"  Batter {current_batter + 1} (xwOBA {batter_xwoba:.3f}): {outcome}")
            
            # Update state
            outs, bases, runs = update_state(outs, bases, runs, outcome)
            
            if verbose and sim == 0:
                print(f"    New state: {outs} outs, bases {bases}, {runs} runs")
            
            # Move to next batter
            current_batter = (current_batter + 1) % 9
            iteration += 1
        
        outcomes.append(runs)
    
    # Convert to probability distribution
    return summarize_distribution(outcomes)


def summarize_distribution(outcomes):
    """
    Convert list of outcomes to probability distribution.
    
    Args:
        outcomes: List of run totals from simulations
    
    Returns:
        dict: {runs: probability}
    """
    counter = Counter(outcomes)
    total = len(outcomes)
    
    distribution = {}
    for runs, count in counter.items():
        distribution[runs] = count / total
    
    return distribution


def calculate_expected_runs(distribution):
    """
    Calculate expected value of runs from distribution.
    
    Args:
        distribution: Dictionary of {runs: probability}
    
    Returns:
        float: Expected runs
    """
    return sum(runs * prob for runs, prob in distribution.items())


def compare_strategies(swing_dist, bunt_dist):
    """
    Compare two strategy distributions and recommend best choice.
    
    Args:
        swing_dist: Distribution for swinging
        bunt_dist: Distribution for bunting
    
    Returns:
        dict: Comparison metrics
    """
    swing_ev = calculate_expected_runs(swing_dist)
    bunt_ev = calculate_expected_runs(bunt_dist)
    
    # Probability of scoring at least 1 run
    swing_score_prob = sum(prob for runs, prob in swing_dist.items() if runs > 0)
    bunt_score_prob = sum(prob for runs, prob in bunt_dist.items() if runs > 0)
    
    # Probability of big inning (3+ runs)
    swing_big_prob = sum(prob for runs, prob in swing_dist.items() if runs >= 3)
    bunt_big_prob = sum(prob for runs, prob in bunt_dist.items() if runs >= 3)
    
    return {
        'swing_ev': swing_ev,
        'bunt_ev': bunt_ev,
        'ev_difference': swing_ev - bunt_ev,
        'swing_score_prob': swing_score_prob,
        'bunt_score_prob': bunt_score_prob,
        'swing_big_prob': swing_big_prob,
        'bunt_big_prob': bunt_big_prob,
        'recommendation': 'swing' if swing_ev >= bunt_ev else 'bunt'
    }


def simulate_game_scenarios(lineup, scenarios, swing_probs, bunt_probs, n_sims=10000):
    """
    Simulate multiple game scenarios at once.
    
    Args:
        lineup: List of 9 xwOBA values
        scenarios: List of (outs, bases, batter_index) tuples
        swing_probs: Probability dictionary for swinging
        bunt_probs: Probability dictionary for bunting
        n_sims: Number of simulations per scenario
    
    Returns:
        list: Results for each scenario
    """
    results = []
    
    for outs, bases, batter_index in scenarios:
        start_state = (outs, bases, 0)
        
        swing_dist = simulate_half_inning(
            lineup, start_state, batter_index, swing_probs, n_sims
        )
        bunt_dist = simulate_half_inning(
            lineup, start_state, batter_index, bunt_probs, n_sims
        )
        
        comparison = compare_strategies(swing_dist, bunt_dist)
        
        results.append({
            'scenario': (outs, bases),
            'batter': batter_index + 1,
            'swing_dist': swing_dist,
            'bunt_dist': bunt_dist,
            'comparison': comparison
        })
    
    return results


def get_percentile(distribution, percentile):
    """
    Get the run value at a given percentile of the distribution.
    
    Args:
        distribution: Dictionary of {runs: probability}
        percentile: Float between 0 and 1 (e.g., 0.90 for 90th percentile)
    
    Returns:
        int: Run value at that percentile
    """
    sorted_items = sorted(distribution.items())
    cumulative = 0.0
    
    for runs, prob in sorted_items:
        cumulative += prob
        if cumulative >= percentile:
            return runs
    
    return sorted_items[-1][0] if sorted_items else 0


if __name__ == "__main__":
    # Example test simulation
    print("Testing simulation with dummy data...\n")
    
    # Create sample lineup (xwOBA values)
    lineup = [0.320, 0.340, 0.360, 0.310, 0.330, 0.300, 0.290, 0.280, 0.270]
    
    # Sample probability dictionary (simplified)
    sample_probs = {}
    for outs in [0, 1, 2]:
        for bases in [(False, False, False), (True, False, False), 
                      (False, True, False), (True, True, False)]:
            sample_probs[(outs, bases)] = {
                'single': 0.16, 'double': 0.05, 'triple': 0.01,
                'hr': 0.03, 'walk': 0.09, 'strikeout': 0.23,
                'groundout': 0.28, 'flyout': 0.15
            }
    
    # Run simulation
    start_state = (0, (False, False, False), 0)  # No outs, bases empty
    batter_index = 0
    
    distribution = simulate_half_inning(
        lineup, start_state, batter_index, sample_probs, 
        n_sims=1000, verbose=True
    )
    
    print("\n" + "="*50)
    print("Results from 1000 simulations:")
    print("="*50)
    
    for runs in sorted(distribution.keys()):
        prob = distribution[runs]
        print(f"{runs} runs: {prob:.1%}")
    
    print(f"\nExpected runs: {calculate_expected_runs(distribution):.3f}")
    print(f"90th percentile: {get_percentile(distribution, 0.90)} runs")