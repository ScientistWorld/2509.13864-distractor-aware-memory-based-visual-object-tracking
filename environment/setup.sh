#!/bin/bash
# Install Python packages into the container overlay.
#
# This script is run by the system on the login node (which has internet)
# inside the container with a persistent overlay. Changes persist across
# job submissions without rebuilding the container.
#
# Put ALL pip installs here, NOT in container.def.
# Only use container.def for the base Docker image and apt-get packages.
#
# IMPORTANT: Install into the SYSTEM Python, not a virtual environment.
# The overlay may be recreated on container rebuilds — a venv inside
# it will be lost and all subsequent jobs will fail.
# Use: uv pip install --system <packages>
# Do NOT create a venv (python -m venv, virtualenv, etc.).

set -e

if ! command -v uv >/dev/null 2>&1; then
    python -m pip install uv
fi

uv pip install --system \
    hydra-core==1.3.2 \
    iopath==0.1.10 \
    numpy==1.26.4 \
    opencv-python-headless==4.10.0.84 \
    pillow==11.0.0 \
    scipy==1.14.1 \
    tqdm==4.66.6 \
    vot-toolkit==0.7.1 \
    vot-trax==4.0.2
