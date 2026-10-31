# Predictive model record

Training code a8687eb. Graph fitting at 230e76e. The design was frozen at ec6848c. Inputs and the split are hashed in the experiment sidecars. Each serialized fit includes the training-only category mapping, final estimator, sigmoid calibrator and the point threshold from the calibration interval. Use the predeclared seed 17 to choose each boosted configuration.

For numeric inputs use log1p, including clock hour and weekday. Logistic regression additionally standardizes its design matrix. LightGBM uses raw margin contributions. For Isolation Forest negate score_samples so increasing raw value means more anomalous. Frequency uses log1p on the trailing 24-hour sender count. This preserves raw frequency order.

|Method at seed 17|Selection AP|Daily 0.5% recall|
|---|---:|---:|
|Frequency|0.001002|0.008977|
|Logistic|0.099122|0.328546|
|Isolation Forest|0.001833|0.019749|
|Tabular boosting|0.186669|0.394973|

No generalization claim follows from these values. The selected tabular fit stopped at tree three. Its AP later declined during patience. Inspect the complete stored curve before interpreting that early optimum. The frequency calibrator had a negative slope. Its raw ranking should not be conflated with its calibrated probability. Other measured baseline slopes were positive.

The graph booster selected 31 leaves and minimum 200 records per leaf. Selection AP was 0.270434 and recall 0.456014. Seeds 41 and 73 gave AP 0.228736 and 0.303809. A different grid candidate attained 0.543986 recall but lower AP. The predeclared AP rule keeps the first configuration. This discrepancy is a reason to examine operational budgets separately.

Both Qwen2.5 Instruct Q4_K_M variants produced the expected numeric answer in the same constrained arithmetic smoke test. Metal loaded 29/29 layers for each. The authenticated runs loaded in 1.049 s and 4.123 s respectively. The runtime reported 1,091 MiB and 4,484 MiB allocated on Metal. These are cold-start observations on the target Mac, not application-wide peak measurements. The tokenizer logged an override for a control-looking token. Verify termination in longer tasks. The server uses local file paths and offline mode. No physical disconnection test yet.
