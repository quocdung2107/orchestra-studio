from paperstudio.episode.mapview import LON0, MW, project


def test_world_map_covers_the_atlantic_and_europe():
    vx, _ = project(-76.8, 37.2)  # Jamestown
    lx, _ = project(-0.12, 51.5)  # London
    bx, _ = project(-160.0, 64.0)  # Alaska (the original map's subject)
    assert 0 < bx < vx < lx < MW  # one continuous strip, Pacific-centred, Europe east of Virginia


def test_longitudes_east_of_greenwich_do_not_wrap_to_the_left_edge():
    gx, _ = project(0.37, 51.44)
    assert gx > project(LON0 + 1, 0)[0]
    assert gx > MW * 0.5


def test_view_box_stays_on_the_map():
    from paperstudio.episode import mapview as m
    for lon in range(-180, 181, 15):
        for lat in range(-60, 86, 15):
            for z in (1.0, 1.55, 3.0, 8.0):
                x0, y0, vw, vh = m.PaperMap.view(m.project(lon, lat), z)
                assert x0 >= 0 and y0 >= 0
                assert x0 + vw <= m.MW + 1e-6 and y0 + vh <= m.MH + 1e-6


def test_map_is_not_squashed():
    from paperstudio.episode import mapview as m
    x0, y0 = m.project(-90, 0)
    x1, _ = m.project(-89, 0)
    _, y1 = m.project(-90, 1)
    assert abs(abs(y1 - y0) / abs(x1 - x0) - 1) < 0.05  # Miller is ~conformal at the equator
