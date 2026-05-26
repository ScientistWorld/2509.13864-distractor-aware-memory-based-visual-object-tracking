# Experiments

## synthetic_distractor_tracking

This experiment checks whether a tracker can keep the initialized object identity when a similar-looking distractor moves through the scene. It compares the proposed tracker against a resource-matched ablation and reports overlap-based tracking quality, accuracy, robustness, and parameter count.

The expanded runner averages this comparison over three synthetic scenarios: crossing motion, direct occlusion, and target scale change.
