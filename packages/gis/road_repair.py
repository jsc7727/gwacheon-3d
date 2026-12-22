"""Recover verified gaps from municipal polygons, in EPSG:5186.

The selected records and the independent road supports are documented in
road-repair.json. Centre lines are used to select and verify polygons only.
"""
import shapely as sh


# RDS_MAN_NO -> name, including the short branches joining the through roads.
ROUTES = {28:'가일1로', 30:'가일로', 60:'가일로', 61:'김영철길', 191:'가일로',
          192:'찬우물로', 200:'중앙로', 224:'찬우물로', 225:'찬우물로', 243:'가일로'}
JUNCTIONS = ((30,60),(30,61),(30,191),(30,192),(192,225))
CROSSINGS = (100418,100419,100421,100422,100425)
DATED = {33,37,40,42,1192,1203,1206,1207,1208,1220,1221,1222,1230,1231,1247,
         1248,1249,1250,1251,1255,1256,1257,1258,1260,1263,1264,1270,1278,1281}
# Only these four undated road records have been admitted. The last two
# are limited to the exact RW_SN=333 overlap, at two short junction seams.
UNDATED = {100620:30, 100472:28, 100465:28, 25010009:191}
SEAMS = {100465,25010009}


def _polygons(geometry):
    if geometry.geom_type == 'Polygon':
        yield geometry
    elif hasattr(geometry,'geoms'):
        for sub in geometry.geoms:
            yield from _polygons(sub)


def repair(records, road, extra, solid, window, segments):
    """Return new polygons only, plus a short JSON-serialisable audit."""
    existing = road.union(extra)
    lines = {r.RDS_MAN_NO: g.intersection(window) for r,g in segments
             if ROUTES.get(r.RDS_MAN_NO) == r.RN}
    assert lines.keys() == ROUTES.keys(), 'Missing or renamed road segment'
    axes = sh.union_all(list(lines.values()))
    missing = axes.difference(existing)
    width = {r.RW_SN:g.intersection(window) for r,g in records(15145195,'TL_SPRD_RW')
             if r.RW_SN in (333,581)}
    walks = sh.union_all([g for _,g in records(15129912,'RDL_SWAR_AS')]).intersection(window)
    median = sh.union_all([g for _,g in records(15129912,'RDL_MDST_AS')]).intersection(window)
    blocked = sh.union_all([solid,walks,median,width[581]])
    stripes = {r.FTR_IDN:g.intersection(window) for r,g in records(15129910,'TRL_PDCR_AS')
               if r.FTR_IDN in CROSSINGS}
    assert stripes.keys()==set(CROSSINGS)
    cross = sh.union_all(list(stripes.values()))
    source = {}
    for r,g in records(15129912,'RDL_RDAR_AS'):
        key = r.FTR_IDN
        if key not in DATED and key not in UNDATED:
            continue
        assert key not in source and r.FTR_CDE == 'AD004', key
        poly = g.intersection(window)
        if key in DATED:
            assert r.LOD_YMD == '20230217', key
            # Feature 33 connects the northern part of crossing 100418.
            assert poly.intersection(missing).length > .01 or poly.intersection(cross).area > .1, key
        else:
            assert not r.LOD_YMD, key
            supported = poly.intersection(width[333])
            assert supported.intersection(lines[UNDATED[key]].difference(existing)).length > .01, key
            if key in SEAMS:
                poly = supported
            else:
                assert supported.area > .9*poly.area, key
        source[key] = poly
    assert source.keys() == DATED | UNDATED.keys()
    patches = list(source.values())
    raw = sh.union_all(patches)
    # The municipal products differ by a fraction of a millimetre where the
    # two seam records meet. Close only the cracks also covered by RW 333,
    # without adding a buffered strip or changing any surveyed exterior.
    snapped = sh.union_all(patches, grid_size=.001)
    support = raw.union(snapped.intersection(width[333]))
    candidates = support.difference(blocked).difference(existing)
    accepted = [p for p in _polygons(candidates) if p.area>.1 and
                (p.intersection(axes).length>.01 or p.intersection(cross).area>.1)]
    addition = sh.union_all(accepted)
    final = existing.union(addition)
    assert addition.is_valid and not addition.is_empty
    assert addition.intersection(blocked).area < 1.e-6
    assert addition.intersection(existing).area < 1.e-6
    assert addition.difference(raw.union(width[333])).area < 1.e-6
    assert axes.difference(final).length < .001
    for a,b in JUNCTIONS:
        critical = lines[a].intersection(lines[b])
        assert not critical.is_empty and addition.covers(critical), (a,b)
    for key,p in stripes.items():
        assert p.difference(final).area < .001, key
    return addition, {
        'sources':['15129912/RDL_RDAR_AS','15145195/TL_SPRD_RW/333'],
        'addedAreaM2':round(addition.area,4),
        'addedParts':len(accepted),
        'roadRecords':len(source),
        'datedRecords':len(DATED),
        'undatedRecords':sorted(UNDATED),
        'restoredAxisM':round(missing.length,3),
        'restoredJunctions':[list(pair) for pair in JUNCTIONS],
        'crossingIDs':list(CROSSINGS),
        'centrelineIDs':sorted(ROUTES),
        'widthSeamsM2':round(addition.difference(raw).area,6),
    }

