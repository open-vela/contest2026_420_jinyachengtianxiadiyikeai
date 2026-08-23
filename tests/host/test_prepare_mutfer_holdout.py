import unittest

from tools.face_expression.prepare_mutfer_holdout import select_files


class MutferHoldoutPreparationTests(unittest.TestCase):
    def test_selection_is_deterministic_and_unique(self):
        files = [
            {
                "id": f"id-{index}",
                "filename": f"Happy_{index:04d}.jpg",
                "content_details": {"sha256_hash": f"hash-{index}"},
            }
            for index in range(100)
        ]
        first = select_files(files, count=12, seed=7)
        second = select_files(list(reversed(files)), count=12, seed=7)
        self.assertEqual(first, second)
        self.assertEqual(len({item["id"] for item in first}), 12)

    def test_selection_changes_with_seed(self):
        files = [
            {
                "id": f"id-{index}",
                "filename": f"Sad_{index:04d}.jpg",
                "content_details": {"sha256_hash": f"hash-{index}"},
            }
            for index in range(30)
        ]
        self.assertNotEqual(
            select_files(files, count=8, seed=1),
            select_files(files, count=8, seed=2),
        )

    def test_selection_rejects_invalid_counts(self):
        files = [
            {
                "id": "id-0",
                "filename": "Angry_0000.jpg",
                "content_details": {"sha256_hash": "hash-0"},
            }
        ]
        with self.assertRaises(ValueError):
            select_files(files, count=0, seed=1)
        with self.assertRaises(ValueError):
            select_files(files, count=2, seed=1)

    def test_selection_excludes_duplicate_content_across_classes(self):
        angry = [
            {
                "id": "angry-a",
                "filename": "Angry_a.jpg",
                "content_details": {"sha256_hash": "shared"},
            },
            {
                "id": "angry-b",
                "filename": "Angry_b.jpg",
                "content_details": {"sha256_hash": "angry-only"},
            },
        ]
        sad = [
            {
                "id": "sad-a",
                "filename": "Sad_a.jpg",
                "content_details": {"sha256_hash": "shared"},
            },
            {
                "id": "sad-b",
                "filename": "Sad_b.jpg",
                "content_details": {"sha256_hash": "sad-only"},
            },
        ]
        used: set[str] = set()
        first = select_files(angry, count=1, seed=0, excluded_hashes=used)
        second = select_files(sad, count=1, seed=0, excluded_hashes=used)
        selected_hashes = {
            first[0]["content_details"]["sha256_hash"],
            second[0]["content_details"]["sha256_hash"],
        }
        self.assertEqual(len(selected_hashes), 2)


if __name__ == "__main__":
    unittest.main()
