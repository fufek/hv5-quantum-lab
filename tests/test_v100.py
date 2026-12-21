import subprocess, sys, tempfile, unittest
from pathlib import Path
from hv5.quantum_ising import generate_quantum_model

class TestV100QuantumModelsAndCLI(unittest.TestCase):
    def test_four_quantum_models(self):
        with tempfile.TemporaryDirectory() as tmp:
            for kind in ("chimera", "sherrington_kirkpatrick", "triangular_frustrated", "number_partitioning"):
                info = generate_quantum_model(kind=kind, n=32, seed=42, out_path=f"{tmp}/{kind}.graphml")
                self.assertGreater(info["vertices"], 0)
                self.assertGreater(info["edges"], 0)
                self.assertTrue(Path(info["path"]).exists())

    def test_cli_flags_end_to_end(self):
        with tempfile.TemporaryDirectory() as tmp:
            gpath = f"{tmp}/chimera.graphml"
            subprocess.run([sys.executable, "-m", "hv5", "--generate-model", "chimera", "--nodes", "32", "--out-graph", gpath], check=True)
            subprocess.run([sys.executable, "-m", "hv5", "--ising-lab", gpath, "--output", tmp], check=True)
            self.assertTrue(Path(tmp, "ising_quantum_report.json").exists())

if __name__ == "__main__":
    unittest.main()
