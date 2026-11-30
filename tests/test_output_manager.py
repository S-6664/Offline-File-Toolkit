import os
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

from app.engines.output_manager import get_output_directory, save_file, save_files
from app import settings
from app.settings import DEFAULT_OUTPUT_DIR


class OutputManagerTests(unittest.TestCase):
    def test_central_output_directory_is_created(self):
        directory = get_output_directory()
        self.assertEqual(directory, DEFAULT_OUTPUT_DIR.resolve())
        self.assertTrue(directory.is_dir())

    def test_packaged_output_directory_uses_local_app_data(self):
        with tempfile.TemporaryDirectory() as temp:
            with patch.dict(os.environ, {"LOCALAPPDATA": temp}):
                with patch.object(settings.sys, "frozen", True, create=True):
                    self.assertEqual(
                        settings._default_output_directory(),
                        Path(temp) / settings.APP_NAME / "Output",
                    )

    def test_packaged_output_directory_falls_back_when_local_app_data_is_missing(self):
        with patch.dict(os.environ, {"LOCALAPPDATA": ""}):
            with patch.object(settings.sys, "frozen", True, create=True):
                self.assertEqual(
                    settings._default_output_directory(),
                    Path.home() / "AppData" / "Local" / settings.APP_NAME / "Output",
                )

    def test_single_and_batch_saves_use_unique_names(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "document.pdf"
            source.write_bytes(b"original")
            output = root / "Output"

            first = save_file(source, output / "document.pdf")
            second = save_file(source, output / "document.pdf")
            batch = save_files([source, source], output)

            self.assertEqual(
                [first.name, second.name, batch[0].name, batch[1].name],
                ["document.pdf", "document_1.pdf", "document_2.pdf", "document_3.pdf"],
            )
            self.assertTrue(all(path.is_file() for path in [first, second, *batch]))
            self.assertTrue(all(path.read_bytes() == b"original" for path in [first, second, *batch]))
            self.assertEqual(source.read_bytes(), b"original")

    def test_concurrent_saves_reserve_distinct_names(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "parallel.pdf"
            source.write_bytes(b"content")
            destination = root / "Output" / "parallel.pdf"
            with ThreadPoolExecutor(max_workers=8) as executor:
                outputs = list(executor.map(
                    lambda _index: save_file(source, destination), range(8)
                ))
            self.assertEqual(len({path.name for path in outputs}), 8)
            self.assertTrue(all(path.read_bytes() == b"content" for path in outputs))


if __name__ == "__main__":
    unittest.main()
