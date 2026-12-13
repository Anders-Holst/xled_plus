"""
Gradient between three random meandering colors

"""

from xled_plus.samples.sample_setup import *

class TrippleGradient(Effect):
    def __init__(self, ctr):
        super(TrippleGradient, self).__init__(ctr)
        self.cm1 = ColorMeander("surface")
        self.cm2 = ColorMeander("surface")
        self.cm3 = ColorMeander("surface")
        bounds = ctr.get_layout_bounds()
        tri = 0.75 ** 0.5
        if bounds["dim"] == 3:
            self.vec1 = (0, 0, 1.0 / 1.8)
            self.vec2 = (tri / 1.8, 0, -0.5 / 1.8)
            self.vec3 = (-tri / 1.8, 0, -0.5 / 1.8)
        elif bounds["dim"] == 2:
            self.vec1 = (0, 1.0 / 1.8)
            self.vec2 = (tri / 1.8, -0.5 / 1.8)
            self.vec3 = (-tri / 1.8, -0.5 / 1.8)
        else:
            self.vec1 = (0, )
            self.vec2 = (tri, )
            self.vec3 = (-tri, )
        self.preferred_fps = 2

    def dotp(self, vec1, vec2):
        return sum(map(lambda x1,x2: x1*x2, vec1, vec2))

    def update(self, step):
        self.cm1.step()
        self.cm2.step()
        self.cm3.step()
        self.col1 = self.cm1.get()
        self.col2 = self.cm2.get()
        self.col3 = self.cm3.get()

    def get_color(self, pos):
        p1 = min(1.0, max(0.0, self.dotp(pos, self.vec1) + 1.0/3.0))
        p2 = min(1.0, max(0.0, self.dotp(pos, self.vec2) + 1.0/3.0))
        p3 = min(1.0, max(0.0, self.dotp(pos, self.vec3) + 1.0/3.0))
        return tuple(map(lambda c1, c2, c3: min(255, max(0, int(round(c1 * p1 + c2 * p2 + c3 * p3)))), self.col1, self.col2, self.col3))

    def reset(self, numframes):
        return

    def getnext(self):
        self.update(1)
        return self.ctr.make_layout_pattern(self.get_color, style="centered")

ctr = setup_control()
eff = TrippleGradient(ctr)
oldmode = ctr.get_mode()["mode"]
eff.launch_rt()
print("Started continuous effect - press Return to stop it")
input()
eff.stop_rt()
ctr.set_mode(oldmode)
