# Overview

This workspace reproduces the core execution path of “Distractor-Aware Memory-Based Visual Object Tracking.” The paper proposes DAM4SAM, a training-free memory update strategy for SAM2/SAM2.1 trackers that improves robustness on distractor-heavy video object tracking benchmarks without increasing model size.

The first runnable benchmark executes the upstream DAM4SAM tracker and a no-DRM ablation on a deterministic distractor sequence, then evaluates mask overlap with method-independent code.
