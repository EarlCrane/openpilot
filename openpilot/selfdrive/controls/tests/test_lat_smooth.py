import itertools
import unittest

from openpilot.selfdrive.modeld.lat_smooth import LAT_SMOOTH_BP, LAT_SMOOTH_MAX, get_lat_smooth_seconds


class TestLatSmooth(unittest.TestCase):
  def test_schedule(self):
    self.assertEqual(get_lat_smooth_seconds(0.), LAT_SMOOTH_MAX)
    self.assertEqual(get_lat_smooth_seconds(LAT_SMOOTH_BP[0]), LAT_SMOOTH_MAX)
    self.assertEqual(get_lat_smooth_seconds(LAT_SMOOTH_BP[1]), 0.)
    self.assertEqual(get_lat_smooth_seconds(30.), 0.)
    self.assertAlmostEqual(get_lat_smooth_seconds(sum(LAT_SMOOTH_BP) / 2), LAT_SMOOTH_MAX / 2)

  def test_monotonic_non_increasing(self):
    vals = [get_lat_smooth_seconds(v / 10) for v in range(400)]
    self.assertTrue(all(a >= b for a, b in itertools.pairwise(vals)))

  def test_base_is_a_floor(self):
    self.assertEqual(get_lat_smooth_seconds(30., 0.25), 0.25)
    self.assertEqual(get_lat_smooth_seconds(0., 0.25), LAT_SMOOTH_MAX)


if __name__ == "__main__":
  unittest.main()
