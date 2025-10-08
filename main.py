"""
main.py
User-facing program for baseball run expectancy simulation.
Compares swinging vs bunting strategies using Monte Carlo simulation.
"""

import sys
import os
from markov_sim import simulate_half_inning, compare_strategies
from utils import (
    load_csv, print_top_outcomes, print_comparison, format_state,
    validate_lineup, validate_state, get_input_with_default,
    create_sample_lineup, save_results_to_file
)


def get_lineup_from_user():
    """
    Get lineup xwOBA values from user input.
    
    Returns:
        list: 9 xwOBA values
    """
    print("\n" + "="*60)
    print("Enter Lineup (9 batters)")
    print("="*60)
    print("Enter xwOBA for each batter (typical range: 0.250 - 0.400)\n")
    
    lineup = []
    for i in range(9):
        while True:
            try:
                xwoba_input = input(f"Batter {i+1} xwOBA: ").strip()
                xwoba = float(xwoba_input)
                
                if xwoba < 0.100 or xwoba > 0.600:
                    print("  Warning: xwOBA should typically be between 0.250 and 0.400")
                    confirm = input("  Use this value anyway? (y/n): ").strip().lower()
                    if confirm != 'y':
                        continue
                
                lineup.append(xwoba)
                break
            except ValueError:
                print("  Invalid input. Please enter a number.")
    
    return lineup


def get_game_state_from_user():
    """
    Get current game state from user.
    
    Returns:
        tuple: (outs, bases, batter_index)
    """
    print("\n" + "="*60)
    print("Enter Game State")
    print("="*60)
    
    # Get outs
    while True:
        try:
            outs = int(input("Number of outs (0-2): ").strip())
            if 0 <= outs <= 2:
                break
            print("  Outs must be 0, 1, or 2")
        except ValueError:
            print("  Invalid input. Please enter a number.")
    
    # Get base runners
    print("\nBase runners (enter 1 for occupied, 0 for empty):")
    while True:
        try:
            base_input = input("Enter as 3 digits (e.g., '100' for runner on 1st): ").strip()
            
            if len(base_input) != 3 or not base_input.isdigit():
                print("  Please enter exactly 3 digits (0 or 1)")
                continue
            
            first = base_input[0] == '1'
            second = base_input[1] == '1'
            third = base_input[2] == '1'
            bases = (first, second, third)
            
            print(f"  Bases: {format_state(outs, bases)}")
            break
        except Exception as e:
            print(f"  Invalid input: {e}")
    
    # Get current batter
    while True:
        try:
            batter = int(input("\nCurrent batter in lineup (1-9): ").strip())
            if 1 <= batter <= 9:
                batter_index = batter - 1  # Convert to 0-indexed
                break
            print("  Batter must be between 1 and 9")
        except ValueError:
            print("  Invalid input. Please enter a number.")
    
    return outs, bases, batter_index


def load_probability_data():
    """
    Load swing and bunt probability tables from CSV files.
    
    Returns:
        tuple: (swing_probs, bunt_probs) dictionaries
    """
    data_dir = "data"
    swing_file = os.path.join(data_dir, "league_swing_probs.csv")
    bunt_file = os.path.join(data_dir, "league_bunt_probs.csv")
    
    print("\nLoading probability data...")
    
    try:
        swing_probs = load_csv(swing_file)
        print(f"  ✓ Loaded swing probabilities from {swing_file}")
    except FileNotFoundError:
        print(f"  ✗ File not found: {swing_file}")
        print("  Creating sample data...")
        from data_extraction import create_sample_data
        create_sample_data()
        swing_probs = load_csv(swing_file)
    
    try:
        bunt_probs = load_csv(bunt_file)
        print(f"  ✓ Loaded bunt probabilities from {bunt_file}")
    except FileNotFoundError:
        print(f"  ✗ File not found: {bunt_file}")
        return None, None
    
    return swing_probs, bunt_probs


def get_simulation_parameters():
    """
    Get simulation parameters from user.
    
    Returns:
        dict: Simulation parameters
    """
    print("\n" + "="*60)
    print("Simulation Parameters")
    print("="*60)
    
    n_sims = get_input_with_default(
        "Number of simulations per strategy",
        10000,
        int
    )
    
    verbose = input("Show detailed output? (y/n) [n]: ").strip().lower() == 'y'
    
    save_output = input("Save results to file? (y/n) [n]: ").strip().lower() == 'y'
    
    return {
        'n_sims': n_sims,
        'verbose': verbose,
        'save_output': save_output
    }


