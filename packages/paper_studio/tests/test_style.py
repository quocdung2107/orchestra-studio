import numpy as np
from PIL import Image

from paperstudio import paper
from paperstudio.style import contrast, hex_rgb, load


def test_pack_loads_and_text_is_readable():
    s = load()
    assert s.color("rust") == hex_rgb("#C26639")
    assert s.color("british_red") == hex_rgb("#A8423A")
    for fg, bg, ratio in s.text_checks():
        assert ratio >= 4.5, (fg, bg, ratio)


def test_contrast_extremes():
    assert round(contrast((0, 0, 0), (255, 255, 255)), 1) == 21.0


def _square():
    im = Image.new("RGBA", (120, 80), (0, 0, 0, 0))
    im.paste((194, 102, 57, 255), (20, 20, 100, 60))
    return im


def test_paperize_is_deterministic_per_seed():
    s = load()
    a = np.asarray(paper.paperize(_square(), s, seed=5)[0])
    b = np.asarray(paper.paperize(_square(), s, seed=5)[0])
    c = np.asarray(paper.paperize(_square(), s, seed=6)[0])
    assert np.array_equal(a, b)
    assert not np.array_equal(a, c)


def test_torn_edge_never_shows_black():
    s = load()
    out, _ = paper.paperize(_square(), s, seed=1, shadow=False)
    arr = np.asarray(out).astype(float)
    edge = (arr[..., 3] > 40) & (arr[..., 3] < 255)
    assert edge.any()
    # edge pixels keep the piece's colour (rust), not the black of the empty canvas
    assert arr[edge][:, 0].mean() > 150


def test_thin_piece_keeps_its_shape():
    s = load()
    mast = Image.new("RGBA", (8, 200), (91, 55, 39, 255))
    out, _ = paper.paperize(mast, s, seed=2, shadow=False, roughness=0.3)
    a = np.asarray(out)[..., 3]
    rows = (a > 128).any(axis=1)
    assert rows.sum() >= 190  # no gaps along the mast
