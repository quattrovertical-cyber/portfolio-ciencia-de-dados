"""SC-013 release trust anchor; not part of the computational provenance.

Only a reviewed release commit may replace None with the SHA256 of the
accepted authorization document. Never set this from CLI or environment.
"""
APPROVED_AUTHORIZATION_SHA256 = None
