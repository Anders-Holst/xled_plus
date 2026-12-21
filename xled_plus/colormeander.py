"""
xled_plus.colormeander
~~~~~~~~~~~~~~~~~

Author: Anders Holst (anders.holst@ri.se), 2021

Performing a random walk through color space

The idea with this module is to produce a sequence of slowly changing colors,
not just cycling through the spectrum in a deterministic and repetitive way,
but through the entire 3D color space, never repeating exactly the same path.

To use it, create a ColorMeander object (no mandatory arguments, but optional
ones described below). By default it starts at full white. By calling 'step'
it moves one step in color space. You can then retrieve the current color
coordinates by 'get()' (for rgb coordinates), 'get_hsl()' (for hsl coordinates),
'get_xyz()' (for the raw x,y,z-coordinates if you want to interpret them as a
color in some other way), or 'get_compl()' which gives the rgb coordinates of
the complementary color (opposite hue but same lightness and saturation).

It can be customized by a number of optional arguments when created:

'style' can be 'sphere' (the default, moves inside spherical color coordinates),
'cylinder' (to move inside cylindrical coordinates) or 'surface' (just moving on
the surface of the color sphere).

'speed' is the length to move inside the color space, should be much less than 1
for best effect, default is 0.01.

'noise' is the level of the random noise to add to the current direction. Should
also be less than 1 for best effect. Default is 0.15.

'start' is the starting point in space. Default is (0,0,1) which corresponds
to white. (0,0,-1) means black. (0,0,0) means mid gray. The initial direction
is random.
"""

from math import asin, acos, atan2, sin, cos, sqrt, pi
import random

from xled_plus.ledcolor import hsl_color


