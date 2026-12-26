import unittest

from evaluation.score import score_remedy
from testbed.incidents import truth


def advice(action, change=None):
    return {"recommendation": {"action": action, "summary": "Add rows_per_load=5000 to resources.json.", "steps": [], "change": change}}


class Score(unittest.TestCase):
    def test_an_edit_without_a_working_patch_earns_nothing(self):
        """The text names the right number, but there is no change that an engineer could apply."""
        self.assertEqual(score_remedy("H06", advice("edit_files"), truth("H06")), {"right": False, "how": "no working patch"})
        self.assertEqual(score_remedy("C01", advice("edit_files"), truth("C01")), {"right": False, "how": "no working patch"})

    def test_a_setting_outside_the_repository_is_replayed(self):
        self.assertEqual(score_remedy("H06", advice("restore_access_or_quota"), truth("H06")), {"right": True, "how": "replayed"})
