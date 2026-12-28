"""Small independent cost oracle plus selector boundary tests."""
from functools import lru_cache
from itertools import product
import unittest

from ml.size_model import SizeModel
from pinseq import compress, event
from verify import expand


@lru_cache(None)
def minimum(words):
    if not words:
        return 0
    best = 1 + minimum(words[1:])
    for width in range(1, len(words) // 2 + 1):
        block = words[:width]
        if block[-1] & 0x300300 or block[-1] < 1024:
            continue
        for count in range(2, min(256, len(words) // width) + 1):
            if not words[:count * width] == block * count:
                break
            best = min(best, width + 1 + minimum(words[count * width:]))
    return best


class CompilerTests(unittest.TestCase):
    def test_flat_minimum(self):
        alphabet = [event(1), event(2), event(2, sample=True), event(3, 1, 1)]
        for n in range(1, 7):
            for raw in product(alphabet, repeat=n):
                image = compress(raw)
                self.assertEqual(len(image), minimum(raw))
                self.assertEqual(expand(image), expand(raw))

    def test_iteration_limit(self):
        for count, size in [(255, 2), (256, 2), (257, 3)]:
            raw = [event(2)] * count
            image = compress(raw)
            self.assertEqual(len(image), size)
            self.assertEqual(expand(image), expand(raw))

    def test_size_scores(self):
        model = SizeModel()
        raw = [event(i) for i in range(1, 65)]
        with self.assertRaises(ValueError):
            model.score(raw)
        for n in [63, 64, 65]:
            model.learn(raw, n)
        self.assertAlmostEqual(model.score(raw), 2/3)
        self.assertAlmostEqual(model.score(raw, 64), 1/3)
