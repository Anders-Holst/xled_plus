"""
Random walk in colorspace with random gradient direction (movie version)

Non-RT uploadable counterpart to colormeander_gradient_RT.py.
Generates a very long, slowly meandering color gradient movie and uploads it
to the LEDs. Because ColorMeander closes its 3D trajectory seamlessly, both
the color gradient and its angle wrap around smoothly with no jump.

Run from the shell as:
  python3 -m xled_plus.samples.colormeander_gradient [ip-address-or-name]
"""

from xled_plus.sequence import MeanderingSequence
from xled_plus.samples.sample_setup import setup_control

# Configurable parameters (default: 2000 frames @ 0.2 fps ~= 2.8 hours)
FPS = 0.25
FRAMES = 1800
STEP_ITER = 5
ASPECT = 1.0  # How many times wider than high is the led installation?


if __name__ == "__main__":
    ctr = setup_control()
    ctr.adjust_layout_aspect(ASPECT)
    eff = MeanderingSequence(
        ctr,
        fps=FPS,
        frames=FRAMES,
        step_iter=STEP_ITER,
    )
    eff.launch_movie()
