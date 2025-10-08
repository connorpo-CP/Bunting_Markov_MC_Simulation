"""
utils.py
Helper functions for RNG, sampling, pretty printing, and data loading.
"""

import random
import pandas as pd
import os
from typing import Dict, List, Tuple


def set_random_seed(seed=42):
    """
    Set random seed for reproducibility.
    
    Args:
        seed: Integer seed value
    """
    random.seed(seed)


def load_csv(filepath):
    """
    Load CSV file and convert to probability dictionary format.
    
    Args:
        filepath: Path to CSV file with columns:
                  outs_before, bases_before, outcome, probability
    
    Returns:
        dict: Nested dictionary {(outs, bases): {outcome: probability}}
    """
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"File not found: {filepath}")
    
    df = pd.read_csv(filepath)
    probs_dict = {}
    
    for _, row in df.iterrows():
        outs = int(row['outs_before'])
        
        # Parse bases string back to tuple
        bases_str = str(row['bases_before'])
        bases = parse_bases_from_string(bases_str)
        
        outcome = row['outcome']
        probability = float(row['probability'])
        
        state_key = (outs, bases)
        if state_key not in probs_dict:
            probs_dict[state_key] = {}
        
        probs_dict[state_key][outcome] = probability
    
    return probs_dict


def parse_bases_from_string(bases_str):
    """
    Parse bases from various string formats.
    
    Args:
        bases_str: String like "(True, False, True)" or "101"
    
    Returns:
        tuple: (1B, 2B, 3B) as booleans
    """
    # Remove parentheses and common separators
    bases_str = bases_str.replace('(', '').replace(')', '').replace(',', '')
    bases_str = bases_str.replace(' ', '')
    
    if 'True' in bases_str or 'False' in bases_str:
        # Format: "(True, False, True)"
        parts = bases_str.replace('True', '1').replace('False', '0')
        parts = [c for c in parts if c in '01']
        if len(parts) >= 3:
            return (parts[0] == '1', parts[1] == '1', parts[2] == '1')
    
    # Format: "101" or "100"
    if len(bases_str) >= 3 and bases_str[:3].isdigit():
        return (bases_str[0] == '1', bases_str[1] == '1', bases_str[2] == '1')
    
    return (False, False, False)


def print_top_outcomes(strategy, distribution, top_n=4):
    """
    Print the top N most likely outcomes for a strategy.
    
    Args:
        strategy: String name of strategy (e.g., "Swinging", "Bunting")
        distribution: Dictionary of {runs: probability}
        top_n: Number of top outcomes to display
    """
    sorted_outcomes = sorted(distribution.items(), key=lambda x: -x[1])
    
    print(f"\n{'='*60}")
    print(f"{strategy} Strategy - Top {top_n} Most Likely Outcomes")
    print('='*60)
    
    for i, (runs, prob) in enumerate(sorted_outcomes[:top_n], 1):
        bar_length = int(prob * 50)  # Visual bar
        bar = '█' * bar_length
        print(f"{i}. {runs} run{'s' if runs != 1 else ''}: {prob:6.2%} {bar}")


def print_comparison(swing_dist, bunt_dist, comparison):
    """
    Print a detailed comparison between swinging and bunting strategies.
    
    Args:
        swing_dist: Swing distribution
        bunt_dist: Bunt distribution
        comparison: Comparison metrics dictionary
    """
    print(f"\n{'='*60}")
    print("Strategy Comparison")
    print('='*60)
    
    print(f"\nProbability of Scoring:")
    print(f"  Swinging: {comparison['swing_score_prob']:.1%}")
    print(f"  Bunting:  {comparison['bunt_score_prob']:.1%}")
    
    print(f"\nProbability of Big Inning (3+ runs):")
    print(f"  Swinging: {comparison['swing_big_prob']:.1%}")
    print(f"  Bunting:  {comparison['bunt_big_prob']:.1%}")
    
    print('='*60)


def format_bases(bases):
    """
    Format bases tuple for display.
    
    Args:
        bases: Tuple of booleans (1B, 2B, 3B)
    
    Returns:
        str: Formatted string
    """
    first, second, third = bases
    
    if not any(bases):
        return "Bases empty"
    
    occupied = []
    if first:
        occupied.append("1st")
    if second:
        occupied.append("2nd")
    if third:
        occupied.append("3rd")
    
    return ", ".join(occupied)


def format_state(outs, bases):
    """
    Format game state for display.
    
    Args:
        outs: Number of outs
        bases: Tuple of booleans
    
    Returns:
        str: Formatted state string
    """
    return f"{outs} out{'s' if outs != 1 else ''}, {format_bases(bases)}"


