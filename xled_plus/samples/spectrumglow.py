"""
Spectrumglow

A seamless full-spectrum glowing trajectory using TrajectoryGlowEffect:
mean_hue wraps continuously all the way around the color circle (0.0 -> 1.0)
with no blackening, seamlessly looping back to the beginning.

Run from the shell as:
  python3 -m xled_plus.samples.spectrumglow [ip-address-or-name]
"""

from xled_plus.effects import TrajectoryGlowEffect
from xled_plus.samples.sample_setup_new import setup_control

# Configurable parameters
FPS = 18
DURATION = 60.0
H_AMP = 0.08
L_AMP = 0.8
MEAN_LIGHT = -0.2
MEAN_SAT = 1.0
CYCLES = [3, 6]


class SpectrumGlowEffect(TrajectoryGlowEffect):
    def __init__(
        self,
        ctr,
        duration=DURATION,
        h_amp=H_AMP,
        l_amp=L_AMP,
        mean_light=MEAN_LIGHT,
        mean_sat=MEAN_SAT,
        cycles=None,
        fps=FPS,
        name="SpectrumGlow",
    ):
        if cycles is None:
            cycles = list(CYCLES)
        super().__init__(
            ctr,
            mean_hue=0.0,
            mean_sat=mean_sat,
            mean_light=mean_light,
            h_amp=h_amp,
            l_amp=l_amp,
            cycles=cycles,
            fps=fps,
            name=name,
        )
        self.duration = float(duration)
        self.preferred_frames = int(round(self.duration * self.preferred_fps))

    def update_trajectory(self, t):
        self.mean_hue = (t / self.duration) % 1.0


if __name__ == "__main__":
    ctr = setup_control()
    eff = SpectrumGlowEffect(ctr)
    eff.launch_movie()
