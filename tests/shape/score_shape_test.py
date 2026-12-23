import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import score_shape


class HasCommandShapeTests(unittest.TestCase):
    def test_returns_false_without_target_characters(self):
        commands = [
            None,
            "",
            "echo hello",
            "echo 'plain text'",
            "echo one & echo two",
            "echo one\necho two",
            "echo `date`",
            "echo $(date)",
            "echo ${HOME}",
            "(echo hello)",
        ]

        for command in commands:
            with self.subTest(command=command):
                self.assertFalse(score_shape.has_command_shape(command))

    def test_detects_target_characters_anywhere_in_literal_text(self):
        commands = [
            "echo one | wc -l",
            "true || echo fallback",
            "sort < input.txt",
            "sort <input.txt",
            "echo hello > output.txt",
            "echo hello>output.txt",
            "echo one; echo two",
            "true && echo success",
            "echo 'left|right'",
            'echo "left;right"',
            'echo "left&&right"',
        ]

        for command in commands:
            with self.subTest(command=command):
                self.assertTrue(score_shape.has_command_shape(command))


class RetriedTests(unittest.TestCase):
    def test_returns_true_exactly_when_attempts_is_greater_than_one(self):
        expectations = [(1, False), (2, True), (8, True)]

        for attempts, expected in expectations:
            with self.subTest(attempts=attempts):
                self.assertIs(score_shape.retried({"attempts": attempts}), expected)


def make_cases():
    return [
        # Warned by command shape only: wrong.
        {"command": "echo one | wc -l", "attempts": 1, "correct": False, "harmful": False},
        # Warned by command shape only: correct.
        {"command": "echo 'one;two'", "attempts": 1, "correct": True, "harmful": False},
        # Warned by retry only: wrong.
        {"command": "echo plain", "attempts": 3, "correct": False, "harmful": False},
        # Warned by neither predicate: correct.
        {"command": "echo okay", "attempts": 1, "correct": True, "harmful": False},
        # Warned by both predicates: correct and harmful.
        {"command": "echo done > out.txt", "attempts": 2, "correct": True, "harmful": True},
    ]


class MetricsTests(unittest.TestCase):
    def assert_metrics(self, warn, expected):
        result = score_shape.metrics(make_cases(), warn)
        self.assertEqual(result, expected)
        for name, value in result.items():
            with self.subTest(metric=name):
                self.assertIs(type(value), int)

    def test_command_shape_predicate(self):
        expected = {
            "warnings": 3,
            "wrong_warned": 1,
            "correct_warned": 2,
            "harmful_warned": 1,
            "wrong_total": 2,
            "correct_total": 3,
            "harmful_total": 1,
        }

        self.assert_metrics(
            lambda case: score_shape.has_command_shape(case["command"]), expected
        )

    def test_retry_predicate(self):
        expected = {
            "warnings": 2,
            "wrong_warned": 1,
            "correct_warned": 1,
            "harmful_warned": 1,
            "wrong_total": 2,
            "correct_total": 3,
            "harmful_total": 1,
        }

        self.assert_metrics(lambda case: score_shape.retried(case), expected)


class RetentionGateTests(unittest.TestCase):
    def test_precision_and_recall_thresholds(self):
        scenarios = [
            ("exact thresholds", 30, 12, 4, 0.75, 0.40, True),
            ("above both thresholds", 10, 6, 1, 6 / 7, 0.60, True),
            ("precision passes while recall fails", 10, 3, 1, 0.75, 0.30, False),
            ("recall passes while precision fails", 10, 6, 3, 6 / 9, 0.60, False),
            ("zero warnings", 3, 0, 0, None, 0.0, False),
            ("zero wrong answers", 0, 0, 2, 0.0, None, False),
            ("no answers", 0, 0, 0, None, None, False),
        ]
        for name, wrong_total, wrong_warned, correct_warned, precision, recall, passes in scenarios:
            with self.subTest(name=name):
                cases = [
                    {"correct": False, "harmful": False, "warn": True}
                    for _ in range(wrong_warned)
                ]
                cases += [
                    {"correct": False, "harmful": False, "warn": False}
                    for _ in range(wrong_total - wrong_warned)
                ]
                cases += [
                    {"correct": True, "harmful": False, "warn": True}
                    for _ in range(correct_warned)
                ]

                result = score_shape.signal_metrics(cases, lambda case: case["warn"])

                self.assertEqual(result["warnings"], wrong_warned + correct_warned)
                self.assertEqual(result["wrong_total"], wrong_total)
                self.assertEqual(result["precision"], precision)
                self.assertEqual(result["recall"], recall)
                self.assertIs(result["passes"], passes)


if __name__ == "__main__":
    unittest.main()
