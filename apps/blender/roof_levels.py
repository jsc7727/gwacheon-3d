"""Bearing levels for stepped roofs in local ENU metres, shared by Blender and GIS."""
from functools import partial
import south_retail,bellarte,lecento,jw, megazone, prism, sangsang, urbanhub

PENDING = frozenset(south_retail.LEVELS)

LEVELS = {
    **south_retail.LEVELS,
    **lecento.LEVELS,
    **bellarte.LEVELS,
    'B_11711': (jw.LOW, jw.HIGH),
    'B_11853': (sangsang.LOW, sangsang.A_ROOF, sangsang.B_ROOF),
    'B_12292': (urbanhub.B2, urbanhub.PAVING, urbanhub.ROOF),
    'B_12412': (megazone.LOW, megazone.HIGH),
    **{k: (prism.LOW[k], prism.HIGH[k]) for k in prism.TOWERS},
}
AT = {
    **{k: partial(south_retail.level_at,k) for k in south_retail.LEVELS},
    **{k: partial(bellarte.level_at,k) for k in bellarte.LEVELS},
    **{k: partial(lecento.level_at,k) for k in lecento.LEVELS},
    'B_11711': jw.level_at,
    'B_11853': sangsang.level_at,
    'B_12292': urbanhub.level_at,
    'B_12412': megazone.level_at,
    **{k: partial(prism.level_at,k) for k in prism.TOWERS},
}
