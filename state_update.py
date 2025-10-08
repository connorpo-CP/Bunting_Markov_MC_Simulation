"""
state_update.py
Encode baseball rules to update game state (outs, bases, runs) given an outcome.
"""


def update_state(outs, bases, runs, outcome):
    """
    Update game state based on outcome.
    
    Args:
        outs: Current number of outs (0-2)
        bases: Tuple of booleans (1B, 2B, 3B)
        runs: Current runs scored this inning
        outcome: String describing the outcome
    
    Returns:
        tuple: (new_outs, new_bases, new_runs)
    """
    # Convert bases to list for easier manipulation
    first, second, third = bases
    new_outs = outs
    new_runs = runs
    
    # Handle each outcome type
    if outcome == 'single':
        # Runners advance 1-2 bases, batter to first
        new_runs += int(third)  # Runner on third scores
        new_runs += int(second)  # Runner on second scores
        new_bases = (True, first, False)  # Batter to first, first to second
    
    elif outcome == 'double':
        # Batter to second, all runners score or advance to third/home
        new_runs += int(third)  # Third scores
        new_runs += int(second)  # Second scores
        new_runs += int(first)  # First scores
        new_bases = (False, True, False)  # Batter to second
    
    elif outcome == 'triple':
        # All runners score, batter to third
        new_runs += int(third) + int(second) + int(first)
        new_bases = (False, False, True)
    
    elif outcome == 'hr':
        # Everyone scores including batter
        new_runs += 1 + int(third) + int(second) + int(first)
        new_bases = (False, False, False)
    
    elif outcome in ['walk', 'hbp', 'error']:
        # Force runners forward if necessary
        if first:
            if second:
                if third:
                    # Bases loaded - everyone moves, run scores
                    new_runs += 1
                    new_bases = (True, True, True)
                else:
                    # 1st and 2nd - both advance
                    new_bases = (True, True, True)
            else:
                # Only 1st - moves to 2nd
                new_bases = (True, True, False)
        else:
            # No force - runners stay
            new_bases = (True, second, third)
    
    elif outcome == 'strikeout':
        new_outs += 1
        new_bases = bases  # Runners stay
    
    elif outcome == 'groundout':
        new_outs += 1
        # Runners may advance
        if third and outs < 2:
            # Runner on third can score on groundout (not with 2 outs already)
            new_runs += 1
            new_bases = (False, first, second)
        else:
            new_bases = bases  # Simplified: runners stay
    
    elif outcome == 'flyout':
        new_outs += 1
        # Tagging up rules
        if third and outs < 2:
            # Runner on third tags and scores
            new_runs += 1
            new_bases = (first, second, False)
        else:
            new_bases = bases  # Runners stay
    
    elif outcome == 'fielders_choice':
        new_outs += 1
        # Lead runner forced out, batter reaches
        if third:
            new_bases = (True, second, False)
        elif second:
            new_bases = (True, False, first)
        elif first:
            new_bases = (True, False, False)
        else:
            new_bases = (False, False, False)
    
    elif outcome == 'bunt_single':
        # Bunt single - similar to regular single but more conservative advancement
        new_runs += int(third)
        new_bases = (True, first or second, False)
    
    elif outcome == 'sac_bunt_success':
        # Sacrifice bunt - batter out, runners advance
        new_outs += 1
        if third:
            new_runs += 1  # Runner scores from third
        new_bases = (False, first or second, second or third)
    
    elif outcome == 'bunt_out':
        # Failed bunt - batter out, runners stay
        new_outs += 1
        new_bases = bases
    
    elif outcome == 'bunt_error':
        # Error on bunt - everyone safe, runners advance
        new_runs += int(third)
        new_bases = (True, first or second, False)
    
    elif outcome == 'other_out':
        new_outs += 1
        new_bases = bases
    
    else:
        # Unknown outcome - treat as generic out
        new_outs += 1
        new_bases = bases
    
    return new_outs, new_bases, new_runs


def bases_to_string(bases):
    """
    Convert bases tuple to readable string.
    
    Args:
        bases: Tuple of booleans (1B, 2B, 3B)
    
    Returns:
        str: Readable representation
    """
    first, second, third = bases
    occupied = []
    if first:
        occupied.append("1st")
    if second:
        occupied.append("2nd")
    if third:
        occupied.append("3rd")
    
    if not occupied:
        return "Bases empty"
    return ", ".join(occupied)


def string_to_bases(base_string):
    """
    Convert string representation to bases tuple.
    
    Args:
        base_string: String like "100", "101", "bases empty", etc.
    
    Returns:
        tuple: (1B, 2B, 3B) as booleans
    """
    base_string = base_string.lower().strip()
    
    # Handle numeric format "100", "101", etc.
    if base_string.replace(" ", "").isdigit():
        digits = base_string.replace(" ", "")
        return (
            digits[0] == '1' if len(digits) > 0 else False,
            digits[1] == '1' if len(digits) > 1 else False,
            digits[2] == '1' if len(digits) > 2 else False
        )
    
    # Handle text format
    first = 'first' in base_string or '1st' in base_string
    second = 'second' in base_string or '2nd' in base_string
    third = 'third' in base_string or '3rd' in base_string
    
    return (first, second, third)


def get_base_out_state_code(outs, bases):
    """
    Get a unique code for a base-out state.
    Used for indexing into probability tables.
    
    Args:
        outs: Number of outs (0-2)
        bases: Tuple of booleans (1B, 2B, 3B)
    
    Returns:
        str: State code like "0_100" (0 outs, runner on first)
    """
    first, second, third = bases
    base_code = f"{int(first)}{int(second)}{int(third)}"
    return f"{outs}_{base_code}"


def parse_state_code(state_code):
    """
    Parse a state code back to outs and bases.
    
    Args:
        state_code: String like "0_100"
    
    Returns:
        tuple: (outs, bases)
    """
    parts = state_code.split('_')
    outs = int(parts[0])
    base_str = parts[1]
    bases = (
        base_str[0] == '1',
        base_str[1] == '1',
        base_str[2] == '1'
    )
    return outs, bases


def count_runners(bases):
    """
    Count number of runners on base.
    
    Args:
        bases: Tuple of booleans
    
    Returns:
        int: Number of runners (0-3)
    """
    return sum(bases)


def is_scoring_position(bases):
    """
    Check if runner is in scoring position (2nd or 3rd).
    
    Args:
        bases: Tuple of booleans
    
    Returns:
        bool: True if runner on 2nd or 3rd
    """
    _, second, third = bases
    return second or third
