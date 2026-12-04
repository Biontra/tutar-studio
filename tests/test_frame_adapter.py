"""Exercise the opt-in frame adapter without model inference."""
import json
import os
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest.mock import patch
from urllib.error import URLError

from test_compare_frames import comparison


RESULT = {
    key: {"durum": "degisti" if key == "aksesuar" else "korundu",
          "kanit": "Referans ve kare arasındaki gözlem."}
    for key in comparison.FIELDS
}


class AdapterHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        self.server.requests.append((self.path, json.loads(self.rfile.read(int(self.headers['Content-Length'])))))
        if self.path == "/redirect":
            self.send_response(307)
            self.send_header('Location', '/frame/check')
            self.end_headers()
            return
        payload = json.dumps(self.server.payload).encode()
        self.send_response(self.server.response_status)
        self.send_header('Content-Length', str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, *args):
        pass


class FrameAdapterTests(unittest.TestCase):
    def setUp(self):
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), AdapterHandler)
        self.server.requests = []
        self.server.payload = {"result": RESULT}
        self.server.response_status = 200
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.thread.join, 2)
        self.addCleanup(self.server.shutdown)
        self.endpoint = f"http://127.0.0.1:{self.server.server_port}"

    def config(self, path="/frame/check"):
        return {"TUTAR_FRAME_ADAPTER_URL": self.endpoint + path,
                "TUTAR_FRAME_ADAPTER_MODEL": "local test adapter"}

    def test_baseline_default_keeps_color_comparison(self):
        with patch.dict(os.environ, {}, clear=True), patch.object(comparison, 'observe', side_effect=[['pembe','beyaz','mavi'], ['pembe','beyaz','kırmızı']]):
            result = comparison.compare_with_model(b'ref', b'frame')
        self.assertEqual(result['model'], comparison.MODEL)
        self.assertEqual(result['mode'], 'color-baseline')
        self.assertEqual(result['result']['aksesuar']['durum'], 'degisti')
        self.assertEqual(self.server.requests, [])

    def test_adapter_receives_images_and_named_accessory(self):
        with patch.dict(os.environ, self.config(), clear=True), patch.object(comparison, 'encode_image', side_effect=['cmVm', 'ZnJhbWU=']), patch.object(comparison, 'observe') as baseline:
            result = comparison.compare_with_model(b'ref', b'frame', 'yakalık')
        self.assertEqual(result, {"mode": "adapter", "model": "local test adapter", "result": RESULT})
        self.assertEqual(self.server.requests, [('/frame/check', {'reference': 'cmVm', 'frame': 'ZnJhbWU=', 'accessory': 'yakalık'})])
        baseline.assert_not_called()

    def test_non_loopback_and_label_only_are_rejected_before_opening_images(self):
        for config in ({"TUTAR_FRAME_ADAPTER_URL": "http://example.test:10080/frame/check",
                        "TUTAR_FRAME_ADAPTER_MODEL": "label"},
                       {"TUTAR_FRAME_ADAPTER_MODEL": "label"},
                       {"TUTAR_FRAME_ADAPTER_URL": self.endpoint + '/frame/check'}):
            with self.subTest(config=config), patch.dict(os.environ, config, clear=True), patch.object(comparison, 'encode_image') as encode:
                with self.assertRaises(ValueError):
                    comparison.compare_with_model(b'ref', b'frame')
                encode.assert_not_called()
        self.assertEqual(self.server.requests, [])

    def test_no_redirect_or_fallback_in_explicit_adapter_mode(self):
        with patch.dict(os.environ, self.config('/redirect'), clear=True), patch.object(comparison, 'encode_image', return_value='cmVm'), patch.object(comparison, 'observe') as baseline:
            with self.assertRaises(URLError):
                comparison.compare_with_model(b'ref', b'frame')
        self.assertEqual([path for path, _ in self.server.requests], ['/redirect'])
        baseline.assert_not_called()

    def test_invalid_adapter_result_is_not_used_or_replaced(self):
        self.server.payload = {"result": {"aksesuar": {"durum": "degisti", "kanit": "farklı"}}}
        with patch.dict(os.environ, self.config(), clear=True), patch.object(comparison, 'encode_image', return_value='cmVm'), patch.object(comparison, 'observe') as baseline:
            with self.assertRaises(ValueError):
                comparison.compare_with_model(b'ref', b'frame')
        baseline.assert_not_called()

    def test_unusable_model_response_is_not_reported_as_connection_failure(self):
        self.server.response_status = 422
        with patch.dict(os.environ, self.config(), clear=True), patch.object(comparison, 'encode_image', return_value='cmVm'):
            with self.assertRaisesRegex(ValueError, 'güvenilir'):
                comparison.compare_with_model(b'ref', b'frame')

    def test_unsupported_accessory_does_not_report_connection_failure(self):
        self.server.response_status = 400
        with patch.dict(os.environ, self.config(), clear=True), patch.object(comparison, 'encode_image', return_value='cmVm'):
            with self.assertRaisesRegex(ValueError, 'boyun aksesuar'):
                comparison.compare_with_model(b'ref', b'frame', 'gözlük')
