import threading
import tkinter as tk
import unittest
from pathlib import Path

from app.dashboard import Dashboard, TOOLS


class DashboardWorkerTests(unittest.TestCase):
    def test_conversion_runs_off_ui_thread_and_posts_completion(self):
        root = tk.Tk()
        root.withdraw()
        try:
            dashboard = Dashboard(root)
            callbacks = []
            worker_threads = []
            dashboard.root.after = lambda _delay, callback: callbacks.append(callback)

            def fake_convert(*_args):
                worker_threads.append(threading.current_thread())
                return [Path("converted.pdf")]

            dashboard._convert = fake_convert
            worker = threading.Thread(
                target=dashboard._worker,
                args=(TOOLS[0], (Path("source.png"),), {}, dashboard.output_dir, "converted.pdf"),
            )
            worker.start()
            worker.join(timeout=5)

            self.assertFalse(worker.is_alive())
            self.assertEqual(len(worker_threads), 1)
            self.assertIsNot(worker_threads[0], threading.main_thread())
            self.assertEqual(len(callbacks), 1)
        finally:
            root.destroy()


if __name__ == "__main__":
    unittest.main()
