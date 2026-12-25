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
