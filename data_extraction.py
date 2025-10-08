"""
data_extraction.py
Parse Retrosheet/Statcast data and compute league-wide probabilities
for swing and bunt outcomes grouped by base-out state.
"""

import pandas as pd
import os
from collections import defaultdict


def parse_retrosheet(filepaths):
    """
    Load multiple CSVs of play-by-play data.
    Retrosheet format with columns: outs_pre, br1_pre, br2_pre, br3_pre, event, bunt, etc.
    """
    all_plays = []
    for filepath in filepaths:
        if os.path.exists(filepath):
            try:
                df = pd.read_csv(filepath)
                print(f"Loaded {filepath} with {len(df)} plays")
                all_plays.append(df)
            except Exception as e:
                print(f"Error loading {filepath}: {e}")
    
    if not all_plays:
        raise FileNotFoundError("No valid Retrosheet files found")
    
    plays_df = pd.concat(all_plays, ignore_index=True)
    
    # Rename outs_pre to outs_before for consistency
    if 'outs_pre' in plays_df.columns:
        plays_df['outs_before'] = plays_df['outs_pre']
    
    return plays_df


def classify_outcome(row):
    """
    Map Retrosheet event columns into outcome categories.
    Uses the binary indicator columns from Retrosheet.
    
    Args:
        row: DataFrame row with Retrosheet columns
    
    Returns:
        outcome_label: String outcome category
    """
    # Check if it's a bunt (bunt column = 1)
    is_bunt = row.get('bunt', 0) == 1
    
    if is_bunt:
        if row.get('single', 0) == 1:
            return 'bunt_single'
        elif row.get('sh', 0) == 1:  # Sacrifice hit
            return 'sac_bunt_success'
        elif any(row.get(f'e{i}', 0) == 1 for i in range(1, 10)):
            return 'bunt_error'
        else:
            return 'bunt_out'
    
    # Regular outcomes
    if row.get('single', 0) == 1:
        return 'single'
    elif row.get('double', 0) == 1:
        return 'double'
    elif row.get('triple', 0) == 1:
        return 'triple'
    elif row.get('hr', 0) == 1:
        return 'hr'
    elif row.get('walk', 0) == 1 or row.get('iw', 0) == 1:  # Walk or intentional walk
        return 'walk'
    elif row.get('hbp', 0) == 1:
        return 'hbp'
    elif row.get('k', 0) == 1:
        return 'strikeout'
    elif row.get('ground', 0) == 1:
        return 'groundout'
    elif row.get('fly', 0) == 1:
        return 'flyout'
    elif any(row.get(f'e{i}', 0) == 1 for i in range(1, 10)):  # Any error
        return 'error'
    elif row.get('oth', 0) == 1:
        return 'other_out'
    else:
        return 'other_out'


def encode_base_state(row):
    """
    Convert runner columns to tuple of booleans (1B, 2B, 3B).
    Uses br1_pre, br2_pre, br3_pre columns from Retrosheet.
    Empty string means no runner.
    """
    first = pd.notna(row.get('br1_pre')) and str(row.get('br1_pre')).strip() != ''
    second = pd.notna(row.get('br2_pre')) and str(row.get('br2_pre')).strip() != ''
    third = pd.notna(row.get('br3_pre')) and str(row.get('br3_pre')).strip() != ''
    
    return (first, second, third)


def compute_probabilities(plays_df):
    """
    Group plays by (outs_before, runners_before, is_bunt)
    Count outcomes and convert to probabilities.
    """
    # Add outcome classification using row data
    plays_df['outcome'] = plays_df.apply(classify_outcome, axis=1)
    
    # Add base state encoding
    plays_df['base_state'] = plays_df.apply(encode_base_state, axis=1)
    
    # Determine if bunt
    plays_df['is_bunt'] = plays_df.get('bunt', 0) == 1
    
    # Separate swing and bunt plays
    swing_plays = plays_df[~plays_df['is_bunt']].copy()
    bunt_plays = plays_df[plays_df['is_bunt']].copy()
    
    print(f"\nTotal plays: {len(plays_df)}")
    print(f"Swing plays: {len(swing_plays)}")
    print(f"Bunt plays: {len(bunt_plays)}")
    
    # Calculate probabilities for swings
    swing_probs = []
    for (outs, bases), group in swing_plays.groupby(['outs_before', 'base_state']):
        outcome_counts = group['outcome'].value_counts()
        total = len(group)
        for outcome, count in outcome_counts.items():
            swing_probs.append({
                'outs_before': outs,
                'bases_before': str(bases),
                'outcome': outcome,
                'probability': count / total,
                'count': count
            })
    
    # Calculate probabilities for bunts
    bunt_probs = []
    for (outs, bases), group in bunt_plays.groupby(['outs_before', 'base_state']):
        outcome_counts = group['outcome'].value_counts()
        total = len(group)
        for outcome, count in outcome_counts.items():
            bunt_probs.append({
                'outs_before': outs,
                'bases_before': str(bases),
                'outcome': outcome,
                'probability': count / total,
                'count': count
            })
    
    swing_probs_df = pd.DataFrame(swing_probs)
    bunt_probs_df = pd.DataFrame(bunt_probs)
    
    return swing_probs_df, bunt_probs_df


