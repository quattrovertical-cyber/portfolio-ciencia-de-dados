# Make feature generation responsible for feature validity

The generator persists every Statistical Candle on the raw M5 temporal grid and
records feature validity and reasons explicitly. Deterministic conventions make
low-activity N=0, N=1 and N=2 observations finite without inventing ticks;
their audit fields distinguish conventional zeros from observed zeros. Only an
origin with a mandatory feature explicitly invalid is excluded while generating
the model dataset. Target validity is independent, and neither late filters nor
silent changes of forecast origin are permitted.

