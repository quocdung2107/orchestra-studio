import json
from pathlib import Path

import numpy as np
from PIL import Image

from paperstudio.charkit import build_character
from paperstudio.motion import GROUND, PaperRig, Pose, curve
from paperstudio.style import load

SPEC = Path(__file__).resolve().parents[1] / "characters" / "us_1770s" / "colonist-worker.json"


def test_curve_eases_and_holds_ends():
    k = [[0, 0, "linear"], [1, 10, "ease"], [2, 20]]
    assert curve(k, -1) == 0 and curve(k, 3) == 20
    assert curve(k, 0.5) == 5
    assert 14 < curve(k, 1.5) < 16 and curve(k, 1.1) < 11.1  # ease starts slowly


def test_feet_stay_planted_in_a_crouch(tmp_path):
    out = build_character(json.loads(SPEC.read_text()), tmp_path / "c", load())
    rig = PaperRig(out, load(), 0.1)
    crouch = Pose(rot={"thigh_l": -58, "thigh_r": -64, "shin_l": 100, "shin_r": 106})
    w = rig.world(crouch)
    lows = [(w[p.slot] @ p.foot_pts)[1].max() for p in rig.pieces if p.foot_pts is not None]
    assert abs(max(lows) - GROUND) < 1e-6
    frame = Image.new("RGBA", (300, 300))
    rig.draw(frame, crouch, (150, 280))
    assert np.asarray(frame)[..., 3].any()
