"""SC-013 release trust anchor; not part of the computational provenance.

Only a reviewed release commit may replace None with the SHA256 of the
accepted authorization document. Never set this from CLI or environment.
"""
APPROVED_AUTHORIZATION_SHA256 = "154cc85af4159ed447ec022c2e201cd520a5900f1ad282fbbd8ac9daecc93abf"
