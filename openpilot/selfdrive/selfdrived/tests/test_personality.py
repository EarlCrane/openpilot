import threading
import unittest
from unittest.mock import Mock

from openpilot.selfdrive.selfdrived.personality import DrivingPersonality, PERSONALITY_PARAM


class TestDrivingPersonality(unittest.TestCase):
  def test_rapid_inputs_do_not_revert_during_slow_save(self):
    personality = DrivingPersonality(0)
    write_started = threading.Event()
    finish_write = threading.Event()
    params = Mock()
    params.put.side_effect = lambda *args, **kwargs: (write_started.set(), finish_write.wait(2))

    personality.cycle()
    worker = threading.Thread(target=personality.sync, args=(params,))
    worker.start()
    try:
      self.assertTrue(write_started.wait(1))
      self.assertEqual(personality.value, 2)
      personality.cycle()
      personality.cycle()
      self.assertEqual(personality.value, 0)
      params.get.assert_not_called()
    finally:
      finish_write.set()
      worker.join(2)

    self.assertFalse(worker.is_alive())
    personality.sync(params)
    self.assertEqual([call.args for call in params.put.call_args_list],
                     [(PERSONALITY_PARAM, 2), (PERSONALITY_PARAM, 0)])
    self.assertTrue(all(call.kwargs == {"block": True} for call in params.put.call_args_list))
    self.assertEqual(personality.value, 0)

  def test_read_that_overlaps_button_input_cannot_overwrite_it(self):
    personality = DrivingPersonality(0)
    params = Mock()

    def read_stale_setting(*args, **kwargs):
      personality.cycle()
      return 0

    params.get.side_effect = read_stale_setting
    personality.sync(params)
    self.assertEqual(personality.value, 2)
    personality.sync(params)
    params.put.assert_called_once_with(PERSONALITY_PARAM, 2, block=True)

  def test_reads_external_updates_when_no_button_input_is_pending(self):
    personality = DrivingPersonality(0)
    params = Mock()
    params.get.return_value = 1
    personality.sync(params)
    self.assertEqual(personality.value, 1)
    params.put.assert_not_called()
