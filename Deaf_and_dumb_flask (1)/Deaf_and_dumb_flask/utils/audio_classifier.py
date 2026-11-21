import os
os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")

import json
import numpy as np
import librosa
import tensorflow as tf
from config import OUTPUT_DIR, CONFIG_NAME, CONFIDENCE_THRESHOLD


class AudioClassifier:
    def __init__(self):
        cfg_path = os.path.join(OUTPUT_DIR, CONFIG_NAME)
        if not os.path.isfile(cfg_path):
            raise FileNotFoundError(
                f"config.json not found in {OUTPUT_DIR}.\n"
                "Copy your trained blind_assist_outputs/ folder here."
            )
        with open(cfg_path, "r") as f:
            self.cfg = json.load(f)
        self.model = tf.keras.models.load_model(
            os.path.join(OUTPUT_DIR, self.cfg["model_file"]), compile=False
        )
        self.classes = [c.replace("_", " ") for c in self.cfg["classes"]]

    # ---------- preprocessing ----------
    @staticmethod
    def _peak_norm(y):
        p = float(np.max(np.abs(y))) if len(y) else 0.0
        return y / p if p > 1e-6 else y

    def _split_windows(self, y):
        cfg = self.cfg
        win = int(cfg["duration"] * cfg["sr"])
        step = int(cfg["eval_step"] * cfg["sr"])
        if len(y) <= win:
            return [np.pad(y, (0, win - len(y)))], [0]
        starts = list(range(0, len(y) - win + 1, step))
        if starts[-1] + win < len(y):
            starts.append(len(y) - win)
        return [y[s:s + win] for s in starts], starts

    def _log_mel(self, seg):
        cfg = self.cfg
        seg = self._peak_norm(seg)
        S = librosa.feature.melspectrogram(
            y=seg, sr=cfg["sr"], n_fft=cfg["n_fft"],
            hop_length=cfg["hop_length"], n_mels=cfg["n_mels"],
            fmin=cfg["fmin"], fmax=cfg["fmax"], power=2.0
        )
        S = librosa.power_to_db(S, ref=1.0, top_db=80.0).astype(np.float32)
        n = cfg["n_frames"]
        if S.shape[1] < n:
            S = np.pad(S, ((0, 0), (0, n - S.shape[1])),
                       constant_values=S.min())
        return S[:, :n]

    # ---------- public ----------
    def predict_waveform(self, y):
        segs, starts = self._split_windows(y)
        X = np.stack([self._log_mel(s) for s in segs])
        X = (X - self.cfg["mean"]) / (self.cfg["std"] + 1e-8)
        X = X[..., np.newaxis].astype(np.float32)
        probs = self.model.predict(X, verbose=0)
        return probs.mean(axis=0), probs, starts

    def predict_file(self, path):
        y, _ = librosa.load(path, sr=self.cfg["sr"], mono=True)
        return self.predict_waveform(y)

    def summary(self, mean_probs):
        order = np.argsort(mean_probs)[::-1]
        best = int(order[0])
        conf = float(mean_probs[best])
        label = self.classes[best]
        if conf < CONFIDENCE_THRESHOLD:
            label = f"Uncertain (closest: {self.classes[best]})"
        return label, conf, order
