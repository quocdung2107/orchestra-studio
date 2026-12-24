from paperstudio.episode.camera import MARGIN, Camera
from paperstudio.episode.kit import W


def test_keep_box_is_never_cropped_even_on_a_hard_push_in():
    lines = [(0.0, 4.0, "tense"), (4.0, 8.0, "wonder"), (8.0, 12.0, "grave")]
    cam = Camera(lines, [(300, 300)], 12.0, impacts=[5.0], max_zoom=1.45)
    box = (W - 236, 254, W - 74, 860)  # a gauge on the far right, focus on the far left
    cam.keep(3.0, 10.0, box)
    for k in range(121):
        t = k * 0.1
        assert cam.violations(t) == [], t
        x0, _y0, z = cam.viewport(t)
        if 3.0 <= t <= 10.0:
            assert x0 + W / z >= min(W, box[2] + MARGIN * W) - 1


def test_camera_is_free_when_nothing_must_be_kept():
    cam = Camera([(0.0, 4.0, "tense")], [(300, 300)], 4.0)
    assert cam.viewport(3.0)[2] > 1.3
    assert cam.violations(3.0) == []