def validate_lineup(lineup):
    """
    Validate that lineup has correct format and reasonable values.
    
    Args:
        lineup: List of xwOBA values
    
    Returns:
        tuple: (is_valid, error_message)
    """
    if len(lineup) != 9:
        return False, f"Lineup must have exactly 9 batters (got {len(lineup)})"
    
    for i, xwoba in enumerate(lineup):
        if not isinstance(xwoba, (int, float)):
            return False, f"Batter {i+1} xwOBA must be a number"
        if xwoba < 0.100 or xwoba > 0.600:
            return False, f"Batter {i+1} xwOBA {xwoba:.3f} is out of reasonable range (0.100-0.600)"
    
    return True, ""


def validate_state(outs, bases):
    """
    Validate game state.
    
    Args:
        outs: Number of outs
        bases: Tuple of booleans
    
    Returns:
        tuple: (is_valid, error_message)
    """
    if not isinstance(outs, int) or outs < 0 or outs > 2:
        return False, f"Outs must be 0, 1, or 2 (got {outs})"
    
    if not isinstance(bases, tuple) or len(bases) != 3:
        return False, "Bases must be a tuple of 3 boolean values"
    
    if not all(isinstance(b, bool) for b in bases):
        return False, "All base values must be boolean"
    
    return True, ""


def get_input_with_default(prompt, default, value_type=str):
    """
    Get user input with a default value.
    
    Args:
        prompt: Prompt string to display
        default: Default value if user presses enter
        value_type: Type to convert input to
    
    Returns:
        Converted user input or default
    """
    user_input = input(f"{prompt} [{default}]: ").strip()
    if not user_input:
        return default
    
    try:
        return value_type(user_input)
    except ValueError:
        print(f"Invalid input, using default: {default}")
        return default


def create_sample_lineup():
    """
    Create a sample lineup with typical MLB xwOBA values.
    
    Returns:
        list: 9 xwOBA values
    """
    # Typical lineup: good hitters at top, weaker at bottom
    return [
        0.350,  # 1. Leadoff
        0.340,  # 2. Contact hitter
        0.380,  # 3. Best hitter
        0.370,  # 4. Power hitter
        0.355,  # 5. Run producer
        0.330,  # 6. Above average
        0.310,  # 7. Below average
        0.290,  # 8. Weak hitter
        0.260   # 9. Pitcher (NL) or weak hitter
    ]


def print_distribution_table(distribution, title="Run Distribution"):
    """
    Print a formatted table of the probability distribution.
    
    Args:
        distribution: Dictionary of {runs: probability}
        title: Title for the table
    """
    print(f"\n{title}")
    print("-" * 40)
    print(f"{'Runs':<8} {'Probability':<15} {'Cumulative'}")
    print("-" * 40)
    
    cumulative = 0.0
    for runs in sorted(distribution.keys()):
        prob = distribution[runs]
        cumulative += prob
        bar = '█' * int(prob * 30)
        print(f"{runs:<8} {prob:>6.2%} {bar:<15} {cumulative:>6.2%}")
    
    print("-" * 40)


def save_results_to_file(results, filename="simulation_results.txt"):
    """
    Save simulation results to a text file.
    
    Args:
        results: Dictionary containing simulation results
        filename: Output filename
    """
    with open(filename, 'w') as f:
        f.write("Baseball Run Expectancy Simulation Results\n")
        f.write("=" * 60 + "\n\n")
        
        f.write(f"Game State: {results.get('state', 'N/A')}\n")
        f.write(f"Batter: #{results.get('batter', 'N/A')}\n")
        f.write(f"Simulations: {results.get('n_sims', 'N/A'):,}\n\n")
        
        f.write("Swinging Strategy:\n")
        f.write("-" * 40 + "\n")
        swing_dist = results.get('swing_dist', {})
        for runs in sorted(swing_dist.keys()):
            f.write(f"{runs} runs: {swing_dist[runs]:.2%}\n")
        
        f.write("\nBunting Strategy:\n")
        f.write("-" * 40 + "\n")
        bunt_dist = results.get('bunt_dist', {})
        for runs in sorted(bunt_dist.keys()):
            f.write(f"{runs} runs: {bunt_dist[runs]:.2%}\n")
        
        comparison = results.get('comparison', {})
        f.write(f"\nRecommendation: {comparison.get('recommendation', 'N/A').upper()}\n")
    
    print(f"\nResults saved to {filename}")