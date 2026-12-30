"""A pose inicial, o contato e a volta ao chão seguem o estudo aprovado."""

import pytest

from config_setup import poses


@pytest.mark.parametrize("short,duration,contact", [(False, 5000, 2000), (True, 2000, 880)])
def test_touch(short, duration, contact):
    def at(ms):
        return poses.frame("companions", ms, short=short)

    rest = at(0)
    assert len(rest) == 128 * 96
    assert rest == at(duration - 1) == at(duration)
    assert rest != at(contact)
    assert at(contact)[62 * 128 + 60] != rest[62 * 128 + 60]
    assert len({at(t) for t in range(0, duration, 40)}) >= 20
    for x in (32, 68):
        assert at(contact)[85 * 128 + x] == rest[85 * 128 + x] != 0


def test_repertoire():
    from config_setup import duo

    sequences = []
    for scene in duo.SCENES:
        frames = tuple(poses.frame(scene, t, short=False) for t in range(0, 5000, 125))
        assert all(len(frame) == poses.SIZE and max(frame) < 20 for frame in frames)
        assert len(set(frames)) >= 5, scene
        assert frames not in sequences
        sequences.append(frames)
