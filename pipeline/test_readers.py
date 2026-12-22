import json
import os
import unittest

from readers import JSONFileReader

class TestJSONFileReader(unittest.TestCase):
    """Tests for JSONFileReader class"""
    def test_read_batches_splits_items_by_batch_size(self) -> None:
        data = {
            'elements': [
                {'id': 1},
                {'id': 2},
                {'id': 3},
                {'id': 4},
                {'id': 5},
            ]
        }
        file_path = 'data/tests/fake_data.json'

        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(data, f)

        reader = JSONFileReader(
            batch_size=2,
            file_path=file_path,
            prefix='elements.item',
            )

        batches = list(reader.read_batches())

        expected_batches = [
            [{'id': 1}, {'id': 2}],
            [{'id': 3}, {'id': 4}],
            [{'id': 5}],
        ]

        self.assertEqual(batches, expected_batches)

    def test_invalid_batch_size_raises_value_error(self) -> None:
        self.assertRaises(
            ValueError,
            JSONFileReader,
            batch_size=0,
            file_path='data/tests/fake_data.json',
            prefix='elements.item',
            )

        self.assertRaises(
            ValueError,
            JSONFileReader,
            batch_size=-1,
            file_path='data/tests/fake_data.json',
            prefix='elements.item',
        )
