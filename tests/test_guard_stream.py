import io
import unittest

from scripts.guard_stream import BoundedCounter


class BoundedStreamTests(unittest.TestCase):
    def test_counts_multiple_redirect_and_retry_fixture_streams(self):
        counter = BoundedCounter(8)
        self.assertTrue(counter.consume(io.BytesIO(b"abc"), 2))
        self.assertTrue(counter.consume(io.BytesIO(b"de"), 2))
        self.assertTrue(counter.consume(io.BytesIO(b"fgh"), 2))
        self.assertEqual(counter.transferred, 8)
        self.assertFalse(counter.incomplete)

    def test_bound_is_not_exceeded_and_partial_cannot_be_settled_as_complete(self):
        counter = BoundedCounter(3)
        stream = io.BytesIO(b"abcd")
        self.assertFalse(counter.consume(stream))
        self.assertEqual((counter.transferred, stream.tell()), (3, 3))
        self.assertTrue(counter.incomplete)
        with self.assertRaises(ValueError):
            counter.consume(io.BytesIO(b""))

    def test_empty_and_zero_bound(self):
        counter = BoundedCounter(0)
        self.assertTrue(counter.consume(io.BytesIO(b"")))
        self.assertFalse(counter.consume(io.BytesIO(b"a")))
        self.assertEqual(counter.transferred, 0)

    def test_rejects_invalid_limits_chunks_and_external_sources(self):
        for value in (-1, True, 0.5, None):
            with self.subTest(value=value), self.assertRaises(ValueError):
                BoundedCounter(value)
        counter = BoundedCounter(1)
        for value in (0, -1, True, None):
            with self.subTest(value=value), self.assertRaises(ValueError):
                counter.consume(io.BytesIO(b"a"), value)
        with self.assertRaises(ValueError):
            counter.consume(object())

    def test_closed_stream_remains_incomplete(self):
        stream = io.BytesIO(b"a")
        stream.close()
        counter = BoundedCounter(1)
        with self.assertRaises(ValueError):
            counter.consume(stream)
        self.assertTrue(counter.incomplete)


if __name__ == "__main__":
    unittest.main()
