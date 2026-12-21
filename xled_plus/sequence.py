"""
xled_plus.sequence
~~~~~~~~~~~~~~~~~~

Author: Anders Holst (anders.holst@ri.se), 2021

This module contains some classes for creating spatio-temporal cyclic color
sequences. That is, bands or gradients of colors moving across the leds in
some direction at some speed.

It assumes that a 2D or 3D layout is set on the leds, and that any adjustment
to the aspect ratio has been made with HighControlInterface.adjust_layout_aspect
to make the angles come out right. In the 2D case the 'angle' parameter below
is just a single angle, in degreed counted clockwise from the top. In the 3D
case, 'angle' is a tuple (theta, phi), where theta is the polar angle, and phi
the azimuthal angle.
"""


from xled_plus.effect_base import Effect
from xled_plus.colormeander import ColorMeander
from xled_plus.pattern import blendcolors, dimcolor
from xled_plus.ledcolor import hsl_color
import math as m


class Sequence(Effect):
    def __init__(self, ctr, seqfunc, speed, folds, angle=False, name=""):
        super(Sequence, self).__init__(ctr, name)
        self.seqfunc = seqfunc
        if not ctr.layout_bounds:
            ctr.fetch_layout()
        self.dim = ctr.layout_bounds["dim"]
        if self.dim > 1:
            theta = (
                (angle[0] if isinstance(angle, tuple) else angle or 0.0) * m.pi / 180.0
            )
            phi = (angle[1] if isinstance(angle, tuple) else 0.0) * m.pi / 180.0
            dy = m.cos(theta) * folds / 2.0
            dxz = m.sin(theta) * folds / 2.0
            if self.dim == 3:
                self.vect = (dxz * m.cos(phi), dy, dxz * m.sin(phi))
            else:
                self.vect = (dxz, dy)
        else:
            self.vect = (folds / 2.0,)
        self.speed = speed
        self.currpos = 0.0
        self.init_fps(self.preferred_fps)

    def init_fps(self, fps):
        self.preferred_fps = fps
        if self.speed % fps == 0:
            self.preferred_frames = 1
        else:
            cyclen = 1.0 / abs((self.speed / fps + 0.5) % 1.0 - 0.5)
            self.preferred_frames = int(round(cyclen))

    def set_vector(self, vec):
        assert len(vec) == self.dim
        self.vect = vec

    def dot(self, v1, v2):
        return sum(map(lambda x1, x2: x1 * x2, v1, v2))

    def reset(self, numframes):
        self.currpos = 0.0

    def update(self, step):
        self.currpos += self.speed * step

    def getnext(self):
        self.update(1.0 / self.preferred_fps)
        return self.ctr.make_layout_pattern(
            lambda pos: self.seqfunc((self.dot(self.vect, pos) + self.currpos) % 1.0),
            style="centered",
        )


class ColorSequence(Sequence):
    def __init__(self, ctr, cols, lens=False, speed=1.0, folds=1.0, angle=False, name="ColorSequence"):
        super(ColorSequence, self).__init__(ctr, self.getcolor, speed, folds, angle, name=name)
        if lens is False:
            self.lims = [(i + 1) / len(cols) for i in range(len(cols))]
        else:
            self.lims = []
            acc = 0.0
            tot = float(sum(lens))
            for i in range(len(cols)):
                acc += lens[i] / tot
                self.lims.append(acc)
        self.cols = [c for c in cols]

    def lookup(self, x, lims):
        for i in range(len(lims)):
            if x < lims[i]:
                return i
        return False

    def getcolor(self, x):
        return self.cols[self.lookup(x, self.lims)]


class GradientSequence(Sequence):
    def __init__(self, ctr, cols, lens=False, speed=1.0, folds=1.0, angle=0, name="GradientSequence"):
        super(GradientSequence, self).__init__(ctr, self.getcolor, speed, folds, angle, name=name)
        if lens is False:
            self.lims = [float(i) / len(cols) for i in range(len(cols) + 1)]
        else:
            self.lims = [0.0]
            acc = 0.0
            tot = float(sum(lens))
            for i in range(len(cols)):
                acc += lens[i] / tot
                self.lims.append(acc)
        self.lens = lens
        self.cols = [c for c in cols]
        self.cols.append(cols[0])

    def lookup(self, x, lims):
        for i in range(len(lims)):
            if x < lims[i]:
                return i
        return False

    def getcolor(self, x):
        ind = self.lookup(x, self.lims)
        return blendcolors(
            self.cols[ind - 1],
            self.cols[ind],
            (x - self.lims[ind - 1]) / (self.lims[ind] - self.lims[ind - 1]),
        )