def save_probabilities(swing_probs, bunt_probs, outdir="data/"):
    """
    Save probability dataframes to CSV files.
    """
    os.makedirs(outdir, exist_ok=True)
    
    swing_path = os.path.join(outdir, "league_swing_probs.csv")
    bunt_path = os.path.join(outdir, "league_bunt_probs.csv")
    
    swing_probs.to_csv(swing_path, index=False)
    bunt_probs.to_csv(bunt_path, index=False)
    
    print(f"Saved swing probabilities to {swing_path}")
    print(f"Saved bunt probabilities to {bunt_path}")


def main():
    """
    Example usage for data extraction.
    """
    # Example: process Retrosheet files
    filepaths = [
        "2024plays.csv"
    ]
    
    try:
        plays_df = parse_retrosheet(filepaths)
        swing_probs, bunt_probs = compute_probabilities(plays_df)
        save_probabilities(swing_probs, bunt_probs)
        
        print(f"\nProcessed {len(plays_df)} plays")
        print(f"Swing outcomes: {len(swing_probs)} state-outcome combinations")
        print(f"Bunt outcomes: {len(bunt_probs)} state-outcome combinations")
    except FileNotFoundError as e:
        print(f"Error: {e}")
        print("Creating sample probability files for demonstration...")
        create_sample_data()


def create_sample_data():
    """
    Create sample probability data for testing when real data unavailable.
    """
    # Sample swing probabilities
    swing_data = []
    bunt_data = []
    
    for outs in [0, 1, 2]:
        for bases in ['(False, False, False)', '(True, False, False)', 
                      '(False, True, False)', '(True, True, False)']:
            # Swing outcomes
            swing_data.extend([
                {'outs_before': outs, 'bases_before': bases, 
                 'outcome': 'single', 'probability': 0.16, 'count': 160},
                {'outs_before': outs, 'bases_before': bases,
                 'outcome': 'double', 'probability': 0.05, 'count': 50},
                {'outs_before': outs, 'bases_before': bases,
                 'outcome': 'triple', 'probability': 0.01, 'count': 10},
                {'outs_before': outs, 'bases_before': bases,
                 'outcome': 'hr', 'probability': 0.03, 'count': 30},
                {'outs_before': outs, 'bases_before': bases,
                 'outcome': 'walk', 'probability': 0.09, 'count': 90},
                {'outs_before': outs, 'bases_before': bases,
                 'outcome': 'strikeout', 'probability': 0.23, 'count': 230},
                {'outs_before': outs, 'bases_before': bases,
                 'outcome': 'groundout', 'probability': 0.28, 'count': 280},
                {'outs_before': outs, 'bases_before': bases,
                 'outcome': 'flyout', 'probability': 0.15, 'count': 150},
            ])
            
            # Bunt outcomes
            bunt_data.extend([
                {'outs_before': outs, 'bases_before': bases,
                 'outcome': 'bunt_single', 'probability': 0.20, 'count': 20},
                {'outs_before': outs, 'bases_before': bases,
                 'outcome': 'sac_bunt_success', 'probability': 0.50, 'count': 50},
                {'outs_before': outs, 'bases_before': bases,
                 'outcome': 'bunt_out', 'probability': 0.28, 'count': 28},
                {'outs_before': outs, 'bases_before': bases,
                 'outcome': 'bunt_error', 'probability': 0.02, 'count': 2},
            ])
    
    swing_df = pd.DataFrame(swing_data)
    bunt_df = pd.DataFrame(bunt_data)
    
    save_probabilities(swing_df, bunt_df)


if __name__ == "__main__":
    main()