"""
Changing brightness from command line.
Run as 'python -m setbrightness PERCENT' where PERCENT is between 0 and 100.
"""

from xled_plus.samples.sample_setup import *

if len(argv) > 1:
    perc = int(argv.pop(1))
else:
    perc = 100
    
ctr = setup_control()

ctr.set_brightness(perc, enabled=True if perc < 100 else False)



