"""Validate one exported GLB without executing Blender. Run from packages/gis.

  uv run --locked test_galhyeon_section.py --revision r1
  uv run --locked test_galhyeon_section.py --revision r2
  uv run --locked test_galhyeon_section.py --folder /path/to/copy --report /tmp/report.json

The models are independent studies without geographic placement or as-built measurements.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import struct

import numpy as np

GIS = Path(__file__).resolve().parent
ARCHIVE = GIS.parents[1] / "apps/blender/review-queue/infrastructure/galhyeon-section"
PDF_SHA = "ea79779c985bb3af02da61f7d29d96e02700ff9b6b118a6a56397d6cfe0a9f8d"
PHOTO_SHA = "90e2b909a259b9ac7045cdc4248a4e419a3eeae33a4bcdb6afd322bf350b9a9e"


def check(condition, label):
    if not condition:
        raise ValueError(label)


def close(actual, expected, label, tolerance=1e-5):
    if not np.allclose(actual, expected, atol=tolerance, rtol=0):
        raise ValueError(f"{label}: {actual} != {expected}")


def read_glb(raw):
    """Only the static, uncompressed, flat scene layout of this archived export."""
    check(struct.unpack_from("<4sII", raw) == (b"glTF", 2, len(raw)), "GLB header")
    size, kind = struct.unpack_from("<I4s", raw, 12)
    check(kind == b"JSON" and size % 4 == 0, "JSON chunk")
    doc = json.loads(raw[20:20 + size])
    length, kind = struct.unpack_from("<I4s", raw, 20 + size)
    buf = memoryview(raw)[28 + size:]
    spec, = doc["buffers"]
    check(kind == b"BIN\0" and len(buf) == length and length % 4 == 0
          and 0 <= length - spec["byteLength"] < 4 and "uri" not in spec, "BIN chunk")
    check(doc["asset"]["version"] == "2.0" and doc["scene"] == 0 and len(doc["scenes"]) == 1
          and not any(doc.get(k) for k in ("skins", "animations", "extensionsRequired")), "static scene")
    count = len(doc["nodes"])
    check(sorted(doc["scenes"][0]["nodes"]) == list(range(count))
          and sorted(n["mesh"] for n in doc["nodes"]) == list(range(len(doc["meshes"]))), "node graph")

    def data(index, vector):
        a = doc["accessors"][index]
        v = doc["bufferViews"][a["bufferView"]]
        dtype = np.dtype({5121: "u1", 5123: "<u2", 5125: "<u4", 5126: "<f4"}[a["componentType"]])
        n = a["count"]
        width = 3 if vector else 1
        size = width * dtype.itemsize
        offset = a.get("byteOffset", 0)
        start = v.get("byteOffset", 0)
        check(a["type"] == ("VEC3" if vector else "SCALAR") and (dtype.kind == "f") == vector
              and not a.get("normalized") and "sparse" not in a and v["buffer"] == 0
              and v.get("byteStride", size) == size and n > 0 and offset >= 0 and start >= 0
              and offset + size * n <= v["byteLength"] and start + v["byteLength"] <= spec["byteLength"],
              f"accessor {index}")
        values = np.frombuffer(buf, dtype, n * width, start + offset).reshape(-1, 3)
        if not vector:
            return values
        check(np.isfinite(values).all(), f"non-finite accessor {index}")
        if "min" in a or "max" in a:
            close([values.min(0), values.max(0)], [a["min"], a["max"]], f"bounds {index}")
        # GLB +Y up, -Z toward Seongnam. Return local right / forward / up in metres.
        return values[:, [0, 2, 1]].astype(float) * [1, -1, 1]

    return doc, data


def solids(name, triangles, normal, counts):
    """Split contiguous closed prisms before welding coincident contact faces.
    The archived Blender exporter preserves each prism's triangle run even when
    vertex normals split its corners. A reordered export needs a new check.
    """
    ids, seen, opened = {}, set(), set()
    sizes = {"Slots_Shadow": (6,), "Gusset_Zinc": (8, 10), "WebPlates_Zinc": (12,)}.get(
        name.partition("_")[2], (8, 40))
    start = 0
    for end, face in enumerate(triangles.tolist(), 1):
        a, b, c = (ids.setdefault(tuple(v), len(ids)) for v in face)
        for edge in ((a, b), (b, c), (c, a)):
            check(edge not in seen, f"{name} repeated oriented edge at {end}")
            seen.add(edge)
            if edge[::-1] in opened:
                opened.remove(edge[::-1])
            else:
                opened.add(edge)
        if not opened:
            check(len(ids) in sizes and end - start == 2 * len(ids) - 4, f"{name} prism topology")
            points = np.asarray(list(ids))
            outward = triangles[start:end, 0] - points.mean(0)
            check((np.einsum("ij,ij->i", normal[start:end], outward) > 0).all(), f"{name} inward face")
            counts[len(ids)] += 1
            yield [points.min(0), points.max(0)]
            start = end
            ids.clear()
            seen.clear()
    check(start == len(triangles), f"{name} open prism")


def expected_counts(ref, revision):
    n, bays = ref["segments"], ref["bays"]
    frames = bays+1
    parts = dict(Barrier_Concrete=2, Barrier_Steel=1, Conduits_Joint=24*frames,
                 Conduits_Zinc=6*frames, Deck_Slab=2, Eave_Joint=1, Eave_Steel=1, Eave_Zinc=2,
                 Purlins_Joint=n//2+1, RoofEdge_Steel=2)
    if revision == "r1":
        parts.update(Support_Joint=8, Support_Steel=4, Support_Zinc=13, Wall_Pane=5, Wall_Steel=5,
                     Conduits_Steel=2, Hydrant_Red=1, Hydrant_Joint=1, Hydrant_Steel=1,
                     Markings_Amber=1, Markings_Paint=2*bays+1, Pavement_Asphalt=2, Purlins_Steel=n//2+1)
        frame = dict(Joint=8, Steel=n+8, Zinc=2*n+6)
        roof = "Pane"
        for i in range(1, 4):
            for mat, count in (("Case", 1), ("Diode", 1024), ("Joint", 1),
                               ("Screen", 4), ("Steel", 2), ("Zinc", 1)):
                parts[f"LCS_{i}_{mat}"] = count
    else:
        cycles = ref["jointCycles"]
        plates = bays*ref["slotCourses"]
        parts.update(Expansion_Zinc=10*cycles, Expansion_Steel=2*cycles, Expansion_Joint=2,
                     Expansion_Concrete=4, Pavement_Asphalt=4, Markings_Amber=2, Markings_Paint=2*bays+2,
                     MedianWall_Cobalt=4, MedianWall_Ice=4, MedianWall_Charcoal=1, MedianWall_Steel=11,
                     MedianWall_Pane=3*bays, MedianRail_Zinc=1, Plate_Sky=4*bays, Plate_Grey=plates-4*bays,
                     Plate_Zinc=plates, Slots_Shadow=plates*ref["slotCols"]*ref["slotRows"],
                     Gusset_Zinc=3*frames, Gusset_Steel=4*frames, Splice_Charcoal=frames, Splice_Steel=10*frames,
                     WebPlates_Steel=6*frames, WebPlates_Zinc=72*frames, CableLadder_Steel=4,
                     CableLadder_Charcoal=2*(8*bays+1), CableLadder_Zinc=2*frames,
                     Tray_Steel=1, Tray_Zinc=2, Tray_Charcoal=frames, Purlins_Charcoal=n//2+1)
        frame = dict(Joint=8, Steel=2, Zinc=3, Charcoal=3*n+9)
        roof = "Opal"
    for k in range(frames):
        for mat, count in frame.items():
            parts[f"Frame_{k}_{mat}"] = count
        if k < bays:
            parts[f"Roof_{k}_{roof}"] = n
    result = {"Median_Concrete": 1, "Median_Steel": 1}
    result.update({side+"_"+key: value for side in ("Anyang", "Seongnam") for key, value in parts.items()})
    return result


def geometry(raw, meta):
    doc, data = read_glb(raw)
    revision = meta.get("revision", "r1")
    ref = meta["editableIllustration"]
    palette = meta["visualPaletteLinear"]
    source = "2024-04 LCS-002 / LCS-003" if revision == "r1" else "2024-04 LCS-003 / Gwacheon 2025-05-29 photo 1-2"
    inventory = expected_counts(ref, revision)
    materials = [m["name"] for m in doc["materials"]]
    check(sorted(materials) == sorted({"GH_"+name.rsplit("_", 1)[1] for name in inventory}), "material list")
    for mat in doc["materials"]:
        label = mat["name"][3:]
        pbr = mat["pbrMetallicRoughness"]
        close([*pbr["baseColorFactor"][:3], pbr["metallicFactor"], pbr["roughnessFactor"]],
              palette[label], label)
        alpha = {"Pane": ref["glazingAlpha"], "Opal": ref.get("roofAlpha")}.get(label, 1)
        close(pbr["baseColorFactor"][3], alpha, label)
        check(mat.get("alphaMode", "OPAQUE") == ("BLEND" if alpha < 1 else "OPAQUE"), label)
        close(mat.get("emissiveFactor", [0]*3), 0, label)
    boxes, vertices, counts = {}, {}, Counter()
    minimum_area, minimum_dot = np.inf, 1.
    total = 0
    for node in doc["nodes"]:
        name = node["name"]
        mesh = doc["meshes"][node["mesh"]]
        check(name not in boxes and mesh["name"] == name and set(node) == {"name", "extras", "mesh"}
              and node["extras"]["source"] == source and node["extras"].get("revision", "r1") == revision
              and node["extras"]["scope"] == "standalone design reference with illustrative dimensions", name)
        primitive, = mesh["primitives"]
        check(primitive.get("mode", 4) == 4 and "targets" not in primitive
              and materials[primitive["material"]] == "GH_"+name.rsplit("_", 1)[1], name)
        attr = primitive["attributes"]
        pos, normals = data(attr["POSITION"], True), data(attr["NORMAL"], True)
        # Blender can reuse an index accessor across meshes. Count triangles by instances.
        indices = data(primitive["indices"], False)
        check(len(pos) == len(normals) and indices.max() < len(pos)
              and len(np.unique(indices)) == len(pos), f"{name} indices")
        vertices[name] = pos
        tri = pos[indices]
        cross = np.cross(tri[:, 1]-tri[:, 0], tri[:, 2]-tri[:, 0])
        length = np.linalg.norm(cross, axis=1)
        check(length.min() > 0, f"{name} degenerate triangle")
        unit = cross / length[:, None]
        close(np.linalg.norm(normals, axis=1), 1, f"{name} normal length")
        dot = np.einsum("ij,ikj->ik", unit, normals[indices])
        check(dot.min() > .99999, f"{name} normal disagrees with triangle winding")
        minimum_area = min(minimum_area, length.min()/2)
        minimum_dot = min(minimum_dot, dot.min())
        total += len(indices)
        boxes[name] = np.asarray(list(solids(name, tri, unit, counts)))
    actual = {key: len(b) for key, b in boxes.items()}
    check(actual == inventory, f"{revision} components (name, count) diff {actual.items() ^ inventory.items()}")
    measured = dict(objects=len(boxes), closedSolids=sum(counts.values()),
                    vertices=sum(n*k for n, k in counts.items()), triangles=total)
    points = np.vstack(list(vertices.values()))
    bounds = np.array([points.min(0), points.max(0)])
    expected = meta["geometry"]
    for key, value in measured.items():
        check(value == expected[key], key)
    if revision == "r1":
        check(measured == dict(objects=122, closedSolids=8450, vertices=71632, triangles=109464),
              "r1 reference totals")
    else:
        check(measured == dict(objects=130, closedSolids=18778, vertices=140344, triangles=205576),
              "r2 reference totals")
        measured.update(prisms6=counts[6], prisms10=counts[10], prisms12=counts[12])
        check((counts[6], counts[10], counts[12]) == (13824, 20, 720), "slots, gussets, hexagonal heads")
    close(bounds, expected["localBoundsM"], "local bounds")
    close(minimum_area, expected["minimumTriangleAreaM2"], "smallest triangle area", 3e-9)
    measured.update(localBoundsM=bounds.tolist(), exportedVertices=len(points), meshes=len(doc["meshes"]),
                    materials=len(materials), prisms8=counts[8], prisms40=counts[40], minimumNormalDot=minimum_dot,
                    minimumTriangleAreaM2=minimum_area, solidsByNode=actual)
    return vertices, boxes, measured


def dimensions(boxes):
    return boxes[:, 1] - boxes[:, 0]


def grid_yz(boxes, ys, zs, label):
    """Check each Cartesian cell once, independent of triangle/solid ordering."""
    centres = boxes.mean(1)[:, 1:]
    check(len(np.unique(centres, axis=0)) == len(ys)*len(zs) == len(boxes), label+" cells")
    for values, expected in zip(centres.T, (ys, zs)):
        actual = np.unique(values)
        check(len(actual) == len(expected), label+" grid")
        close(actual, np.sort(expected), label+" pitch")


def wall_checks(d, parts, r, frames):
    """r2 photo interpretation. Dimensions and repetition describe the model only."""
    mid = (frames[1:]+frames[:-1])/2
    step = frames[1]-frames[0]
    free = step-.22
    courses, rows, cols = r["slotCourses"], r["slotRows"], r["slotCols"]
    check((courses, rows, cols) == (6, 18, 16), "illustrative plate subdivision")
    base = parts["Barrier_Steel"][0, 1, 2]
    eave = parts["Eave_Steel"].mean(1)[0, 2]+.035
    pitch = (eave-base-.055)/courses
    for colour, levels in (("Sky", [0,1,4,5]), ("Grey", [2,3])):
        plates = parts["Plate_"+colour]
        close(plates.mean(1)[:, 0], d*15.69, colour+" plate axis")
        close(dimensions(plates), [.093, free, pitch-.008], colour+" plate dimensions")
        grid_yz(plates, mid, base+(np.array(levels)+.5)*pitch, colour)
    slots = parts["Slots_Shadow"]
    # Narrow triangular folded lips face the roadway. They do not cut through the plate.
    cell_y, cell_z = (free-.06)/cols, (pitch-.051)/rows
    ys = mid[:, None] + (np.arange(cols)+.5-cols/2)*cell_y
    zs = base+pitch*np.arange(courses)[:, None]+.025+(np.arange(rows)+.49)*cell_z
    grid_yz(slots, ys.ravel(), zs.ravel(), "slot shading")
    close(dimensions(slots), [.013, .81*cell_y, .44*cell_z], "slot dimensions")
    close(slots.mean(1)[:, 0], d*(15.69-.0525), "slot facing traffic")

    # Each carriageway owns just half of each clear sheet, joining along Y at mid-bay.
    band = r["medianBandsHeight"]/8
    for colour, level in (("Cobalt", 0), ("Ice", 4)):
        panels = parts["MedianWall_"+colour]
        close(dimensions(panels), [.064, r["sampleLength"], band-.009], colour+" band")
        close(panels.mean(1)[:, 0], d*.032, colour+" median face")
        grid_yz(panels, [0], 1.19+(level+np.arange(4)+.5)*band, colour)
    panes = parts["MedianWall_Pane"]
    transom = 1.19+r["medianBandsHeight"]
    close(parts["MedianWall_Charcoal"].mean(1)[0, 2], transom, "median rail")
    height = (parts["MedianWall_Steel"].mean(1)[:, 2].max()-transom)/3
    width = (step-.205)/2
    close(dimensions(panes), [.032, width, height-.026], "clear panel half")
    close(panes.mean(1)[:, 0], 0, "median glazing X")
    grid_yz(panes, mid+d*width/2, transom+(np.arange(3)+.5)*height, "median glazing")

    feet = parts["Gusset_Zinc"]
    close(np.sort(feet.mean(1)[:, 1]), (frames[:, None]+[-.084,0,.084]).ravel(), "paired gussets")
    close(np.sort(parts["Splice_Charcoal"].mean(1)[:, 1]), frames, "splice plates")
    close(np.sort(parts["WebPlates_Steel"].mean(1)[:, 1]),
          np.repeat((frames[:, None]+[-.054,.054]).ravel(), 3), "web plates")
    close(np.sort(parts["WebPlates_Zinc"].mean(1)[:, 1]),
          np.repeat((frames[:, None]+[-.077,.077]).ravel(), 36), "hex heads")
    close(np.sort(parts["CableLadder_Zinc"].mean(1)[:, 1]), np.repeat(frames, 2), "cable ladder supports")
    close(np.sort(parts["CableLadder_Charcoal"].mean(1)[:, 1]),
          np.repeat(np.linspace(frames[0], frames[-1], 8*r["bays"]+1), 2), "cable ladder rungs")

    joint = r["jointY"]
    gap = (joint-.31, joint+.31)
    for name in ("Pavement_Asphalt", "Markings_Amber", "Markings_Paint"):
        b = parts[name]
        check(((b[:, 1, 1] <= gap[0]+1e-5) | (b[:, 0, 1] >= gap[1]-1e-5)).all(), name+" over joint")
    asphalt = parts["Pavement_Asphalt"]
    close(np.unique(asphalt[:, :, 1]), [frames[0], *gap, frames[-1]], "pavement ends")
    close(np.unique(parts["Expansion_Concrete"][:, :, 1]), [gap[0], joint-.125, joint+.125, gap[1]],
          "concrete edges")
    close(np.unique(parts["Expansion_Joint"][:, :, 1]), [joint-.125, joint+.125], "joint bedding")
    teeth = parts["Expansion_Zinc"]
    close([teeth[:, 0, 1].min(), teeth[:, 1, 1].max()], [joint-.125, joint+.125], "joint extent")
    close(np.unique(parts["Expansion_Steel"].mean(1)[:, 1]), [joint-.089, joint+.089], "anchor rows")
    return dict(skyPanels=len(parts["Plate_Sky"]), greyPanels=len(parts["Plate_Grey"]),
                slotShadows=len(slots), medianGlassHalves=len(panes), webPlates=len(parts["WebPlates_Steel"]),
                fastenerHeads=len(parts["WebPlates_Zinc"]), jointCycles=len(teeth)//10,
                pavementGapYM=np.unique(asphalt[:, :, 1])[1:-1].tolist())


def side_checks(side, direction, vertices, boxes, meta):
    r = meta["editableIllustration"]
    expected = meta["measurements"][side]
    is_r1 = meta.get("revision", "r1") == "r1"
    check(expected["trafficY"] == direction, side+" traffic direction")
    parts = {k.removeprefix(side+"_"): v for k, v in boxes.items() if k.startswith(side+"_")}
    length, bays = r["sampleLength"], r["bays"]
    step = length/bays
    post_x, frame_y = [], []
    for k in range(bays+1):
        pieces = parts[f"Frame_{k}_Zinc"]
        if not is_r1:
            pieces = np.vstack([pieces, parts[f"Frame_{k}_Charcoal"]])
        widths = dimensions(pieces)
        posts = pieces[(widths[:, 2] > 4) & (widths[:, 0] > .1)]
        check(len(posts) == 2, f"{side} frame {k} posts")
        centres = posts.mean(1)
        close(np.sort(centres[:, 0]*direction), [.105, 15.69], "median and outer post axes")
        post_x.append(centres[np.argmax(abs(centres[:, 0])), 0])
        frame_y.append(centres[0, 1])
        close(centres[:, 1], k*step-length/2, "frame Y")
        close(dimensions(posts)[:, 1], r["postWidth"], "post thickness")
        if k < bays:
            roof = parts[f"Roof_{k}_" + ("Pane" if is_r1 else "Opal")]
            close(roof.mean(1)[:, 1], frame_y[-1]+step/2, "roof bay centre")
            close(dimensions(roof)[:, 1], step-.23, "roof bay length")
            roof_x = np.abs(roof[:, :, 0])
            close([roof_x.min(), roof_x.max()], [.055, 15.69], "arch limits")
    close(post_x, direction*15.69, "outer posts")
    close(np.diff(frame_y), step, "longitudinal frame pitch")
    road = vertices[side+"_Pavement_Asphalt"]
    xx = np.unique(road[:, 0])
    zz = np.array([road[road[:, 0] == x, 2].max() for x in xx])
    close(np.sort(direction*xx), [0, r["flatCrown"], 15.85], "road breakpoints")
    close(zz, -r["fall"]*np.maximum(abs(xx)-r["flatCrown"], 0), "pavement profile")
    close([road[:, 1].min(), road[:, 1].max()], [-length/2, length/2], "sample length")
    lines = np.vstack([parts["Markings_Amber"], parts["Markings_Paint"]])
    lane_edges = np.unique(direction*lines.mean(1)[:, 0])
    check(len(lane_edges) == 4, "lane boundaries")
    close(np.diff(lane_edges), 3.6, "lane width")
    lanes = direction*(lane_edges[1:]+lane_edges[:-1])/2
    close(lanes[0], direction*r["innerLaneX"], "inner lane")
    result = dict(frameAxesXM=post_x, frameCentresYM=frame_y, framePitchM=np.diff(frame_y).tolist())
    if is_r1:
        check(expected["displayNormalY"] == -direction, side+" sign direction")
        result.update(sign_checks(side, direction, parts, r, expected, xx, zz))
        close(lanes, result["signCentresXM"], "signs at lane centres")
    else:
        check(expected["signInstalled"] is False, side+" sign installation")
        close(expected["outerPostAxisXM"], post_x, "outer post metadata")
        close(expected["medianWallAxisXM"], 0, "median metadata")
        close(lanes, expected["laneCentresXM"], "lane centres")
        result.update(laneCentresXM=lanes.tolist(), signInstalled=False)
        result.update(wall_checks(direction, parts, r, np.array(frame_y)))
    return result


def sign_checks(side, direction, parts, r, expected, xx, zz):
    """r1 only. LCS-002 signs mounted at the LCS-003 design stations."""
    xs, gaps, bottoms = [], [], []
    for i in range(1, 4):
        key = f"LCS_{i}_"
        case, = parts[key+"Case"]
        close(case[1]-case[0], [.8, .22, .8], key+"case")
        x, y, z = case.mean(0)
        xs.append(x)
        bottoms.append(case[0, 2]-zz.max())
        close([y, bottoms[-1]], [0, 5.3], key+"baseline")
        gaps.append(case[0, 2]-np.interp(x, xx, zz))
        steel = parts[key+"Steel"]
        door, = steel[dimensions(steel)[:, 1] < .05]
        close(door[1]-door[0], [.65, .03, .65], key+"rear door")
        close(door.mean(0), [x, direction*.125, z], key+"door orientation")
        screen = parts[key+"Screen"]
        close(dimensions(screen), [.299, .008, .299], key+"screen tiles")
        close(screen.mean(1)[:, 1], -direction*.114, key+"display orientation")
        # Four 299 mm tiles, 1 mm seam. The nominal module pitch is 300 mm.
        for part, num, front in (("Screen", 2, .114), ("Diode", 32, .1195)):
            grid = parts[key+part].mean(1)
            check(len(np.unique(grid, axis=0)) == num*num, key+part+" duplicates")
            close(grid[:, 1], -direction*front, key+part+" front")
            for axis, centre in ((0, x), (2, z)):
                actual = np.unique(grid[:, axis])
                check(len(actual) == num, key+part+" grid")
                close(actual, centre + ((np.arange(num)+.5)/num-.5)*.6, key+part+" pitch")
        close(dimensions(parts[key+"Diode"]), [.009, .003, .009], key+"LED size")
    close(xs, expected["signCentresXM"], side+" centre metadata")
    close(gaps, expected["verticalGapM"], side+" vertical gaps")
    close(direction*np.diff(xs), 3.6, "sign pitch")
    close(abs(xs[-1]-xs[0]), 7.2, "outer sign span")
    support = parts["Support_Zinc"]
    dims = dimensions(support)
    crossbar, = support[dims[:, 0] > 7.2]
    close(crossbar.mean(0), [xs[1], 0, r["bracketZ"]], "crossbar centre")
    close((crossbar[1]-crossbar[0])[1:], .1398, "crossbar diameter")
    hangers = support[dims[:, 2] > .4]
    check(len(hangers) == 2, "hanger count")
    close(dimensions(hangers)[:, :2], .1143, "hanger diameter")
    hanger_x = np.sort(hangers.mean(1)[:, 0])
    close(hanger_x, xs[1]+np.array([-1.8, 1.8]), "hanger pitch")
    steel = parts["Support_Steel"]
    collars = steel[dimensions(steel)[:, 0] > .2]
    check(len(collars) == 2, "collar count")
    close(dimensions(collars)[:, 1:], .2, "collar diameter")
    return dict(signCentresXM=xs, signPitchM=np.abs(np.diff(xs)).tolist(), signBottomM=bottoms,
                verticalGapM=gaps,
                displayNormalGLB=[0, 0, direction], hangerPitchM=float(np.diff(hanger_x)[0]))


def audit(folder, pdf=None, photo=None, requested=None):
    meta_bytes = (folder/"metadata.json").read_bytes()
    meta = json.loads(meta_bytes)
    # r1 predates the revision field. Folder paths can point to fresh copies.
    revision = meta.get("revision", "r1")
    check(revision in ("r1", "r2") and requested in (None, revision), "unexpected section revision")
    check(photo is None or revision == "r2", "only r2 has a photo reference")
    sources = json.loads((GIS/"galhyeon-viaduct-sources.json").read_bytes())
    drawing = sources["restorationDesign"]["drawing"]
    if revision == "r2":
        ref = meta["photo"]
        check(ref["article"] == sources["afterRestoration"]["url"] and ref["visited"] == "2025-05-29"
              and ref["published"] == "2025-05-30" and ref["sha256"] == PHOTO_SHA
              and "fileSn=c30044f361fa6d122d6b3ca447a95ac9" in ref["url"], "photo reference")
        if photo is not None:
            check(sha256(photo.read_bytes()).hexdigest() == PHOTO_SHA, "provided photo hash")
        check(meta["observed"] and meta["deferred"], "r2 observation limits")
        illustration = meta["editableIllustration"]
        close([illustration["glazingAlpha"], illustration["roofAlpha"]], [.23,.76], "r2 alpha")
        for material, rgb in (("Cobalt", [.072,.155,.327]), ("Ice", [.376,.555,.695]),
                              ("Sky", [.332,.463,.625]), ("Grey", [.61,.62,.626])):
            close(meta["visualPaletteLinear"][material][:3], rgb, "r2 model colour "+material)
    check(meta["source"]["sha256"] == drawing["sha256"] == PDF_SHA, "source PDF hash")
    if pdf is not None:
        check(sha256(pdf.read_bytes()).hexdigest() == PDF_SHA, "provided PDF hash")
    drawing_section = drawing["crossSection"]
    check(drawing_section["frameAxisWidthsMm"] == [15690, 15690]
          and drawing_section["overallAxisWidthMm"] == 31380 and drawing_section["lanesPerDirection"] == 3
          and drawing_section["laneIndicatorCenterSpacingMm"] == 3600
          and drawing_section["roadToIndicatorUndersideMm"] == 5300, "LCS-003 register")
    check(meta["design"]["p24 LCS-003"] == dict(axisSpanM=31.38, eachSideM=15.69, lanesEachWay=3,
          laneCentrePitchM=3.6, outerCentresSpanM=7.2, signBottomM=5.3), "LCS-003 metadata")
    check(meta["design"]["p23 LCS-002"] == dict(cabinetM=[.8,.8,.22], rearDoorM=[.65,.65,.03],
          displayM=[.6,.6], dots=[32,32], hangerPitchM=3.6, pipeOuterDiameterM=[.1398,.1143],
          collarDiameterM=.2), "LCS-002 metadata")
    axes = meta["axes"]
    check([axes[k] for k in ("unit", "glb", "x", "y", "z")] ==
          ["m", "Y up", "성남 방향을 볼 때 오른쪽", "성남 방향", "위"], "local axes")
    raw = (folder/"section.glb").read_bytes()
    vertices, boxes, measurements = geometry(raw, meta)
    close(boxes["Median_Concrete"].mean(1)[0, :2], [0, 0], "origin")
    sides = {side: side_checks(side, d, vertices, boxes, meta) for side, d in (("Seongnam", 1), ("Anyang", -1))}
    spans = np.array(sides["Seongnam"]["frameAxesXM"]) - sides["Anyang"]["frameAxesXM"]
    close(spans, 31.38, "overall axis span")
    hashes = {"section.glb": sha256(raw).hexdigest(), "metadata.json": sha256(meta_bytes).hexdigest()}
    for name in ("section.blend", "galhyeon_section.py"):
        hashes[name] = sha256((folder/name).read_bytes()).hexdigest()
    check(hashes["galhyeon_section.py"] == meta["scriptSha256"], "archived script hash")
    for name in ("section.glb", "section.blend"):
        check(hashes[name] == meta["sha256"][name], name+" hash")
    report = dict(result="passed", scope=meta["scope"], limits=meta["limits"], axes=axes,
                  sourceSha256=PDF_SHA, pdfFileChecked=pdf is not None, sha256=hashes, geometry=measurements,
                  frameSpanM=spans.tolist(), signCount=sum(k.endswith("_Case") for k in boxes), sides=sides)
    if revision == "r2":
        report.update(revision=revision, photo=meta["photo"], photoFileChecked=photo is not None)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    choice = parser.add_mutually_exclusive_group()
    choice.add_argument("--revision", choices=("r1", "r2"), help="select archived section (default r1)")
    choice.add_argument("--folder", type=Path, help="copy containing metadata.json, section.glb, section.blend and galhyeon_section.py")
    parser.add_argument("--pdf", type=Path, help="also compare the drawing PDF hash")
    parser.add_argument("--photo", type=Path, help="also compare the r2 reference photo hash")
    parser.add_argument("--report", type=Path, help="write a new JSON file without replacing an existing one")
    args = parser.parse_args()
    requested = None if args.folder else args.revision or "r1"
    report = audit(args.folder or ARCHIVE/requested, args.pdf, args.photo, requested)
    if args.report:
        with args.report.open("x", encoding="utf-8") as out:
            json.dump(report, out, ensure_ascii=False, indent=2, allow_nan=False)
            out.write("\n")
    g = report["geometry"]
    print(f"Galhyeon GLB {report.get('revision', 'r1')} passed, {g['objects']} nodes, {g['closedSolids']} closed solids, "
          f"{g['triangles']} triangles, minimum normal dot {g['minimumNormalDot']:.8f}, "
          f"{report['signCount']} signs, {report['frameSpanM'][0]:.3f} m axis span")
    for side, s in report["sides"].items():
        if not s.get("signInstalled", True):
            print(f"{side} lane centres {np.round(s['laneCentresXM'], 3)} m, "
                  f"frame pitch {s['framePitchM'][0]:.3f} m, no LCS installed")
            continue
        print(f"{side} sign pitch {s['signPitchM'][0]:.3f} m, bottom {s['signBottomM'][0]:.3f} m, "
              f"frame pitch {s['framePitchM'][0]:.3f} m, model clearances {np.round(s['verticalGapM'], 3)} m")
