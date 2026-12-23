# ROGII · Wellbore Geology Prediction

**Silver · 85th of 6,125 · 7.545 final RMSE · 2026**

I led **MMH**, a five-person team, and submitted the run that earned our [final ranking](https://www.kaggle.com/competitions/rogii-wellbore-geology-prediction/leaderboard). We had to track where a horizontal well sat within layers of rock. The first stretch of each well came with known geological positions, called TVT. We predicted TVT for every remaining measurement.

[Our team’s original write-up by SpeedSci](https://www.kaggle.com/competitions/rogii-wellbore-geology-prediction/writeups/85th-place-physics-aware-lightgbm-with-test-time) · [Python implementation](wellbore.py) · [Tests](test_wellbore.py)

## When two layers look alike

A gamma-ray log records a signal along the well. A second log, from a reference well, shows how that signal changes through the layers. A strong match can still be wrong if the same pattern occurs at several depths.

We kept several possible paths alive. A particle filter tracked candidate positions against the reference signal. Other paths followed the local tilt of the rock or drew on nearby wells. We gave LightGBM both the estimates and measures of how much they disagreed. A narrow cluster of candidates carries different information from two plausible paths far apart.

One detail mattered when borrowing from neighbors. Each well can use a different reference level. We added the vertical coordinate `Z` to TVT and measured the **change** in that sum along each neighboring well, starting near our last known point. A constant offset cancels in the subtraction. We transferred the weighted change to our own starting point, then subtracted our local `Z`. The current well was always excluded from its own neighborhood.

## From paths to a forecast

We trained LightGBM to predict the change from the last known TVT. We grouped rows by well for ten-fold validation because adjacent rows from the same well share much of their signal. The final tree ensemble averaged two seeds per fold, giving **20 models and 286 input features**.

1. **Smooth each well.** We combined a robust polynomial fit with Savitzky–Golay smoothing in structural coordinates. The smoothing weight grew as we moved away from the boundary. Five distance bands controlled a further adjustment toward or away from specific candidate paths.
2. **Measure local bias.** For wells with at least 50 known rows, we hid the last 40% of those values, rebuilt the features and predicted that stretch. We gave errors near the boundary more weight, clipped each well’s average error to ±8 feet, then matched the overall magnitude of these offsets to that of ordinary means.
3. **Blend the paths.** We subtracted 86% of the estimated bias from the tree predictions. The final mix gave 70% to this calibrated path and 30% to a separate consensus of geological estimates. That consensus reduced the influence of paths far from their peers.

## The public score picked the wrong direction

The [competition metric](https://www.kaggle.com/competitions/rogii-wellbore-geology-prediction/overview/description) was root mean squared error over all scored rows. Lower is better. These are three runs from my submission history with different strengths for the distance-based adjustment.

| Adjustment multiplier | Public RMSE | Private RMSE |
| --- | ---: | ---: |
| 0.5 | 6.242 | 7.543 |
| **1.5 · medal result** | **6.054** | **7.545** |
| 2.4 | 5.991 | 7.659 |

Turning the multiplier up from 1.5 to 2.4 cut public error by 0.063 but increased private error by 0.114. The private scores became available after the deadline. My takeaway was to check sensitivity across entire held-out wells before trusting a small improvement on one leaderboard split.

## Run the reconstruction

The [CPU example](wellbore.py) trains one small LightGBM model and holds out every fourth well. It excludes the held-out wells from both training and the pool of neighbors. Run these commands in this directory with Python 3.10 to 3.12 in a clean environment.

```bash
python3 -m pip install -r requirements.txt
python3 wellbore.py
python3 wellbore.py --scale 2.4
python3 -m unittest discover -v
```

The example generates 12 synthetic wells and prints pooled errors for the tree path, the geological consensus and the calibrated blend. It uses four simplified candidates, a flat-layer reference for the distance adjustment, rounded confidence thresholds and shorter smoothing windows. These scores illustrate the mechanics. Reproducing the leaderboard would require the original feature builders, trained models and Kaggle’s hidden wells.

To evaluate a small subset of the [competition training data](https://www.kaggle.com/competitions/rogii-wellbore-geology-prediction/data), point the loader to the folder containing paired `*__horizontal_well.csv` and `*__typewell.csv` files.

```bash
python3 wellbore.py --train-dir /path/to/train --wells 12
```

I checked this loader on six real training wells. Four supplied the training data and two supplied 9,393 held-out rows. This small run verified the input format and evaluation path. It is too small to estimate performance on new wells.

The loader takes the first pairs in filename order. It expects increasing measured depth, full training labels and a contiguous known prefix. The [tests](test_wellbore.py) use generated CSV pairs and verify that a constant shift in a neighbor’s reference level leaves the prediction unchanged.
