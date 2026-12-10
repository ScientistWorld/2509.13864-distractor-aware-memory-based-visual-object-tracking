# Problem Definition

Single-object visual object tracking by segmentation. A tracker receives the
first frame of a video and a binary mask of the target in that frame, then must
output the target's mask in every later frame, causally (frame t may use frames
0..t only) and without any further supervision.

The hard cases are videos with distractors: other objects that look like the
target (other fish, players, birds, ants, ...), occlusions and target re-entry.
A good tracker keeps following the initialised object instance through these
events instead of drifting to a look-alike, while still segmenting it
accurately.

Data are real 30 fps sequences from the VOT2022 short-term segmentation
benchmark, annotated with a target mask in every frame (a few frames have the
target fully absent). 21 sequences are visible for development
(`data/downloads/vot2022/`, fetched by `scripts/download.sh`); 41 other
sequences from the same benchmark form the hidden test.

Constraints: the tracker may use at most the parameters of the frozen SAM2.1
Hiera-L checkpoint (224.45M tensor elements) and no training or fine-tuning; see
`scoring/CONSTRAINTS.md`.
