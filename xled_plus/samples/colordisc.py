"""
Color disc

Slice through the color body: spectrum around the perimeter and less
saturated towards the middle.
"""

from xled_plus.samples.sample_setup import *

def func(pos, t):
  rad = (pos[0]**2 + pos[1]**2)*0.5
  ang = m.atan2(pos[1], pos[0]) / (2*m.pi) + t/120.0
  return hsl_color(ang % 1.0, min(1.0, rad / 0.7), 0.0)

ctr = setup_control()
mov = ctr.make_func_movie(120, lambda t: ctr.make_layout_pattern(lambda pos: func(pos, t), 'centered'))
ctr.show_movie(mov, 8)
