"""
Flash with pair of slowly changing colors

Sparkling effect, starting with a flash and fading out, just like mixed_flash,
but now with two unbalanced complementary colors, slowly traversing the spectrum. 
"""

from xled_plus.samples.sample_setup import *

ctr = setup_control()
eff = SparkleEffect(ctr, 4, circular_color_func(640, [0.0, 0.08, 0.16, 0.58]), flashlight_func(16, 16))
eff.preferred_frames = 640
eff.launch_movie()
