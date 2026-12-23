"""Small CPU reconstruction of the ROGII solution. Labels stay outside the input well."""
import argparse
from dataclasses import dataclass, replace
from pathlib import Path

import lightgbm as lgb
import numpy as np
from scipy.signal import savgol_filter
from scipy.spatial import cKDTree


@dataclass(frozen=True)
class Well:
    name: str
    md: np.ndarray
    xy: np.ndarray
    z: np.ndarray
    gamma: np.ndarray
    prefix: np.ndarray
    ref_depth: np.ndarray
    ref_gamma: np.ndarray

    @property
    def cut(self):
        return len(self.prefix)


def synthetic(index):
    rng = np.random.default_rng(index)
    md = np.arange(240) * 5.0
    xy = np.column_stack((md, np.full(len(md), index * 35.0)))
    z = -2000 + 5 * np.sin(md / 100 + index)
    surface = 0.012 * md + 4 * np.sin(md / 220 + index / 8) + rng.normal(0, 0.002) * md
    tvt = surface - z + rng.uniform(-35, 35)
    ref = np.linspace(1900, 2100, 801)
    log = 80 + 20 * np.sin(ref / 3) + 10 * np.cos(ref / 1.7)
    gamma = np.interp(tvt, ref, log) + rng.normal(0, 6, len(md))
    gamma[rng.random(len(md)) < 0.15] = np.nan
    well = Well(f"demo-{index}", md, xy, z, gamma, tvt[:100].copy(), ref, log)
    return well, tvt


def read_pair(file):
    """Read one training well and its reference log from the same directory."""
    name = file.name.removesuffix("__horizontal_well.csv")

    def read(path):
        return np.genfromtxt(path, delimiter=",", names=True, ndmin=1, encoding="utf-8-sig")

    h = read(file)
    ref = read(file.with_name(name + "__typewell.csv"))
    good = np.isfinite(ref["TVT"]) & np.isfinite(ref["GR"])
    depth, first = np.unique(ref["TVT"][good], return_index=True)
    visible = np.isfinite(h["TVT_input"])
    n = visible.sum()
    if not (10 <= n < len(h) and visible[:n].all() and len(depth) >= 2):
        raise ValueError(f"{name} requires a known prefix, hidden tail and reference log")
    xyz = np.column_stack((h["X"], h["Y"], h["Z"]))
    if (not np.isfinite(xyz).all() or not np.isfinite(h["TVT"]).all()
            or not np.isfinite(h["MD"]).all() or np.any(np.diff(h["MD"]) <= 0)):
        raise ValueError(f"{name} requires finite coordinates, labels and increasing MD")
    well = Well(name, h["MD"], xyz[:, :2], h["Z"], h["GR"], h["TVT_input"][:n],
                depth, ref["GR"][good][first])
    return well, h["TVT"]


def structure(well, donors):
    """Transfer within-donor changes of TVT + Z, cancelling arbitrary reference levels."""
    k = well.cut
    shifts, weights = [], []
    for other, labels in donors:
        if other.name == well.name:
            continue
        distance, idx = cKDTree(other.xy).query(well.xy[k - 1:])
        elevation = labels[idx] + other.z[idx]
        shifts.append(elevation[1:] - elevation[0])
        weights.append(1 / (150**2 + distance[0]**2 + distance[1:]**2))
    if not weights:
        raise ValueError("Provide at least one other training well")
    mean = np.average(shifts, axis=0, weights=weights)
    spread = np.sqrt(np.average((shifts - mean)**2, axis=0, weights=weights))
    return mean + well.z[k - 1] - well.z[k:], spread


def track(well, drift):
    """Propagate candidate TVT positions and resample using the reference gamma ray."""
    rng = np.random.default_rng(42)
    positions = np.full(96, float(well.prefix[-1]))
    means, widths = [], []
    for i, step in enumerate(np.diff(drift, prepend=0), start=well.cut):
        positions += step + rng.normal(0, 0.35, len(positions))
        if np.isfinite(well.gamma[i]):
            expected = np.interp(positions, well.ref_depth, well.ref_gamma)
            weights = 1 / (1 + ((expected - well.gamma[i]) / 10)**2)
            positions = rng.choice(positions, len(positions), p=weights / weights.sum())
        means.append(positions.mean() - well.prefix[-1])
        widths.append(positions.std())
    return np.array(means), np.array(widths)


def features(well, donors):
    k = well.cut
    distance = well.md[k:] - well.md[k - 1]
    flat = well.z[k - 1] - well.z[k:]
    slope = np.median((np.diff(well.prefix) + np.diff(well.z[:k]))[-30:]
                      / np.diff(well.md[:k])[-30:])
    tilted = flat + slope * distance
    nearby, spread = structure(well, donors)
    particle, uncertainty = track(well, tilted)
    paths = np.column_stack((flat, tilted, nearby, particle))
    center = np.median(paths, axis=1)
    x = np.column_stack((paths, center, paths.std(axis=1), spread, uncertainty,
                         distance, np.isnan(well.gamma[k:]), nearby - center))
    # Compact robust consensus. Downweight candidates far from the local median.
    scale = np.maximum(1, np.median(abs(paths - center[:, None]), axis=1))
    u = (paths - center[:, None]) / (3 * scale[:, None])
    weights = np.maximum(0, 1 - u**2)**2
    physics = np.sum(paths * weights, axis=1) / weights.sum(axis=1)
    return x, physics


