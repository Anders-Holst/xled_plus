"""
Rainbowglow

A 90-second blue-to-red glowing trajectory using TrajectoryGlowEffect:
  -  0- 5s: Fade in from black to blue
  -  5-20s: Hold blue (h = 0.0)
  - 20-70s: Slide linearly from blue (h = 0.0) to red (h = 0.62)
  - 70-85s: Hold red (h = 0.62)
  - 85-90s: Fade out from red to black

Run from the shell as:
  python3 -m xled_plus.samples.rainbowglow [ip-address-or-name]
"""

from xled_plus.effects import TrajectoryGlowEffect
from xled_plus.samples.sample_setup_new import setup_control

# Configurable parameters
FPS = 18
FADE_IN = 5.0
HOLD_BLUE = 15.0
SLIDE_TIME = 50.0
HOLD_RED = 15.0
FADE_OUT = 5.0
HUE_START = 0.0
HUE_END = 0.62
MEAN_LIGHT = 0.0
MEAN_SAT = 1.0
H_AMP = 0.06
L_AMP = 0.7
CYCLES = [3, 6]


class RainbowGlowEffect(TrajectoryGlowEffect):
    def __init__(
        self,
        ctr,
        h_amp=H_AMP,
        l_amp=L_AMP,
        mean_light=MEAN_LIGHT,
        mean_sat=MEAN_SAT,
        cycles=None,
        fps=FPS,
        name="RainbowGlow",
    ):
        if cycles is None:
            cycles = list(CYCLES)
        super().__init__(
            ctr,
            mean_hue=HUE_START,
            mean_sat=mean_sat,
            mean_light=-1.0,
            h_amp=0.0,
            l_amp=0.0,
            cycles=cycles,
            fps=fps,
            name=name,
        )
        self.base_h_amp = h_amp
        self.base_l_amp = l_amp
        self.base_light = mean_light
        self.duration = FADE_IN + HOLD_BLUE + SLIDE_TIME + HOLD_RED + FADE_OUT
        self.preferred_frames = int(round(self.duration * self.preferred_fps))

    def update_trajectory(self, t):
        t1 = FADE_IN
        t2 = t1 + HOLD_BLUE
        t3 = t2 + SLIDE_TIME
        t4 = t3 + HOLD_RED
        t_end = t4 + max(0.1, FADE_OUT - 0.7)

        if t < t1:
            k = t / t1
            self.mean_hue = HUE_START
            self.mean_light = -1.0 + k * (self.base_light + 1.0)
            self.h_amp = self.base_h_amp * k
            self.l_amp = self.base_l_amp * k
        elif t <= t2:
            self.mean_hue = HUE_START
            self.mean_light = self.base_light
            self.h_amp = self.base_h_amp
            self.l_amp = self.base_l_amp
        elif t <= t3:
            p = (t - t2) / SLIDE_TIME
            self.mean_hue = HUE_START + (HUE_END - HUE_START) * p
            self.mean_light = self.base_light
            self.h_amp = self.base_h_amp
            self.l_amp = self.base_l_amp
        elif t <= t4:
            self.mean_hue = HUE_END
            self.mean_light = self.base_light
            self.h_amp = self.base_h_amp
            self.l_amp = self.base_l_amp
        elif t < t_end:
            k = (t_end - t) / (t_end - t4)
            self.mean_hue = HUE_END
            self.mean_light = -1.0 + k * (self.base_light + 1.0)
            self.h_amp = self.base_h_amp * k
            self.l_amp = self.base_l_amp * k
        else:
            self.mean_light = -1.0
            self.h_amp = 0.0
            self.l_amp = 0.0


if __name__ == "__main__":
    ctr = setup_control()
    eff = RainbowGlowEffect(ctr)
    eff.launch_movie()
