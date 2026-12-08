"""Check model selection for the half-scale seed replication."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from investigate_acrima_scale_seeds import MODELS, checkpoint


def test_all_six_released_glaucoma_models_are_included():
    assert sorted(MODELS) == sorted((k, s) for k in ('shared', 'single') for s in (42, 43, 44))


def test_checkpoint_paths_match_frozen_run_manifest():
    manifest = json.loads((ROOT / 'results/external/frozen_run_20261030/run_manifest.json').read_text())
    recorded = manifest['checkpoint_sha256']
    for kind, seed in MODELS:
        assert checkpoint(kind, seed).relative_to(ROOT).as_posix() in recorded


def test_single_models_use_glaucoma_only_checkpoints():
    assert checkpoint('single', 43).name == 'glaucoma_seed_43_best.pt'
    assert checkpoint('shared', 43).name == 'shared_seed_43_best.pt'
