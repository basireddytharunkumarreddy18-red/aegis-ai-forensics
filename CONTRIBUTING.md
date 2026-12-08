# Contributing to AEGIS

Thank you for considering a contribution.

## Development setup

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -e '.[dev]'
```

## Before opening a pull request

1. Keep changes focused and explain the forensic rationale for new checks.
2. Add tests for new decision rules and parsers.
3. Run `ruff check .` and `pytest`.
4. Document new model IDs, model licenses, required hardware, and downloaded-weight size.
5. Do not commit credentials, uploaded evidence, private datasets, or model weights.
6. Avoid describing heuristic indicators as proof, ground truth, or calibrated probabilities.

For model changes, include the model card/dataset provenance and evaluation conditions. A reported accuracy without a reproducible dataset and test protocol should not be added to the README.
