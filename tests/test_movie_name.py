"""Test the movie-name length validation in highcontrol.

The Twinkly device rejects movie names longer than 15 characters
with a bare HTTP 400 on /xled/v1/movies/new. upload_movie() and
show_movie() must fail fast with a clear ValueError instead, before
any upload is attempted.

Run:  python -m unittest tests.test_movie_name -v
"""

import io
import unittest

from xled_plus.highcontrol import (
    MAX_MOVIE_NAME_LENGTH,
    HighControlInterface,
)


class _FakeControl(HighControlInterface):
    """HighControlInterface with no device: records device calls."""

    def __init__(self):
        # Bypass ControlInterface.__init__ (needs a real device).
        self.num_leds = 10
        self.led_bytes = 3
        self.led_profile = "RGB"
        self.family = "II"
        self.version = (2, 8, 0)
        self.curr_mode = "effect"
        self.max_movies = 16
        self.set_movies_new_calls = []
        self.set_movies_full_calls = 0

    def get_movies(self):
        return {"available_frames": 1000, "movies": []}

    def set_movies_new(self, name, uid, dtype, nleds, nframes, fps):
        self.set_movies_new_calls.append(name)
        return {"id": 1}

    def set_movies_full(self, movie):
        self.set_movies_full_calls += 1

    def set_mode(self, mode):
        self.curr_mode = mode

    def delete_movies(self):
        pass


def _movie(frames=2):
    # 2 frames of 10 RGB LEDs.
    return io.BytesIO(b"\x00" * (frames * 10 * 3))


class TestMovieNameLength(unittest.TestCase):
    def test_limit_is_15(self):
        self.assertEqual(MAX_MOVIE_NAME_LENGTH, 15)

    def test_upload_movie_rejects_16_chars(self):
        control = _FakeControl()
        with self.assertRaises(ValueError) as ctx:
            control.upload_movie(_movie(), 8, "custom_candycane")
        self.assertIn("16 characters", str(ctx.exception))
        self.assertIn("15 characters", str(ctx.exception))
        # No upload was attempted.
        self.assertEqual(control.set_movies_new_calls, [])
        self.assertEqual(control.set_movies_full_calls, 0)

    def test_upload_movie_accepts_15_chars(self):
        control = _FakeControl()
        movie_id = control.upload_movie(_movie(), 8, "custom_gradient")
        self.assertEqual(movie_id, 1)
        self.assertEqual(control.set_movies_new_calls, ["custom_gradient"])

    def test_upload_movie_accepts_14_chars(self):
        control = _FakeControl()
        control.upload_movie(_movie(), 8, "custom_rainbow")
        self.assertEqual(control.set_movies_new_calls, ["custom_rainbow"])

    def test_show_movie_rejects_16_chars(self):
        control = _FakeControl()
        with self.assertRaises(ValueError):
            control.show_movie(_movie(), 8, "custom_candycane")
        self.assertEqual(control.set_movies_new_calls, [])

    def test_show_movie_accepts_15_chars_and_empty_name(self):
        control = _FakeControl()
        control.show_movie(_movie(), 8, "custom_gradient")
        self.assertEqual(control.set_movies_new_calls, ["custom_gradient"])
        control.show_movie(_movie(), 8)
        self.assertEqual(control.set_movies_new_calls,
                         ["custom_gradient", ""])


if __name__ == "__main__":
    unittest.main()
