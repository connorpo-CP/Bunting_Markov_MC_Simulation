"""
prob_adjustment.py
Adjust league-average probabilities to match batter's xwOBA
and account for on-deck batter xwOBA.
"""

# Standard wOBA weights (approximate 2024 values)
WOBA_WEIGHTS = {
    'walk': 0.69,
    'hbp': 0.72,
    'single': 0.88,
    'double': 1.24,
    'triple': 1.56,
    'hr': 2.08,
    'bunt_single': 0.88,
    'bunt_error': 0.88,
    'sac_bunt_success': 0.0,  # Sacrifice doesn't add wOBA
    'strikeout': 0.0,
    'groundout': 0.0,
    'flyout': 0.0,
    'bunt_out': 0.0,
    'fielders_choice': 0.0,
    'other_out': 0.0,
    'error': 0.50,  # Treated as reaching base
}


def compute_league_woba(probs_dict, woba_weights=None):
    """
    Calculate weighted average wOBA from league probabilities.
    
    Args:
        probs_dict: Dictionary of {outcome: probability}
        woba_weights: Dictionary of {outcome: weight}
    
    Returns:
        float: League average wOBA
    """
    if woba_weights is None:
        woba_weights = WOBA_WEIGHTS
    
    league_woba = 0.0
    for outcome, prob in probs_dict.items():
        weight = woba_weights.get(outcome, 0.0)
        league_woba += prob * weight
    
    return league_woba


def adjust_probs(probs, batter_xwoba, ondeck_xwoba=None, 
                 league_woba=0.320, woba_weights=None):
    """
    Adjust league probabilities based on batter's xwOBA.
    
    Strategy:
    1. Calculate scaling factor k = batter_xwoba / league_woba
    2. Scale positive outcomes (hits, walks) by k
    3. Scale negative outcomes (outs) inversely
    4. Renormalize to sum to 1.0
    5. Optionally adjust for on-deck batter quality
    
    Args:
        probs: Dictionary of {outcome: probability}
        batter_xwoba: Current batter's expected wOBA
        ondeck_xwoba: On-deck batter's xwOBA (optional)
        league_woba: League average wOBA for context
        woba_weights: Dictionary of outcome weights
    
    Returns:
        dict: Adjusted probability distribution
    """
    if woba_weights is None:
        woba_weights = WOBA_WEIGHTS
    
    # Calculate actual league wOBA from these probs if not provided
    if league_woba is None:
        league_woba = compute_league_woba(probs, woba_weights)
    
    # Prevent division by zero
    if league_woba == 0:
        league_woba = 0.320
    
    # Calculate scaling factor
    k = batter_xwoba / league_woba
    
    # Clamp k to reasonable bounds (0.5 to 2.0)
    k = max(0.5, min(2.0, k))
    
    adjusted = {}
    positive_outcomes = {'single', 'double', 'triple', 'hr', 'walk', 'hbp',
                        'bunt_single', 'bunt_error', 'error'}
    negative_outcomes = {'strikeout', 'groundout', 'flyout', 'bunt_out',
                        'fielders_choice', 'other_out'}
    
    # Scale outcomes
    for outcome, prob in probs.items():
        if outcome in positive_outcomes:
            # Scale up/down positive outcomes
            adjusted[outcome] = prob * k
        elif outcome in negative_outcomes:
            # Scale inversely for negative outcomes
            adjusted[outcome] = prob * (2 - k)
        else:
            # Keep other outcomes unchanged
            adjusted[outcome] = prob
    
    # Renormalize to ensure probabilities sum to 1.0
    total = sum(adjusted.values())
    if total > 0:
        adjusted = {k: v / total for k, v in adjusted.items()}
    
    # Optional: Adjust walk/single probability based on on-deck batter
    # If on-deck batter is strong, pitchers may be more careful (more walks)
    if ondeck_xwoba is not None and ondeck_xwoba > 0.340:  # Above average
        ondeck_factor = min(1.15, (ondeck_xwoba - 0.300) / 0.100 + 1.0)
        
        if 'walk' in adjusted:
            walk_boost = adjusted['walk'] * (ondeck_factor - 1.0) * 0.3
            adjusted['walk'] += walk_boost
            
            # Reduce strikeout probability proportionally
            if 'strikeout' in adjusted and adjusted['strikeout'] > walk_boost:
                adjusted['strikeout'] -= walk_boost
        
        # Renormalize again
        total = sum(adjusted.values())
        if total > 0:
            adjusted = {k: v / total for k, v in adjusted.items()}
    
    return adjusted


