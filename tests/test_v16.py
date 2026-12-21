import threading, unittest, urllib.request
from http.server import HTTPServer
from hv5.graph import load_any_graph
from hv5.web import HV5WebHandler

class TestV16(unittest.TestCase):
    def test_loaders(self):
        g1 = load_any_graph("data/myciel3.col")
        self.assertEqual((g1.n, len(g1.edges)), (11, 20))
        g2 = load_any_graph("data/sample.mtx")
        self.assertEqual((g2.n, len(g2.edges)), (6, 7))
    def test_web(self):
        srv = HTTPServer(("127.0.0.1", 0), HV5WebHandler)
        t = threading.Thread(target=srv.serve_forever, daemon=True); t.start()
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{srv.server_address[1]}/", timeout=3) as r:
                self.assertEqual(r.status, 200)
                self.assertIn("HV5 Local Web Studio", r.read().decode("utf-8"))
        finally:
            srv.shutdown(); srv.server_close()

if __name__ == "__main__":
    unittest.main()
