"""
xled_plus.gui.whitebalance
~~~~~~~~~~~~~~~~~~~~~~~~~~

Interactive GUI with three vertical sliders (R, G, B) for calibrating the
white balance of a Twinkly LED device so that rgb_color(1, 1, 1) appears
neutral white.

Run from the shell as:
  python3 -m xled_plus.gui.whitebalance [ip-address-or-name]

Then you can use xled_plus.ledcolor.set_white_balance with the resulting
numbers before creating and launching effects for your leds.
"""

try:
    from colorsphere.windowmgr import WindowMgr
    from colorsphere.colorwidgets import gray, CCText, CCButton, CCSlider
except ImportError:
    raise SystemExit(
        "GUI features require 'colorsphere'. "
        "Please install it with: pip install 'xled_plus[gui]'"
    )

from xled_plus.ledcolor import rgb_color, set_white_balance, get_white_balance
from xled_plus.samples.sample_setup_new import setup_control


class WhiteBalanceGUI:
    def __init__(self, ctr, name="White Balance"):
        self.ctr = ctr
        self.init_balance = get_white_balance()
        self.balance = list(self.init_balance)
        self.outermode = None

        self.bg = gray(0.5)
        self.win = WindowMgr(name, 360, 460, 1, 1)
        self.win.set_background(self.bg)

        self.title = CCText(self.win.fig, (0.5, 0.93), name, 0.065)

        self.sliders = []
        labels = ["R", "G", "B"]
        xs = [0.10, 0.40, 0.70]
        for idx, (lbl, x) in enumerate(zip(labels, xs)):
            rect = (x, 0.20, 0.20, 0.66)
            slider = CCSlider(
                self.win.fig,
                rect,
                self.bg,
                lbl,
                0.0,
                1.0,
                self.balance[idx],
                self.on_slider_change,
                step=0.01,
                orientation="vertical",
                fmt="{:.2f}",
                continuous=True,
                data=idx,
            )
            self.win.register_target(rect, slider)
            self.sliders.append(slider)

        self.buttons = []
        btn_specs = [
            ((0.08, 0.05, 0.26, 0.10), "Norm", self.on_normalize),
            ((0.37, 0.05, 0.26, 0.10), "Reset", self.on_reset),
            ((0.66, 0.05, 0.26, 0.10), "Print", self.on_print),
        ]
        for rect, lbl, func in btn_specs:
            btn = CCButton(self.win.fig, rect, self.bg, lbl, False, func, None)
            self.win.register_target(rect, btn)
            self.buttons.append(btn)

        self.win.add_resize_callback(self.on_resize)
        self.win.add_close_callback(self.on_close)

        if self.ctr:
            self.outermode = self.ctr.get_mode()["mode"]
            self.apply_balance()

    def apply_balance(self):
        set_white_balance(self.balance)
        if self.ctr:
            pat = self.ctr.make_solid_pattern(rgb_color(1.0, 1.0, 1.0))
            self.ctr.show_rt_frame(pat)

    def on_slider_change(self, val, idx):
        self.balance[idx] = round(val, 4)
        self.apply_balance()

    def on_normalize(self, data=None):
        m = max(self.balance)
        if m > 0.0:
            self.balance = [round(c / m, 4) for c in self.balance]
            for s, v in zip(self.sliders, self.balance):
                s.set_value(v, trigger=False)
            self.apply_balance()

    def on_reset(self, data=None):
        self.balance = list(self.init_balance)
        for s, v in zip(self.sliders, self.balance):
            s.set_value(v, trigger=False)
        self.apply_balance()

    def on_print(self, data=None):
        print("White balance: [{:.2f}, {:.2f}, {:.2f}]".format(*self.balance))

    def on_resize(self, event):
        self.title.resize()
        for s in self.sliders:
            s.resize()
        for b in self.buttons:
            b.resize()

    def on_close(self, event):
        self.on_print()
        if self.ctr and self.outermode:
            self.ctr.set_mode(self.outermode)

    def start_event_loop(self):
        self.win.start_event_loop()


def main():
    ctr = setup_control()
    gui = WhiteBalanceGUI(ctr)
    gui.start_event_loop()


if __name__ == "__main__":
    main()