class HorizontalBandsCP(ColorSequence):
    def __init__(self, ctr, cols, name="HorizontalBands"):
        colsrgb = list(map(lambda hsl: hsl_color(*hsl), cols))
        folds = 1.4/(len(cols)**0.5)
        speed = 1.0/(10*len(cols)**0.5)
        super(HorizontalBandsCP, self).__init__(
            ctr, colsrgb, speed=speed, folds=folds, angle=0, name=name
        )


class HorizontalWavesCP(GradientSequence):
    def __init__(self, ctr, cols, name="HorizontalWaves"):
        colsrgb = list(map(lambda hsl: hsl_color(*hsl), cols))
        folds = 0.7/(len(cols)**0.5)
        speed = 1.0/(10*len(cols)**0.5)
        super(HorizontalWavesCP, self).__init__(
            ctr, colsrgb, speed=speed, folds=folds, angle=0, name=name
        )


class TimeSequenceCP(GradientSequence):
    def __init__(self, ctr, cols, name="TimeSequence"):
        colsrgb = list(map(lambda hsl: hsl_color(*hsl), cols))
        speed = 1.0/(14*len(cols)**0.5)
        super(TimeSequenceCP, self).__init__(
            ctr, colsrgb, speed=speed, folds=0.0, angle=0, name=name
        )


class SpectrumSequence(Sequence):
    def __init__(self, ctr, lightness=0.0, angle=False, name="SpectrumSequence"):
        super(SpectrumSequence, self).__init__(ctr, self.getcolor, 0.2, 1.0, angle, name=name)
        self.lightness = lightness

    def getcolor(self, x):
        return hsl_color(x, 1.0, self.lightness)


class RotatingAngleSequence(Sequence):
    def initialize(self, torque):
        deltaang = m.pi / 180.0 * torque / self.preferred_fps
        self.sa = m.sin(deltaang)
        self.ca = m.cos(deltaang)
        if self.dim == 1:
            self.ivect = (self.vect[0], 0.0)

    def update(self, step):
        if self.dim == 3:
            self.vect = (
                self.vect[0] * self.ca + self.vect[2] * self.sa,
                self.vect[1],
                self.vect[2] * self.ca - self.vect[0] * self.sa,
            )
        elif self.dim == 2:
            self.vect = (
                self.vect[0] * self.ca + self.vect[1] * self.sa,
                self.vect[1] * self.ca - self.vect[0] * self.sa,
            )
        else:
            self.ivect = (
                self.ivect[0] * self.ca + self.ivect[1] * self.sa,
                self.ivect[1] * self.ca - self.ivect[0] * self.sa,
            )
            self.vect = (self.ivect[0], )
        self.currpos += self.speed * step


class RotatingAngleColorSequence(ColorSequence, RotatingAngleSequence):
    def __init__(self, ctr, cols, lens=False, speed=1.0, folds=1.0, angle=False, torque=False, name="RotatingAngleColorSequence"):
        super(RotatingAngleColorSequence, self).__init__(ctr, cols, speed=speed, folds=folds, angle=angle, name=name)
        self.initialize(torque)


class RotatingAngleGradientSequence(GradientSequence, RotatingAngleSequence):
    def __init__(self, ctr, cols, lens=False, speed=1.0, folds=1.0, angle=False, torque=False, name="RotatingAngleGradientSequence"):
        super(RotatingAngleGradientSequence, self).__init__(ctr, cols, speed=speed, folds=folds, angle=angle, name=name)
        self.initialize(torque)


class VaryingAngleSequence(Sequence):
    def initialize(self, maxfold):
        self.maxfold = maxfold
        if self.dim == 3:
            self.mangle = ColorMeander("sphere")
        else:
            self.mangle = ColorMeander("cylinder")

    def update(self, step):
        self.mangle.step()
        (x, y, z) = self.mangle.get_xyz()
        if self.dim == 3:
            self.vect = (
                x * self.maxfold / 2.0,
                y * self.maxfold / 2.0,
                z * self.maxfold / 2.0,
            )
        elif self.dim == 2:
            self.vect = (x * self.maxfold / 2.0, y * self.maxfold / 2.0)
        else:
            self.vect = (z * self.maxfold / 2.0,)
        self.currpos += self.speed * step


class VaryingAngleColorSequence(ColorSequence, VaryingAngleSequence):
    def __init__(self, ctr, cols, lens=False, speed=1.0, folds=3.0, name="VaryingAngleColorSequence"):
        super(VaryingAngleColorSequence, self).__init__(ctr, cols, speed, folds, name=name)
        self.initialize(folds)


class VaryingAngleGradientSequence(GradientSequence, VaryingAngleSequence):
    def __init__(self, ctr, cols, lens=False, speed=1.0, folds=3.0, name="VaryingAngleGradientSequence"):
        super(VaryingAngleGradientSequence, self).__init__(ctr, cols, speed, folds, name=name)
        self.initialize(folds)


