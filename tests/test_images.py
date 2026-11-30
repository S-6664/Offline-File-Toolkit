import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageChops

from app.engines import image_engine


class ImageToolsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.source = self.root / "photo.png"
        Image.new("RGBA", (320, 180), (35, 115, 210, 255)).save(self.source)

    def tearDown(self):
        self.temp.cleanup()

    def test_format_conversion_batch_compression_and_resize(self):
        outputs = image_engine.convert_images([self.source], self.root / "converted", output_format="jpg")
        with Image.open(outputs[0]) as converted:
            self.assertEqual(converted.format, "JPEG")
        compressed = image_engine.compress_image(self.source, self.root / "compressed.jpg", 55)
        resized = image_engine.resize_image(self.source, self.root / "resized.png", 100, 100)
        with Image.open(compressed) as image:
            self.assertEqual(image.format, "JPEG")
        with Image.open(resized) as image:
            self.assertLessEqual(max(image.size), 100)
        self.assertTrue(self.source.exists())

    def test_existing_files_are_preserved(self):
        destination = self.root / "existing.png"
        destination.write_bytes(b"preserve")
        converted = image_engine.convert_image(self.source, destination)
        self.assertEqual(destination.read_bytes(), b"preserve")
        self.assertEqual(converted.name, "existing_1.png")

    def test_repeated_outputs_get_incrementing_names(self):
        destination = self.root / "compressed.jpg"
        outputs = [
            image_engine.compress_image(self.source, destination),
            image_engine.compress_image(self.source, destination),
            image_engine.compress_image(self.source, destination),
        ]
        self.assertEqual(
            [path.name for path in outputs],
            ["compressed.jpg", "compressed_1.jpg", "compressed_2.jpg"],
        )
        self.assertEqual(len({path.read_bytes() for path in outputs}), 1)
        self.assertTrue(self.source.exists())

    def test_batch_conversion_keeps_input_order_and_unique_names(self):
        second = self.root / "photo_copy.png"
        Image.new("RGB", (320, 180), "green").save(second)
        outputs = image_engine.convert_images(
            [self.source, second], self.root / "batch", output_format="jpg"
        )
        self.assertEqual([path.name for path in outputs], ["photo.jpg", "photo_copy.jpg"])
        self.assertTrue(all(path.is_file() for path in outputs))

    def test_jpeg_optimization_preserves_decoded_image_quality(self):
        destination = image_engine.compress_image(
            self.source, self.root / "quality.jpg", quality=85
        )
        reference = self.root / "reference.jpg"
        with Image.open(self.source) as source:
            source.convert("RGB").save(
                reference, format="JPEG", quality=85, optimize=True
            )
        with Image.open(destination) as actual, Image.open(reference) as expected:
            self.assertIsNone(ImageChops.difference(actual, expected).getbbox())


if __name__ == "__main__":
    unittest.main()
