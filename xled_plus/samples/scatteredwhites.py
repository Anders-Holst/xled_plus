"""
Scattered Whites

Fast shifting light colors, giving a "living white" impression from
a distance, but if you look closely you see that each led turns around
the whole spectrum in a few seconds.
"""

from xled_plus.samples.sample_setup import *

ctr = setup_control()
Spectrum(ctr, True, 0.6, 5).launch_movie()