def smooth(delta, z, distance):
    """Smooth in structural coordinates and taper the adjustment near the boundary."""
    if len(delta) < 50:
        return delta.copy()
    surface = delta + z
    x = 2 * (distance - distance.min()) / np.ptp(distance) - 1
    weight = np.ones_like(x)
    for _ in range(4):
        fit = np.polyval(np.polyfit(x, surface, 6, w=weight), x)
        err = surface - fit
        scale = np.median(abs(err - np.median(err))) + 1e-6
        weight = 1 / np.sqrt(1 + (err / (3 * scale))**2)
    window = min(401, 2 * (len(delta) // 4) + 1)
    target = (fit + savgol_filter(surface, window, 2)) / 2
    return delta + 0.8 * np.clip((distance - 100) / 400, 0, 1) * (target - surface)


def adjust_horizon(delta, distance, reference, particle, width, scale):
    """Apply the two signed adjustments sequentially, with a confidence gate."""
    band = np.searchsorted([500, 1000, 1500, 2000], distance, side="right")
    away = np.array([0.10, 0.16, 0.16, 0.16, 0.16])[band]
    toward = np.array([0.30, 0.40, 0.35, 0.20, 0.30])[band]
    limit = np.array([0.187, 0.291, 0.697, 1.000, 0.918])[band]
    shifted = delta + scale * away * (delta - reference)
    confident = width <= limit
    return shifted + scale * toward * np.where(confident, particle - shifted, 0.0)


def fit_model(training):
    rows, targets = [], []
    for well, labels in training:
        rows.append(features(well, training)[0])
        targets.append(labels[well.cut:] - well.prefix[-1])
    data = lgb.Dataset(np.vstack(rows), label=np.concatenate(targets))
    return lgb.train(dict(objective="regression", num_leaves=15, learning_rate=0.07,
                          num_threads=1, verbosity=-1, seed=7), data, num_boost_round=100)


def estimate(model, well, donors, scale):
    x, physics = features(well, donors)
    flat, _, _, particle, _, _, _, width, distance, *_ = x.T
    delta = smooth(model.predict(x, num_threads=1), well.z[well.cut:], distance)
    # The flat path stands in for the full structural projection.
    delta = adjust_horizon(delta, distance, flat, particle, width, scale)
    return well.prefix[-1] + delta, well.prefix[-1] + physics


def replay(model, well, donors, scale=1.5):
    """Rebuild features with the last 40 percent of observed TVT hidden."""
    if well.cut < 50:
        return 0.0, 0.0
    n = int(0.4 * well.cut)
    masked = replace(well, prefix=well.prefix[:-n])
    tree, _ = estimate(model, masked, donors, scale)
    errors = tree[:n] - well.prefix[-n:]
    weighted = np.average(errors, weights=np.linspace(0.1, 1, n))
    return np.clip([weighted, errors.mean()], -8, 8)


def normalized_bias(errors):
    """Match the RMS magnitude of the weighted offsets to the flat offsets."""
    weighted, flat = np.asarray(errors, dtype=float).T
    length = np.linalg.norm(weighted)
    return weighted * (np.linalg.norm(flat) / length) if length > 1e-9 else weighted


def predict(training, wells, scale=1.5):
    if {w.name for w, _ in training} & {w.name for w in wells}:
        raise ValueError("Hold out entire wells from both the model and donor pool")
    model = fit_model(training)
    biases = normalized_bias([replay(model, well, training, scale) for well in wells])
    output = []
    for well, bias in zip(wells, biases):
        tree, physics = estimate(model, well, training, scale)
        blend = 0.70 * (tree - 0.86 * bias) + 0.30 * physics
        output.append(np.column_stack((tree, physics, blend)))
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--train-dir", type=Path, help="directory containing paired training CSVs")
    parser.add_argument("--wells", type=int, default=12)
    parser.add_argument("--scale", type=float, default=1.5, help="horizon adjustment multiplier")
    opts = parser.parse_args()
    if opts.wells < 4:
        parser.error("Use at least four wells")
    if opts.train_dir:
        files = sorted(opts.train_dir.glob("*__horizontal_well.csv"))[:opts.wells]
        if len(files) < opts.wells:
            parser.error("Too few well pairs in the supplied directory")
        pairs = [read_pair(path) for path in files]
        print("Local training data subset")
    else:
        pairs = [synthetic(i) for i in range(opts.wells)]
        print("Synthetic data")
    # Keep every fourth well and its labels out of the donor pool and tree fit.
    test = pairs[::4]
    train = [pair for i, pair in enumerate(pairs) if i % 4]
    predictions = predict(train, [well for well, _ in test], opts.scale)
    truth = np.concatenate([labels[well.cut:] for well, labels in test])
    scores = np.sqrt(np.mean((np.vstack(predictions) - truth[:, None])**2, axis=0))
    print(f"{len(train)} training wells, {len(test)} held out, {len(truth)} scored rows")
    for title, score in zip(("Tree path", "Path consensus", "Calibrated blend"), scores):
        print(f"{title:<20} RMSE {score:.4f}")


if __name__ == "__main__":
    main()
