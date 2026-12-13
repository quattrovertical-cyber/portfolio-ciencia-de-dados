"""Candidate driver ledger. Production deliberately disabled until G0 acceptance.

Reuse the validated sandbox transaction implementation without changing its historical
source or hashes. This adapter is a validation-only bridge; a later authorization
revision must implement a separate production namespace and mode.
"""
from sc013_persistence import Sandbox, require

def open_validation(parent, run_id, provenance):
    require(provenance.get("mode") == "synthetic", "Validation namespace only")
    require(provenance.get("scope") == "G0 driver validation", "Invalid scope")
    return Sandbox(parent, run_id, provenance)

def authorize(mode):
    require(mode == "validation", "Production blocked: G0 not accepted")
