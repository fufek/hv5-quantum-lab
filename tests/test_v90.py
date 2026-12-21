import tempfile, unittest
from pathlib import Path
from hv5.quantum_ising import generate_ising_lattice, parallel_tempering, run_ising_quantum_lab
from hv5.graph import load_any_graph

class TestV90QuantumIsingLab(unittest.TestCase):
    def test_ising_3d_and_parallel_tempering(self):
        with tempfile.TemporaryDirectory() as tmp:
            lat = generate_ising_lattice(dim=3, side=4, seed=42, out_path=f"{tmp}/spin3d.graphml")
            self.assertEqual(lat["vertices"], 64)
            g = load_any_graph(lat["path"])
            asg = parallel_tempering(g, steps=120, replicas=4, seed=42)
            self.assertEqual(len(asg), 64)
            rep = run_ising_quantum_lab(lat["path"], tmp)
            self.assertTrue(Path(tmp, "ising_quantum_report.json").exists())
            self.assertEqual(len(rep["curve"]), 6)

if __name__ == "__main__":
    unittest.main()
