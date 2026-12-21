import tempfile, unittest
from pathlib import Path
from hv5.gen_tools import run_parameter_sweep, export_universal_tables

class TestV70SweepAndUniversalExport(unittest.TestCase):
    def test_sweep_and_csv_md_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            sw = run_parameter_sweep("data/petersen.graphml", tmp, problem="max_cut")
            self.assertEqual(sw["best"]["score"], 12)
            ex = export_universal_tables(tmp)
            self.assertTrue(Path(ex["csv"]).exists())
            self.assertTrue(Path(ex["md"]).exists())
            self.assertIn("ParameterSweep", Path(ex["csv"]).read_text(encoding="utf-8"))
            self.assertIn("| Experiment |", Path(ex["md"]).read_text(encoding="utf-8"))

if __name__ == "__main__":
    unittest.main()
