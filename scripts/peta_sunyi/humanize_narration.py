"""Compatibility import for the legacy scripts/peta-sunyi directory.

The existing workflow tests import scripts.peta_sunyi, while the production
scripts live in a hyphenated directory. Keep one source of truth by loading
the production module from its existing path.
"""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

_SOURCE = Path(__file__).resolve().parents[1] / "peta-sunyi" / "humanize_narration.py"
_SPEC = spec_from_file_location("_peta_sunyi_humanize_narration_impl", _SOURCE)
if _SPEC is None or _SPEC.loader is None:
    raise ImportError(f"Cannot load Peta Sunyi humanizer from {_SOURCE}")
_MODULE = module_from_spec(_SPEC)
_SPEC.loader.exec_module(_MODULE)

collect_targets = _MODULE.collect_targets
apply_rewrites = _MODULE.apply_rewrites

__all__ = ["collect_targets", "apply_rewrites"]
