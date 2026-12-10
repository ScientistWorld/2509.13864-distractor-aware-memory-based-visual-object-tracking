# Overview

This workspace is a research gym for "Distractor-Aware Memory-Based Visual
Object Tracking" (DAM4SAM). The paper proposes a training-free memory structure
and update rule for SAM2.1 trackers that reduces drift to look-alike objects
and improves re-detection, without changing model size.

The gym runs trackers on real VOT2022 short-term segmentation sequences: 21
visible train sequences and 41 hidden test sequences. The hidden test runs each
registered tracker itself on inputs only `eval/test/` holds, and scores the
masks it writes. The reference is DAM4SAM on SAM2.1 Hiera-L; the paper's
SAM2.1 baseline is registered alongside it.
