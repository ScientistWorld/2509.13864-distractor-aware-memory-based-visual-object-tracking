# Problem Definition

The task is single-object visual object tracking in video. The tracker receives the first video frame and an initial target mask, then must predict the target mask in every later frame.

The hard cases emphasized by this paper are distractor-heavy sequences where objects with similar appearance enter the scene, overlap the target, or cause identity switches. A successful method should keep following the initialized object, not merely segment the most salient similar object.

The reusable evaluation interface expects each run to write one binary mask per frame plus a small `run.json` manifest. Evaluation code reads those artifacts and compares the masks to ground-truth masks without importing method code.
