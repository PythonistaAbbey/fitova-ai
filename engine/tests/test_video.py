import cv2
import numpy as np
import pytest

from fitova_engine.pipeline.video import annotate_metrics, drop_redundant, probe, sample_frames


@pytest.fixture
def video(tmp_path):
    p = str(tmp_path / "v.avi")
    w = cv2.VideoWriter(p, cv2.VideoWriter_fourcc(*"MJPG"), 20.0, (320, 240))
    rng = np.random.default_rng(0)
    still = rng.integers(0, 255, (240, 320, 3), dtype=np.uint8)
    for i in range(40):
        frame = still if i < 20 else np.roll(still, 7 * (i - 19), axis=1)
        w.write(frame)
    w.release()
    return p


def test_probe_and_sampling(video):
    info = probe(video)
    assert info.width == 320 and info.height == 240 and info.frame_count == 40
    frames = list(sample_frames(video, target_fps=4.0))
    assert len(frames) == 8
    annotate_metrics(frames)
    assert all(f.metrics.sharpness > 0 for f in frames)
    kept = drop_redundant(frames)
    assert 4 <= len(kept) < len(frames)  # static first second collapses


def test_rejects_non_video(tmp_path):
    p = tmp_path / "x.mp4"
    p.write_bytes(b"not a video")
    with pytest.raises(ValueError):
        probe(str(p))
