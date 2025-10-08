# Baseball Run Expectancy Simulator

A Python project that simulates baseball run outcomes using Markov chain Monte Carlo methods to compare swinging vs bunting strategies.

## Overview

This simulator helps answer the question: "Should the batter swing away or bunt?" by:
- Adjusting league-wide probabilities based on batter xwOBA
- Running thousands of Monte Carlo simulations
- Comparing expected runs and outcome distributions
- Providing data-driven recommendations

## Project Structure

```
baseball-simulator/
├── data/
│   ├── league_swing_probs.csv    # Generated probability data
│   └── league_bunt_probs.csv     # Generated probability data
├── data_extraction.py             # Parse Retrosheet data
├── prob_adjustment.py             # Adjust probabilities by xwOBA
├── state_update.py                # Baseball state transition logic
├── markov_sim.py                  # Monte Carlo simulation engine
├── utils.py                       # Helper functions
├── main.py                        # User-facing program
└── README.md                      # This file
```

## Installation

### Requirements

- Python 3.7+
- pandas

```bash
pip install pandas
```

### Setup

1. Clone or download this project
2. Create a `data/` directory in the project root
3. Run the program - it will generate sample data if needed

## Usage

### Basic Usage

Run the main program:

```bash
python main.py
```

The program will guide you through:
1. **Lineup Entry**: Enter xwOBA for 9 batters (or use sample lineup)
2. **Game State**: Specify outs, base runners, and current batter
3. **Simulation**: Run Monte Carlo simulations (default: 10,000 iterations)
4. **Results**: View top 3 outcomes and strategic recommendation

### Example Session

```
BASEBALL RUN EXPECTANCY SIMULATOR
====================================================

Use sample lineup? (y/n) [y]: y

Using sample lineup:
  Batter 1: 0.350
  Batter 2: 0.340
  ...

Number of outs (0-2): 0
Enter base runners (e.g., '100' for runner on 1st): 100
Current batter in lineup (1-9): 2

Running Simulations...

SWINGING STRATEGY - Top 3 Most Likely Outcomes
============================================
1. 0 runs: 72.45% ███████████████████████████████████
2. 1 run:  15.30% ███████
3. 2 runs: 7.80%  ███

Expected runs: 0.457

BUNTING STRATEGY - Top 3 Most Likely Outcomes
============================================
1. 1 run:  52.10% ██████████████████████████
2. 0 runs: 43.20% █████████████████████
3. 2 runs: 3.50%  █

Expected runs: 0.612

RECOMMENDATION: BUNT
```

## Understanding xwOBA

**xwOBA** (expected weighted on-base average) measures a player's offensive contribution:
- **< 0.300**: Below average
- **0.300-0.320**: Average
- **0.320-0.370**: Above average
- **0.370+**: Elite

Common MLB values:
- Elite hitters: 0.380-0.420
- Good hitters: 0.340-0.380
- Average hitters: 0.310-0.340
- Pitchers (NL): 0.100-0.200

## Data Files

### Input Format

The simulator expects CSV files with these columns:

**league_swing_probs.csv** / **league_bunt_probs.csv**:
- `outs_before`: Number of outs (0-2)
- `bases_before`: Base state as string (e.g., "(True, False, False)")
- `outcome`: Outcome type (single, double, hr, etc.)
- `probability`: Decimal probability (0.0-1.0)
- `count`: Number of observations (optional)

### Using Real Data

To use real Retrosheet/Statcast data:

1. Download play-by-play CSV files
2. Update `data_extraction.py` with file paths
3. Run: `python data_extraction.py`
4. This generates probability files in `data/`

### Sample Data

If no data files exist, the program automatically generates sample probability distributions based on typical MLB outcomes.

## Advanced Usage

### Scripting

Use the `quick_compare` function for batch analysis:

```python
from main import quick_compare
from utils import load_csv

# Load probability data
swing_probs = load_csv("data/league_swing_probs.csv")
bunt_probs = load_csv("data/league_bunt_probs.csv")

# Define lineup and state
lineup = [0.350, 0.340, 0.360, 0.310, 0.330, 0.300, 0.290, 0.280, 0.260]
outs = 0
bases = (True, False, False)  # Runner on first
batter_index = 3

# Run comparison
results = quick_compare(lineup, outs, bases, batter_index, 
                       swing_probs, bunt_probs, n_sims=10000)

print(f"Expected runs (swing): {results['comparison']['swing_ev']:.3f}")
print(f"Expected runs (bunt): {results['comparison']['bunt_ev']:.3f}")
print(f"Recommendation: {results['comparison']['recommendation']}")
```

### Custom Probability Adjustment

Modify `prob_adjustment.py` to customize how probabilities are adjusted:

```python
from prob_adjustment import adjust_probs, WOBA_WEIGHTS

# Adjust for specific batter
custom_probs = adjust_probs(
    base_probs,
    batter_xwoba=0.360,
    ondeck_xwoba=0.340,
    league_woba=0.320,
    woba_weights=WOBA_WEIGHTS
)
```

## Simulation Details

### Outcome Types

**Hitting Outcomes:**
- `single`, `double`, `triple`, `hr`
- `walk`, `hbp`
- `strikeout`, `groundout`, `flyout`
- `error`, `fielders_choice`

**Bunting Outcomes:**
- `bunt_single`: Successful bunt for a hit
- `sac_bunt_success`: Sacrifice bunt (out, runners advance)
- `bunt_out`: Failed bunt (out, runners stay)
- `bunt_error`: Defensive error on bunt

### State Transitions

The simulator models realistic baseball rules:
- Forced runner advancement
- Tagging up on fly balls
- Scoring from third on ground balls
- Sacrifice situations

### Probability Adjustment

Probabilities are adjusted using scaling factors:
```
k = batter_xwOBA / league_xwOBA
```

- Positive outcomes (hits, walks) scaled by `k`
- Negative outcomes (outs) scaled by `2-k`
- Distribution renormalized to sum to 1.0

## Limitations

- Simplified base running (actual advancement varies)
- No pitch count or defensive positioning
- No pinch hitters or substitutions
- Bunt probabilities may have limited sample sizes
- xwOBA adjustments are linear approximations

## Future Enhancements

- [ ] Support for stolen base attempts
- [ ] Pitch count and fatigue modeling
- [ ] Defensive quality adjustments
- [ ] Situational hitting (RISP splits)
- [ ] Win probability calculations
- [ ] GUI interface
- [ ] Real-time Statcast integration

## Contributing

To add features or fix bugs:

1. Modify the appropriate module
2. Test with sample data
3. Update documentation

## License

This project is for educational and analytical purposes.

## Credits

- Probability calculation methodology based on Retrosheet data standards
- xwOBA weights from Baseball Savant / FanGraphs
- Monte Carlo simulation approach inspired by sabermetric research

## Contact

For questions or suggestions, please open an issue on the project repository.

---
