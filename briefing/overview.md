# Overview

This workspace reproduces the core execution path of “Distractor-Aware Memory-Based Visual Object Tracking.” The paper proposes DAM4SAM, a training-free memory update strategy for SAM2/SAM2.1 trackers that improves robustness on distractor-heavy video object tracking benchmarks without increasing model size.

The runnable benchmark executes the upstream DAM4SAM tracker and a no-DRM ablation on deterministic distractor scenarios, then evaluates mask overlap with method-independent code. The packaged result reaches `core_claim_plus` on a scaled three-scenario suite.