def adjust_probs_for_state(state_probs, batter_xwoba, ondeck_xwoba=None):
    """
    Adjust probabilities for all outcomes in a given base-out state.
    
    Args:
        state_probs: Dictionary of {outcome: probability} for a state
        batter_xwoba: Current batter's xwOBA
        ondeck_xwoba: On-deck batter's xwOBA
    
    Returns:
        dict: Adjusted probabilities
    """
    # Calculate league wOBA for this state
    league_woba = compute_league_woba(state_probs)
    
    # Adjust probabilities
    return adjust_probs(state_probs, batter_xwoba, ondeck_xwoba, league_woba)


def create_adjustment_table(batter_xwoba_range=(0.250, 0.450), step=0.010):
    """
    Create a lookup table of adjustment factors for different xwOBA values.
    Useful for performance optimization.
    
    Args:
        batter_xwoba_range: Tuple of (min, max) xwOBA values
        step: xwOBA increment
    
    Returns:
        dict: {xwoba: scaling_factor}
    """
    league_avg = 0.320
    table = {}
    
    xwoba = batter_xwoba_range[0]
    while xwoba <= batter_xwoba_range[1]:
        k = xwoba / league_avg
        k = max(0.5, min(2.0, k))
        table[round(xwoba, 3)] = k
        xwoba += step
    
    return table


def get_outcome_quality(outcome):
    """
    Return a quality score for an outcome (0-3 scale).
    0 = out, 1 = walk/single, 2 = double, 3 = triple/HR
    
    Useful for analyzing outcome distributions.
    """
    quality_map = {
        'hr': 3,
        'triple': 3,
        'double': 2,
        'single': 1,
        'walk': 1,
        'hbp': 1,
        'error': 1,
        'bunt_single': 1,
        'bunt_error': 1,
        'sac_bunt_success': 0,
        'strikeout': 0,
        'groundout': 0,
        'flyout': 0,
        'bunt_out': 0,
        'fielders_choice': 0,
        'other_out': 0,
    }
    return quality_map.get(outcome, 0)


def validate_probability_distribution(probs, tolerance=0.01):
    """
    Validate that probabilities sum to approximately 1.0.
    
    Args:
        probs: Dictionary of probabilities
        tolerance: Acceptable deviation from 1.0
    
    Returns:
        bool: True if valid, False otherwise
    """
    total = sum(probs.values())
    return abs(total - 1.0) < tolerance


if __name__ == "__main__":
    # Example usage
    example_probs = {
        'single': 0.16,
        'double': 0.05,
        'triple': 0.01,
        'hr': 0.03,
        'walk': 0.09,
        'strikeout': 0.23,
        'groundout': 0.28,
        'flyout': 0.15,
    }
    
    print("Original probabilities:")
    for outcome, prob in example_probs.items():
        print(f"  {outcome}: {prob:.3f}")
    
    league_woba = compute_league_woba(example_probs)
    print(f"\nLeague wOBA: {league_woba:.3f}")
    
    # Test with above-average batter
    batter_xwoba = 0.360
    adjusted = adjust_probs(example_probs, batter_xwoba, league_woba=league_woba)
    
    print(f"\nAdjusted for xwOBA {batter_xwoba} batter:")
    for outcome, prob in adjusted.items():
        print(f"  {outcome}: {prob:.3f}")
    
    print(f"\nAdjusted wOBA: {compute_league_woba(adjusted):.3f}")
    print(f"Valid distribution: {validate_probability_distribution(adjusted)}")