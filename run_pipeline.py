"""Run the full credit loss engine.

    python run_pipeline.py                 # real data (Freddie Mac files in data/freddie, FRED download)
    python run_pipeline.py --synthetic     # self-test on SYNTHETIC data (no internet needed; numbers are fake)
    python run_pipeline.py --config my.yaml
"""
import argparse
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from cle import pipeline  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default=str(ROOT / "config.yaml"))
    ap.add_argument("--synthetic", action="store_true", help="generate and use synthetic test data")
    ap.add_argument("--loans-per-vintage", type=int, default=3000, help="synthetic loans per vintage")
    args = ap.parse_args()

    cfg_path = Path(args.config)
    if args.synthetic:
        from cle.synthetic import generate
        cfg = yaml.safe_load(cfg_path.read_text())
        cfg["paths"] = {"freddie_dir": "data/synthetic/freddie", "cache_dir": "data/synthetic/cache",
                        "output_dir": "outputs_synthetic"}
        cfg["data"]["use_cache"] = False
        cfg["synthetic"] = True
        cfg["fred"]["refresh_days"] = 100000
        fd = ROOT / cfg["paths"]["freddie_dir"]
        if not any(fd.glob("sample_perf_*.txt")):
            print("Generating SYNTHETIC Freddie-format data (for testing only) ...")
            generate(fd, ROOT / cfg["paths"]["cache_dir"], n_per_vintage=args.loans_per_vintage)
        cfg_path = ROOT / "data" / "synthetic" / "config_synthetic.yaml"
        cfg_path.write_text(yaml.safe_dump(cfg, sort_keys=False))
    pipeline.run(cfg_path)


if __name__ == "__main__":
    main()
