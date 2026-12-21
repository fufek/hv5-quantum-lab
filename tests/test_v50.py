import json, threading, time, unittest, urllib.request
from http.server import ThreadingHTTPServer
from hv5.web import HV5Handler

class TestV50LabUIAndTerminal(unittest.TestCase):
    def test_gauges_editor_and_optional_terminal(self):
        srv = ThreadingHTTPServer(("127.0.0.1", 0), HV5Handler)
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            html = urllib.request.urlopen(f"http://127.0.0.1:{port}/").read().decode("utf-8")
            self.assertIn("HV5 QUANTUM RESEARCH LAB", html)
            self.assertIn("gaugeGrid", html)
            self.assertIn("termBox", html)
            req = urllib.request.Request(
                f"http://127.0.0.1:{port}/api/term",
                data=json.dumps({"cmd": "help"}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            res = json.loads(urllib.request.urlopen(req).read().decode("utf-8"))
            self.assertIn("Dostepne komendy", res["stdout"])
        finally:
            srv.shutdown()
            srv.server_close()

if __name__ == "__main__":
    unittest.main()
