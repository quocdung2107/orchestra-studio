from paperstudio.episode.scenes import SCENES
from paperstudio.episode.templates import TEMPLATES


def test_template_kinds_do_not_shadow_bespoke_scenes():
    # render.py merges {**SCENES, **TEMPLATES}; a shared key would silently replace an older episode's scene
    assert not set(SCENES) & set(TEMPLATES)
