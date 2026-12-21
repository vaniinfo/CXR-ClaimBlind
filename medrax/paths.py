"""Machine-specific locations of datasets, model weights and external tools.

No location is hard-coded to one computer. Each one is read from an environment variable, set either in the shell or
in a ``.env`` file at the repository root (git-ignored; copy ``.env.example`` to start). When a variable is not set,
the location falls back to a folder inside the repository, so a fresh clone fails with a clear "file not found"
instead of silently reading someone else's paths.

Values are returned as strings with forward slashes, so ``DATA + "/chestxray14"`` gives the same text that the
scripts used before these settings existed. Only the Python standard library is used, so this module works in every
environment of the project (including the separate MedGemma environment).
"""
import os
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def _load_dotenv(path):
    """Minimal KEY=VALUE reader for the repository's .env file; existing environment variables win."""
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key, value = key.strip(), value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


_load_dotenv(REPO / ".env")


def _get(var, default):
    return os.environ.get(var, str(default)).replace("\\", "/").rstrip("/")


# Datasets: NIH ChestX-ray14, VinDr-CXR, CheXpert Plus, held-out MIMIC-CXR review images, radiologist responses
DATA = _get("CXR_DATA_ROOT", REPO / "datasets")
# Downloaded model snapshots (CheXagent, MAIRA-2, ...)
MODELS = _get("CXR_MODEL_ROOT", REPO / "model-weights")
# The team's fine-tuned MedGemma (merged weights; shared only with credentialed MIMIC-CXR users)
MEDGEMMA_TRAINED = _get("CXR_MEDGEMMA_TRAINED", f"{MODELS}/medgemma_trained_e346cb1")
# Folder holding the Indiana (Open-i) evaluation images (indiana_eval/) and Kaggle reports (indiana_kaggle/)
INDIANA = _get("CXR_INDIANA_ROOT", f"{DATA}/indiana")
# Local checkout of the cxr-edv repository (Indiana ground-truth helpers used by the p_present validation)
CXR_EDV = _get("CXR_EDV_REPO", REPO.parent / "cxr-edv")
# Folder containing poppler's pdfimages executable; empty means "use the one on PATH"
POPPLER_BIN = _get("POPPLER_BIN", "")
# Folder with the Arial TrueType fonts used for PDF output
FONTS = _get("CXR_FONT_DIR", "C:/Windows/Fonts")
# Ollama model that reads report text (the report reader); default: the latest local Qwen
READER_MODEL = os.environ.get("CXR_READER_MODEL", "qwen4:latest")
