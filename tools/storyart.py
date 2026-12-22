"""English chapter card OBJ tiles in env_eyecatch.dat."""
import cardlabels
import cardlayout
from cardcredits import credits
from interface import overridden_sections


def writes(files):
    if "chapters" in overridden_sections():
        return {}
    env = files[975]
    assert len(env) == 0x1f94c
    out = credits(files)
    for part in (cardlabels.writes(env), cardlayout.env_writes(env)):
        for offset, data in part.items():
            assert (975, offset) not in out
            out[975, offset] = data
    spans = sorted((o, o + len(d)) for (_, o), d in out.items())
    assert all(a[1] <= b[0] for a, b in zip(spans, spans[1:]))
    return out
