import unittest
from core.banker import safety_check, request_check
from core.detector import detect_deadlock


class AlgorithmTests(unittest.TestCase):
    def test_classic_banker_example_is_safe(self):
        allocation = [[0, 1, 0], [2, 0, 0], [3, 0, 2], [2, 1, 1], [0, 0, 2]]
        maximum = [[7, 5, 3], [3, 2, 2], [9, 0, 2], [2, 2, 2], [4, 3, 3]]
        result = safety_check(allocation, maximum, [3, 3, 2])
        self.assertTrue(result["safe"])
        self.assertEqual(result["sequence"], [1, 3, 0, 2, 4])

    def test_request_that_keeps_system_safe(self):
        allocation = [[0, 1, 0], [2, 0, 0], [3, 0, 2], [2, 1, 1], [0, 0, 2]]
        maximum = [[7, 5, 3], [3, 2, 2], [9, 0, 2], [2, 2, 2], [4, 3, 3]]
        result = request_check(allocation, maximum, [3, 3, 2], 1, [1, 0, 2])
        self.assertTrue(result["granted"])

    def test_deadlock_detection(self):
        allocation = [[1, 0], [0, 1]]
        request = [[0, 1], [1, 0]]
        result = detect_deadlock(allocation, request, [0, 0])
        self.assertTrue(result["deadlock"])
        self.assertEqual(result["blocked"], [0, 1])


if __name__ == "__main__":
    unittest.main()
