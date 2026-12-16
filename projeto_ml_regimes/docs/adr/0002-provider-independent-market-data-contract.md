# Use a provider-independent market-data contract

The pipeline accepts US500 M1 data through a provider-independent contract that specifies its required schema and gap semantics; MT5 is the first adapter. This preserves the legacy predictive problem while avoiding a permanent dependency on a local terminal or a particular data vendor.
