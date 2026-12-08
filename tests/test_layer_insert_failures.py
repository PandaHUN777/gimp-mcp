"""A refused new layer insertion must not continue with drawing or a filter."""

import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from test_pdb_status import install_gi_stub, load_plugin


class LayerInsertFailureTests(unittest.TestCase):
    def setUp(self):
        install_gi_stub()
        self.mod = load_plugin()
        self.plugin = self.mod.MCPPlugin()
        self.image = Mock()
        self.image.insert_layer.return_value = False
        self.layer = Mock()
        self.pdb = Mock(get_last_error=Mock(return_value="GIMP refused the insert"))
        self.filter_new = Mock()
        patcher = patch.multiple(
            self.mod.Gimp,
            Image=SimpleNamespace(new=Mock(return_value=self.image)),
            ImageBaseType=SimpleNamespace(RGB=0, GRAY=1),
            ImageType=SimpleNamespace(RGB_IMAGE=0, RGBA_IMAGE=1, GRAY_IMAGE=2, GRAYA_IMAGE=3),
            LayerMode=SimpleNamespace(NORMAL=0),
            Layer=SimpleNamespace(new=Mock(return_value=self.layer)),
            DrawableFilter=SimpleNamespace(new=self.filter_new),
            get_pdb=Mock(return_value=self.pdb),
            create=True,
        )
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_new_canvas_stops_before_filling_or_displaying_and_deletes_image(self):
        self.plugin._display_result = Mock(return_value={})
        self.image.set_resolution.return_value = True
        self.layer.fill.return_value = True
        result = self.plugin._new_canvas({"fill": "transparent"})
        self.assertEqual(result["status"], "error", result)
        self.assertIn("GIMP refused the insert", result["error"])
        self.image.delete.assert_called_once_with()
        self.layer.fill.assert_not_called()
        self.plugin._display_result.assert_not_called()

    def test_filter_defaults_skip_filter_creation_and_delete_hidden_image(self):
        self.plugin._pspec_kind = Mock(return_value="color")
        pspecs = SimpleNamespace(length=lambda: 1, index=lambda i: SimpleNamespace(name="color"))
        self.plugin._color_hex = Mock(return_value="#ff0000")
        self.assertEqual(self.plugin._filter_color_defaults("gegl:color", pspecs), {})
        self.filter_new.assert_not_called()
        self.image.delete.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
