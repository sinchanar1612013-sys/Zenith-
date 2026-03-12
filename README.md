# SmartTriage ER Optimizer

## Algorithm Description

SmartTriage uses an event-driven simulation with a weighted priority scoring
heuristic to minimize total ER risk.

## Priority Formula

score = severity² × (1 + severity × wait × 0.15)
        ──────────────────────────────────────────
               (1 + treatment_time × 0.05)

- severity²: makes severity-5 patients ~25x more urgent than severity-1
- wait factor: urgency grows with time spent waiting
- treatment discount: slight preference for shorter treatments

## Doctor_G Load Balancing

1. Specialist busy → Doctor_G helps (1.5x priority bonus)
2. Specialist free + GENERAL patients waiting → Doctor_G defers
3. Specialist free + no GENERAL patients → Doctor_G takes them (0.5x penalty)

## Complexity
- Time: O(N log N)
- Space: O(N)

## Results
- Sample 6 patients: Risk = 17
- Stress 300 patients: Risk = 247,749 (36% better than naive FIFO)

## How to Run

python smarttriage.py patients.csv submission.json