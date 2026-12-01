"""Regression for closing the installed UI when cleanup finishes immediately."""
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
from PyQt5.QtWidgets import QApplication
import camera_ui_qt
from app_runtime import default_settings


class ImmediateThread:
    """Force the cleanup-completes-before-closeEvent-returns race."""

    def __init__(self, target, **kwargs):
        self.target = target

    def start(self):
        self.target()


class WindowCleanupTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication(['window-cleanup-test'])
        cls.app.setQuitOnLastWindowClosed(False)

    def test_fast_cleanup_closes_window_after_original_close_event(self):
        with tempfile.TemporaryDirectory() as directory, \
                patch.object(camera_ui_qt, 'logs_dir', return_value=Path(directory)), \
                patch.object(camera_ui_qt.ModelService, 'start'):
            window = camera_ui_qt.CameraApp(auto_camera=False, settings=default_settings())
            try:
                window.show()
                self.app.processEvents()
                self.assertTrue(window.isVisible())
                with patch.object(camera_ui_qt.threading, 'Thread', ImmediateThread):
                    window.close()
                for _ in range(3):
                    self.app.processEvents()
                self.assertTrue(window.cleaned)
                self.assertTrue(window.log.closed)
                self.assertFalse(window.isVisible(), 'A fast cleanup must not leave a disabled window open')
            finally:
                window.close()
                window.deleteLater()
                self.app.processEvents()


if __name__ == '__main__':
    unittest.main()