class MeanderingSequence(VaryingAngleSequence):
    def __init__(
        self,
        ctr,
        fixangle=False,
        fps=2,
        frames=800,
        start=(0.0, 0.0, 0.0),
        veclen=200,
        step_iter=1,
        name="MeanderingSequence",
    ):
        super(MeanderingSequence, self).__init__(ctr, self.getcolor, 0.0, 1.0, fixangle, name=name)
        self.fixangle = fixangle
        self.initialize(1.0)
        self.base_mangle_steplen = self.mangle.steplen
        self.base_mangle_noiselev = self.mangle.noiselev
        self.start = start
        self.veclen = veclen
        self.cm = ColorMeander("sphere", start=self.start)
        self.colvec = [self.cm.get()] * self.veclen
        self.iter = step_iter
        self.init_fps(fps)
        self.preferred_frames = frames

    def reset(self, numframes):
        self.currpos = 0.5
        loop_cm = numframes * self.iter if numframes else False
        self.cm = ColorMeander("sphere", start=self.start, loop=loop_cm)
        if numframes and self.cm.loop_pts is not None:
            # Pre-fill colvec from the end of the closed loop so frame N == frame 0
            npts = len(self.cm.loop_pts)
            self.colvec = [
                self.cm.xyz_color(*self.cm.loop_pts[(npts - k) % npts])
                for k in range(self.veclen)
            ]
        else:
            self.colvec = [self.cm.get()] * self.veclen
            for _ in range(self.veclen):
                self.cm.step()
                self.colvec = [self.cm.get()] + self.colvec[:-1]
        # Scale angle walk cleanly relative to 2 fps without compounding across resets
        scale = 2.0 / self.preferred_fps if self.preferred_fps > 0 else 1.0
        mangle_style = "sphere" if self.dim == 3 else "cylinder"
        self.mangle = ColorMeander(
            mangle_style,
            speed=self.base_mangle_steplen * scale,
            noise=self.base_mangle_noiselev * (scale ** 0.5),
            loop=numframes if numframes else False,
        )

    def update(self, step):
        if self.fixangle is False:
            super(MeanderingSequence, self).update(step)
        for i in range(self.iter):
            self.cm.step()
            self.colvec = [self.cm.get()] + self.colvec[:-1]

    def getcolor(self, x):
        ind = int(x * len(self.colvec) - 0.5)
        return self.colvec[min(max(0, ind), len(self.colvec)-1)]


class MeanderingTandemSequence(VaryingAngleSequence):
    def __init__(
        self,
        ctr,
        gap=False,
        fixangle=False,
        fps=2,
        frames=800,
        name="MeanderingTandemSequence",
    ):
        super(MeanderingTandemSequence, self).__init__(ctr, self.getcolor, 0.0, 1.0, fixangle, name=name)
        self.initialize(1.0)
        self.base_mangle_steplen = self.mangle.steplen
        self.base_mangle_noiselev = self.mangle.noiselev
        self.gap = gap
        self.fixangle = fixangle
        self.cm = ColorMeander("sphere")
        self.base_cm_steplen = self.cm.steplen
        self.base_cm_noiselev = self.cm.noiselev
        self.init_fps(fps)
        self.preferred_frames = frames

    def reset(self, numframes):
        self.currpos = 0.5
        scale = 2.0 / self.preferred_fps if self.preferred_fps > 0 else 1.0
        self.cm = ColorMeander(
            "sphere",
            speed=self.base_cm_steplen * scale,
            noise=self.base_cm_noiselev * (scale ** 0.5),
            loop=numframes if numframes else False,
        )
        mangle_style = "sphere" if self.dim == 3 else "cylinder"
        self.mangle = ColorMeander(
            mangle_style,
            speed=self.base_mangle_steplen * scale,
            noise=self.base_mangle_noiselev * (scale ** 0.5),
            loop=numframes if numframes else False,
        )

    def update(self, step):
        if self.fixangle is False:
            super(MeanderingTandemSequence, self).update(step)
        self.cm.step()
        (h, s, l) = self.cm.get_hsl()
        self.hsl1 = (h, s, l)
        self.hsl2 = ((h + 0.5) % 1.0, s, l)

    def getcolor(self, x):
        hsl = self.hsl1 if x < 0.5 else self.hsl2
        fact = min(1.0, abs(2*x - 1.0) / abs(self.gap)) if self.gap else 1.0
        if self.gap >= 0.0:
            return hsl_color(hsl[0], hsl[1]*fact, hsl[2])
        else:
            return hsl_color(hsl[0], hsl[1], hsl[2]) if fact == 1.0 else (0,0,0)

