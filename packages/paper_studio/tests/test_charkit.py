import json
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from paperstudio.charkit import JOINTS, build_character, paper_pose
from paperstudio.style import load

SPECS = sorted((Path(__file__).resolve().parents[1] / "characters" / "us_1770s").glob("*.json"))
# joint -> (child layer, parent layer) that must both cover the dot, so the rig finds it
PAIRS = {"neck": ("head", "torso"),
         "shoulder_l": ("upper_arm_l", "torso"), "shoulder_r": ("upper_arm_r", "torso"),
         "elbow_l": ("forearm_l", "upper_arm_l"), "elbow_r": ("forearm_r", "upper_arm_r"),
         "wrist_l": ("hand_l", "forearm_l"), "wrist_r": ("hand_r", "forearm_r"),
         "hip_l": ("thigh_l", "torso"), "hip_r": ("thigh_r", "torso"),
         "knee_l": ("shin_l", "thigh_l"), "knee_r": ("shin_r", "thigh_r"),
         "ankle_l": ("foot_l", "shin_l"), "ankle_r": ("foot_r", "shin_r")}


def test_six_characters_in_v1():
    ids = [json.loads(p.read_text())["id"] for p in SPECS]
    assert len(ids) >= 6 and len(set(ids)) == len(ids)


@pytest.mark.parametrize("spec_path", SPECS, ids=lambda p: p.stem)
def test_character_is_rig_ready(spec_path, tmp_path):
    spec = json.loads(spec_path.read_text())
    out = build_character(spec, tmp_path / spec["handle"], load())
    order = json.loads((out / "layers.json").read_text())["order"]
    for req in ("torso", "head", "eyes_open", "eyes_closed", "mouth_closed", "mouth_half", "mouth_open",
                "hand_r_fist", "hand_r_point"):
        assert req in order
    alpha = {n: np.asarray(Image.open(out / f"{n}.png").getchannel("A")) > 20 for n in order}
    for joint, (child, parent) in PAIRS.items():
        x, y = JOINTS[joint]
        assert alpha[child][y, x] and alpha[parent][y, x], (spec["handle"], joint)
    # feet on the ground line y=1900
    feet = alpha["foot_r"]
    assert abs(np.nonzero(feet.any(axis=1))[0].max() - 1900) <= 2
    meta = json.loads((out / "character.json").read_text())
    assert meta["profile"] == "humanoid.34.v1" and meta["style_pack"].startswith("paper_storybook@")


def test_paper_pose_renders(tmp_path):
    spec = json.loads(SPECS[0].read_text())
    out = build_character(spec, tmp_path / "c", load())
    im = paper_pose(out, load(), scale=0.25)
    assert im.getbbox() is not None
