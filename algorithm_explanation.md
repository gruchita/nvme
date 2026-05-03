# NVMe Drive Failure Detection Algorithm
## Written Explanation for Lenovo Project Submission

---

## Why an Algorithm Instead of Pure ML?

The trained Random Forest ML model was used to analyze the dataset and identify
which features drive failures (feature importance). However, for the live
predictor, a rule-based algorithm was designed instead, for the following reason:

The dataset contained only 3 of the 5 defined failure modes with actual samples:
- Mode 1 (Wear-out)      →  31 samples
- Mode 4 (Firmware)      →  85 samples
- Mode 5 (Early-life)    →  78 samples
- Mode 2 (Thermal)       →   0 samples  ← model cannot learn this
- Mode 3 (Power-related) →   0 samples  ← model cannot learn this

With only 194 failing drives out of 10,000 total (1.94%), the ML model was
biased toward predicting "Healthy" for all inputs. The algorithm below was
derived from threshold analysis of the dataset and industry standards.

---

## The Algorithm (Priority Order)

The algorithm checks conditions in priority order — highest severity first.
The FIRST condition that matches wins. If none match, the drive is Healthy.

---

### PRIORITY 1 — Thermal Failure (Mode 2)

    IF Temperature_C >= 70:
        → THERMAL FAILURE

Justification:
- Dataset average temperature = 40.05°C (healthy drives)
- Industry standard critical threshold = 70°C
- Above 70°C, NAND flash cells degrade rapidly causing read/write errors
- This threshold is consistent with NVMe specification guidelines

---

### PRIORITY 2 — Power-Related Failure (Mode 3)

    IF Unsafe_Shutdowns >= 8 AND CRC_Errors >= 3:
        → POWER-RELATED FAILURE

Justification:
- Dataset average unsafe shutdowns = 3.01 (healthy drives)
- Dataset average CRC errors = 0.50 (healthy drives)
- Unsafe shutdowns >= 8 is more than 2.5x above average
- CRC errors >= 3 is 6x above average
- Together they indicate power instability causing data corruption
- CRC errors alone can have other causes, so both conditions must be true

---

### PRIORITY 3 — Wear-out Failure (Mode 1)

    IF Percent_Life_Used >= 80:
        → WEAR-OUT FAILURE

Justification:
- ALL 31 wear-out failure drives had Percent_Life_Used between 81.6% and 125.2%
- NO healthy drive in the dataset exceeded ~60% life used
- 80% is the industry-standard warning threshold for NAND flash endurance
- Above 80%, write error rates increase exponentially

---

### PRIORITY 4 — Firmware / Controller Failure (Mode 4)

    IF Media_Errors >= 3:
        → FIRMWARE / CONTROLLER FAILURE

Justification:
- ALL 85 firmware failure drives had Media_Errors between 3 and 5
- NO healthy drive had Media_Errors >= 3 in the entire dataset
- Media errors indicate uncorrectable read/write failures at the controller level
- This is the strongest single-feature signal in the dataset (confirmed by
  ML feature importance analysis)

---

### PRIORITY 5 — Early-Life Defect (Mode 5)

    IF Power_On_Hours < 3000 AND (Read_Error_Rate > 10 OR Write_Error_Rate > 10):
        → EARLY-LIFE DEFECT

Justification:
- ALL 78 early-life failure drives had Power_On_Hours between 103 and 2,961
- Dataset average Power_On_Hours for healthy drives = 29,774 hours
- A drive with < 3000 hours should have very low error rates
- Read/Write error rate > 10 is abnormally high (healthy average = 7.69 / 6.49)
- The combination of very young age + high errors = manufacturing defect

---

### DEFAULT — Healthy (Mode 0)

    IF none of the above conditions are met:
        → HEALTHY

---

## Summary Table

| Priority | Failure Mode         | Condition                                      | Data Source              |
|----------|----------------------|------------------------------------------------|--------------------------|
| 1        | Thermal (Mode 2)     | Temperature >= 70°C                            | Industry standard        |
| 2        | Power (Mode 3)       | Unsafe_Shutdowns >= 8 AND CRC_Errors >= 3      | Dataset threshold analysis |
| 3        | Wear-out (Mode 1)    | Percent_Life_Used >= 80%                       | Dataset + industry       |
| 4        | Firmware (Mode 4)    | Media_Errors >= 3                              | Dataset threshold analysis |
| 5        | Early-life (Mode 5)  | Hours < 3000 AND error rate > 10               | Dataset threshold analysis |
| -        | Healthy (Mode 0)     | None of the above                              | Default                  |

---

## Role of the ML Model

Even though the live predictor uses this algorithm, the ML model (Random Forest)
played a critical role in the project:

1. Feature Importance Analysis — confirmed which metrics actually drive failures
   (Media_Errors, Percent_Life_Used, Power_On_Hours ranked highest)

2. Pattern Validation — confirmed the thresholds used in the algorithm are
   consistent with what the model learned from the data

3. Fleet Analysis — the ML model's predictions are used in the dashboard's
   "Failure Pattern Analysis" section to analyze the full 10,000 drive dataset

The algorithm and the ML model work together — ML for dataset-level analysis,
algorithm for individual drive prediction.

---

## Conclusion

This hybrid approach (ML analysis + rule-based prediction) is standard practice
in real-world industrial monitoring systems. Tools like Backblaze's drive health
monitor and Lenovo XClarity use similar hybrid methods — statistical models for
fleet-level insights and threshold rules for real-time individual alerts.