def main():
    """
    Main program execution.
    """
    print("\n" + "="*60)
    print("⚾ BASEBALL RUN EXPECTANCY SIMULATOR")
    print("="*60)
    print("Compare swinging vs bunting strategies using Monte Carlo simulation")
    print("Based on xwOBA-adjusted Markov chain analysis")
    
    # Step 1: Load probability tables
    swing_probs, bunt_probs = load_probability_data()
    
    if swing_probs is None or bunt_probs is None:
        print("\nError: Could not load probability data.")
        print("Please ensure data files exist in the 'data' directory.")
        sys.exit(1)
    
    # Step 2: Get lineup from user
    lineup = get_lineup_from_user()
    
    # Validate lineup
    is_valid, error_msg = validate_lineup(lineup)
    if not is_valid:
        print(f"\nError: {error_msg}")
        sys.exit(1)
    
    # Step 3: Get game state from user
    outs, bases, batter_index = get_game_state_from_user()
    
    # Validate state
    is_valid, error_msg = validate_state(outs, bases)
    if not is_valid:
        print(f"\nError: {error_msg}")
        sys.exit(1)
    
    # Step 4: Get simulation parameters
    params = get_simulation_parameters()
    
    # Step 5: Display summary
    print("\n" + "="*60)
    print("Simulation Setup")
    print("="*60)
    print(f"Current batter: #{batter_index + 1} (xwOBA: {lineup[batter_index]:.3f})")
    print(f"Game state: {format_state(outs, bases)}")
    print(f"Simulations: {params['n_sims']:,} per strategy")
    
    confirm = input("\nProceed with simulation? (y/n) [y]: ").strip().lower()
    if confirm == 'n':
        print("Simulation cancelled.")
        sys.exit(0)
    
    # Step 6: Run simulations
    print("\n" + "="*60)
    print("Running Simulations...")
    print("="*60)
    
    start_state = (outs, bases, 0)  # 0 runs to start
    
    print("\nSimulating swinging strategy...")
    swing_dist = simulate_half_inning(
        lineup, 
        start_state, 
        batter_index, 
        swing_probs, 
        n_sims=params['n_sims'],
        verbose=params['verbose']
    )
    
    print("\nSimulating bunting strategy...")
    bunt_dist = simulate_half_inning(
        lineup, 
        start_state, 
        batter_index, 
        bunt_probs, 
        n_sims=params['n_sims'],
        verbose=False  # Only show verbose for first sim
    )
    
    # Step 7: Calculate comparison metrics
    comparison = compare_strategies(swing_dist, bunt_dist)
    
    # Step 8: Display results
    print_top_outcomes("Swinging", swing_dist, top_n=4)
    print_top_outcomes("Bunting", bunt_dist, top_n=4)
    print_comparison(swing_dist, bunt_dist, comparison)
    
    # Step 9: Save results if requested
    if params['save_output']:
        results = {
            'state': format_state(outs, bases),
            'batter': batter_index + 1,
            'n_sims': params['n_sims'],
            'swing_dist': swing_dist,
            'bunt_dist': bunt_dist,
            'comparison': comparison,
            'lineup': lineup
        }
        save_results_to_file(results)
    
    # Step 10: Ask if user wants another simulation
    print("\n" + "="*60)
    another = input("Run another simulation? (y/n) [n]: ").strip().lower()
    if another == 'y':
        print("\n" * 2)
        main()
    else:
        print("\nThank you for using Baseball Run Expectancy Simulator!")
        print("="*60)


def quick_compare(lineup, outs, bases, batter_index, swing_probs, bunt_probs, n_sims=10000):
    """
    Quick comparison function for scripting/testing.
    
    Args:
        lineup: List of 9 xwOBA values
        outs: Number of outs (0-2)
        bases: Tuple of booleans (1B, 2B, 3B)
        batter_index: Current batter (0-8)
        swing_probs: Swing probability dictionary
        bunt_probs: Bunt probability dictionary
        n_sims: Number of simulations
    
    Returns:
        dict: Comparison results
    """
    start_state = (outs, bases, 0)
    
    swing_dist = simulate_half_inning(
        lineup, start_state, batter_index, swing_probs, n_sims
    )
    
    bunt_dist = simulate_half_inning(
        lineup, start_state, batter_index, bunt_probs, n_sims
    )
    
    comparison = compare_strategies(swing_dist, bunt_dist)
    
    return {
        'swing_dist': swing_dist,
        'bunt_dist': bunt_dist,
        'comparison': comparison
    }


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nSimulation interrupted by user.")
        print("Exiting...")
        sys.exit(0)
    except Exception as e:
        print(f"\n\nError: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)