def hyp(*args):
    return sqrt(sum(map(lambda x: x * x, args)))


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _cross(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _unit(v):
    nrm = hyp(*v)
    if nrm < 1e-12:
        return (0.0, 0.0, 0.0)
    return (v[0] / nrm, v[1] / nrm, v[2] / nrm)


def _rodrigues(v, axis, angle):
    """Rotate 3D vector `v` around unit vector `axis` by `angle` radians."""
    if abs(angle) < 1e-12:
        return v
    ca = cos(angle)
    sa = sin(angle)
    uv = _dot(axis, v)
    cx = _cross(axis, v)
    omc = 1.0 - ca
    return (
        v[0] * ca + cx[0] * sa + axis[0] * uv * omc,
        v[1] * ca + cx[1] * sa + axis[1] * uv * omc,
        v[2] * ca + cx[2] * sa + axis[2] * uv * omc,
    )


def _frame(p, v):
    """Build an orthonormal 3D frame (e1, e2, e3) from unit point `p` and tangent `v`."""
    e1 = _unit(p)
    pv = _dot(v, e1)
    t = (v[0] - pv * e1[0], v[1] - pv * e1[1], v[2] - pv * e1[2])
    if hyp(*t) < 1e-9:
        ref = (1.0, 0.0, 0.0) if abs(e1[0]) < 0.9 else (0.0, 1.0, 0.0)
        t = _cross(e1, ref)
    e2 = _unit(t)
    e3 = _cross(e1, e2)
    return (e1, e2, e3)


def _rot_axis_angle_from_frames(f_src, f_dst):
    """
    Return shortest rotation (axis, angle) in SO(3) mapping orthonormal frame
    `f_src` to `f_dst`, i.e. R = F_dst @ F_src^T.
    """
    # Columns of F_src are f_src[0..2], columns of F_dst are f_dst[0..2].
    # R[i][j] = sum_k f_dst[k][i] * f_src[k][j]
    R = [
        [sum(f_dst[k][i] * f_src[k][j] for k in range(3)) for j in range(3)]
        for i in range(3)
    ]
    tr = R[0][0] + R[1][1] + R[2][2]
    cos_t = max(-1.0, min(1.0, (tr - 1.0) * 0.5))
    theta = acos(cos_t)
    if theta < 1e-9:
        return ((0.0, 0.0, 1.0), 0.0)
    if pi - theta < 1e-5:
        # 180-degree rotation: largest column of (R + I) gives the axis
        best = (0.0, 0.0, 1.0)
        best_n = 0.0
        for j in range(3):
            col = (R[0][j] + (1.0 if j == 0 else 0.0),
                   R[1][j] + (1.0 if j == 1 else 0.0),
                   R[2][j] + (1.0 if j == 2 else 0.0))
            n = hyp(*col)
            if n > best_n:
                best_n = n
                best = col
        return (_unit(best), theta)
    axis = (R[2][1] - R[1][2], R[0][2] - R[2][0], R[1][0] - R[0][1])
    return (_unit(axis), theta)


def _rot_axis_angle_between_dirs(v_src, v_dst):
    """Return shortest 3D rotation (axis, angle) aligning `v_src` with `v_dst`."""
    if hyp(*v_src) < 1e-6 or hyp(*v_dst) < 1e-6:
        return ((0.0, 0.0, 1.0), 0.0)
    a = _unit(v_src)
    b = _unit(v_dst)
    c = max(-1.0, min(1.0, _dot(a, b)))
    theta = acos(c)
    w = _cross(a, b)
    if hyp(*w) < 1e-7:
        if c > 0.0:
            return ((0.0, 0.0, 1.0), 0.0)
        ref = (1.0, 0.0, 0.0) if abs(a[0]) < 0.9 else (0.0, 1.0, 0.0)
        return (_unit(_cross(a, ref)), pi)
    return (_unit(w), theta)


class ColorMeander:
    def __init__(
        self,
        style="sphere",
        speed=0.01,
        noise=0.15,
        start=(0.0, 0.0, 1.0),
        loop=False,
    ):
        self.steplen = speed
        self.noiselev = noise
        self.xyz = start
        self.dir = (
            random.random() - 0.5,
            random.random() - 0.5,
            random.random() - 0.5 - start[2],
        )
        self.style = style
        self.loop_pts = None
        self.loop_idx = 0
        if loop:
            self._build_loop(int(loop))

    def normalize(self, vec):
        nrm = hyp(*vec)
        if nrm == 0.0:
            nrm = 1.0
        return tuple(map(lambda v: v / nrm, vec))

    def xyz_to_hsl(self, x, y, z):
        if self.style == "cylinder":
            h = atan2(y, x) / (2 * pi) + 0.5
            s = min(1.0, hyp(x, y))
            l = z
        else:
            z = max(-1.0, min(1.0, z))
            h = atan2(y, x) / (2 * pi) + 0.5
            l = asin(z) * 2.0 / pi
            r = sqrt(x * x + y * y)
            r0 = sqrt(max(0.0, 1.0 - z * z))
            s = min(1.0, r / r0 if r0 > 0.0 else 0.0)
        return (h, s, l)

    def xyz_color(self, x, y, z):
        return hsl_color(*self.xyz_to_hsl(x, y, z))

    def _build_loop(self, nsteps):
        """
        Pre-compute a closed, seamless C1 trajectory of length `nsteps` inside
        the color body:
          - For 'surface': exact SO(3) rotation aligning both position and
            tangent direction from step N to step 0, distributed uniformly.
          - For 'sphere' / 'cylinder': distributed rotation aligning the ending
            direction to the starting direction (preserving saturation/radius)
            followed by a convex Hermite smoothstep overlap over M steps.
        """
        if nsteps < 2:
            self.loop_pts = [self.xyz]
            self.loop_idx = 0
            return

        # Warm up 1 step on 'surface' so pts[0] lies strictly on the unit sphere
        if self.style == "surface":
            self._raw_step()

        nblend = 0 if self.style == "surface" else min(30, max(4, nsteps // 10))
        pts = [self.xyz]
        dirs = [self.dir]
        for _ in range(nsteps + nblend):
            self._raw_step()
            pts.append(self.xyz)
            dirs.append(self.dir)

        if self.style == "surface":
            f0 = _frame(pts[0], dirs[0])
            fn = _frame(pts[nsteps], dirs[nsteps])
            axis, theta = _rot_axis_angle_from_frames(fn, f0)
            self.loop_pts = [
                _unit(_rodrigues(pts[k], axis, (float(k) / nsteps) * theta))
                for k in range(nsteps)
            ]
        else:
            if self.style == "cylinder":
                p0, pn = pts[0], pts[nsteps]
                if hyp(p0[0], p0[1]) > 1e-6 and hyp(pn[0], pn[1]) > 1e-6:
                    a0 = atan2(p0[1], p0[0])
                    an = atan2(pn[1], pn[0])
                    theta = (a0 - an + pi) % (2.0 * pi) - pi
                else:
                    theta = 0.0
                axis = (0.0, 0.0, 1.0)
            else:
                axis, theta = _rot_axis_angle_between_dirs(pts[nsteps], pts[0])

            rpts = [
                _rodrigues(pts[k], axis, (float(k) / nsteps) * theta)
                for k in range(nsteps + nblend)
            ]
            # Convex Hermite smoothstep closure over the nblend overlap steps
            for j in range(nblend):
                u = float(j + 1) / (nblend + 1)
                s = u * u * (3.0 - 2.0 * u)
                pa = rpts[nsteps + j]
                pb = rpts[j]
                rpts[j] = (
                    (1.0 - s) * pa[0] + s * pb[0],
                    (1.0 - s) * pa[1] + s * pb[1],
                    (1.0 - s) * pa[2] + s * pb[2],
                )
            self.loop_pts = rpts[:nsteps]

        self.loop_idx = 0
        self.xyz = self.loop_pts[0]

    def step(self):
        if self.loop_pts is not None:
            self.loop_idx = (self.loop_idx + 1) % len(self.loop_pts)
            self.xyz = self.loop_pts[self.loop_idx]
            return
        self._raw_step()

    def _raw_step(self):
        (nx, ny, nz) = tuple(map(lambda v, d: v + d * self.steplen, self.xyz, self.dir))
        if self.style == "cylinder":
            if abs(nz) > 1.0:
                nz = max(-1.0, min(1.0, nz))
            nrm = hyp(nx, ny)
            if nrm > 1.0:
                nx = nx / nrm
                ny = ny / nrm
                self.dir = self.normalize(
                    (nx - self.xyz[0], ny - self.xyz[1], nz - self.xyz[2])
                )
            ndir = self.normalize(
                tuple(
                    map(
                        lambda v: v
                        + random.random() * 2 * self.noiselev
                        - self.noiselev,
                        self.dir,
                    )
                )
            )
            if abs(nz + ndir[2]) > 1.0:
                sgn = 1 if nz + ndir[2] > 0.0 else -1
                delta = sqrt(1.0 - (sgn - nz) ** 2)
                nrm = hyp(ndir[0], ndir[1])
                ndir = (ndir[0] * delta / nrm, ndir[1] * delta / nrm, sgn - nz)
        elif self.style == "surface":
            nrm = hyp(nx, ny, nz)
            nx = nx / nrm
            ny = ny / nrm
            nz = nz / nrm
            ndir = self.normalize(
                (nx - self.xyz[0], ny - self.xyz[1], nz - self.xyz[2])
            )
            ndir = self.normalize(
                tuple(
                    map(
                        lambda v: v
                        + random.random() * 2 * self.noiselev
                        - self.noiselev,
                        ndir,
                    )
                )
            )
        else:
            nrm = hyp(nx, ny, nz)
            if nrm > 1.0:
                nrm = nrm * nrm  # bounce equally much inside
                nx = nx / nrm
                ny = ny / nrm
                nz = nz / nrm
                self.dir = self.normalize(
                    (nx - self.xyz[0], ny - self.xyz[1], nz - self.xyz[2])
                )
            ndir = self.normalize(
                tuple(
                    map(
                        lambda v: v
                        + random.random() * 2 * self.noiselev
                        - self.noiselev,
                        self.dir,
                    )
                )
            )
        self.xyz = (nx, ny, nz)
        self.dir = ndir

    def get(self):
        return self.xyz_color(*self.xyz)

    def get_compl(self):
        return self.xyz_color(-self.xyz[0], -self.xyz[1], self.xyz[2])

    def get_xyz(self):
        return self.xyz

    def get_hsl(self):
        return self.xyz_to_hsl(*self.xyz)
