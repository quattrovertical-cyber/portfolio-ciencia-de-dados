# Make feature generation responsible for feature validity

The generator must explicitly expose any observation for which it cannot produce a finite feature vector; training must not silently compensate by filtering invalid feature rows later. Raw inputs and mathematically valid targets remain inspectable, but only **feature-valid observations** enter model datasets.
