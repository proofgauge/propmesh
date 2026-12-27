"""Cycles 4/5 shader assembly and signed, mesh-local wear masks."""

import math

import bpy
import numpy as np

from .maps import cache, levels, micro


def wear_masks(obj):
    """Interpolate distances to each sharp edge independently across a face.

    Taking the maximum of the four interpolants in the shader avoids filling
    the entire face of a six-quad box with worn material.
    """
    import bmesh

    if obj.type != "MESH" or obj.mode != "OBJECT":
        raise ValueError("A mesh in Object mode is required")
    mesh = obj.data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.normal_update()
    # Integrate a normal turn over the separation of the adjacent
    # face centres. Work in fractions of the longest local extent.
    # A closed sphere has constant curvature, including at its poles.
    xyz = np.asarray([tuple(v.co) for v in bm.verts], dtype=float)
    if not len(xyz):
        bm.free()
        raise ValueError("Empty mesh")
    size = max(1e-8, float(np.ptp(xyz, axis=0).max()))
    centre = 0.5 * (xyz.max(0) + xyz.min(0))
    radii = np.linalg.norm(xyz - centre, axis=1) / size
    sphere = (
        len(bm.verts) > 8
        and np.ptp(radii) < 0.00008
        and np.min(np.ptp(xyz, axis=0)) > size * 0.92
        and all(e.is_manifold for e in bm.edges)
    )
    sharp = {}
    bend = np.zeros(len(mesh.vertices), dtype="f")
    for e in bm.edges:
        if e.is_manifold and not sphere:
            angle = e.calc_face_angle_signed(0.0)
            a, b = e.link_faces
            axis = (e.verts[0].co - e.verts[1].co).normalized()
            step = (a.calc_center_median() - b.calc_center_median()).cross(
                axis
            ).length / size
            excess = abs(angle) - min(0.28, 2.0 * step)
            if excess > 0.67 or abs(angle) > 1.04:
                sharp[e.index] = int(angle < 0)
            else:
                flex = min(1.0, max(0.0, (abs(angle) / max(step, 0.003) - 2.2) / 9.0))
                for v in e.verts:
                    bend[v.index] = max(bend[v.index], flex)
        elif e.is_boundary:
            sharp[e.index] = 0
    bm.free()

    def scalar(name, domain, values):
        a = mesh.attributes.get(name)
        if a is None:
            a = mesh.attributes.new(name, "FLOAT", domain)
        if a.domain != domain or a.data_type != "FLOAT":
            raise ValueError("Incompatible mesh attribute " + name)
        a.data.foreach_set("value", np.asarray(values, dtype="f"))

    scalar("pm_bend", "POINT", bend)
    # Leather sheets lie in the local XY plane, with their thickness along Z.
    scalar("pm_cut", "FACE", [float(abs(f.normal.z) < 0.28) for f in mesh.polygons])
    scores = np.zeros((2, len(mesh.loops), 4), dtype="f")
    for f in mesh.polygons:
        slots = [0, 0]
        for j in f.loop_indices:
            k = mesh.loops[j].edge_index
            if k not in sharp:
                continue
            side = sharp[k]
            if slots[side] >= 4:
                continue
            a, b = (mesh.vertices[i].co for i in mesh.edges[k].vertices)
            unit = (b - a).normalized()
            for i in f.loop_indices:
                q = mesh.vertices[mesh.loops[i].vertex_index].co
                distance = (q - a).cross(unit).length
                scores[side, i, slots[side]] = 1.0 - distance / min(1.0, size)
            slots[side] += 1
    for name, values in zip(("pm_convex", "pm_cavity"), scores, strict=True):
        attr = mesh.color_attributes.get(name)
        if attr is None:
            attr = mesh.color_attributes.new(
                name=name, type="FLOAT_COLOR", domain="CORNER"
            )
        if attr.data_type != "FLOAT_COLOR" or attr.domain != "CORNER":
            raise ValueError("Existing attribute has incorrect type: " + name)
        attr.data.foreach_set("color", values.ravel())
    mesh.update()


def build(s, projection, distance, pack, directory, fast=False, wide=False):
    if projection not in ("BOX", "UV"):
        raise ValueError("projection must be BOX or UV")
    if distance is not None and (not math.isfinite(distance) or distance < 0):
        raise ValueError("distance must be non-negative metres")
    path = cache(s, directory)
    spec = s.spec
    period = spec.period * s.scale
    mat = bpy.data.materials.new(s.name)
    if bpy.app.version[0] < 5:
        mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()

    def node(kind, x, y, label=""):
        n = tree.nodes.new("ShaderNode" + kind)
        n.location = (x, y)
        n.label = label
        return n

    def feed(socket, value):
        if isinstance(value, bpy.types.NodeSocket):
            tree.links.new(value, socket)
        else:
            socket.default_value = value

    def op(kind, u, v, x, y, clamp=False):
        n = node("Math", x, y)
        n.operation = kind
        n.use_clamp = clamp
        feed(n.inputs[0], u)
        feed(n.inputs[1], v)
        return n.outputs[0]

    def mix(f, a, b, x, y, mode="MIX"):
        n = node("MixRGB", x, y)
        n.blend_type = mode
        for i, arg in enumerate((f, a, b)):
            feed(n.inputs[i], arg)
        return n.outputs[0]

    def separate(v, x, y):
        n = node("SeparateXYZ", x, y)
        feed(n.inputs[0], v)
        return n.outputs

    def ramp(v, lo, hi, x, y):
        n = node("MapRange", x, y)
        n.clamp = True
        n.interpolation_type = "SMOOTHSTEP"
        feed(n.inputs[0], v)
        n.inputs[1].default_value = lo
        n.inputs[2].default_value = hi
        return n.outputs[0]

    coords = node("TexCoord", -2100, 280)
    scale = node("VectorMath", -1870, 280, "Metres per tile")
    scale.operation = "SCALE"
    feed(scale.inputs[0], coords.outputs["Object" if projection == "BOX" else "UV"])
    scale.inputs["Scale"].default_value = 1 / (
        period if projection == "BOX" else s.scale
    )
    vector = scale.outputs[0]
    # Continuous 3D drift across large surfaces. Relative scale is lower
    # for yarn so that the warp and weft stay approximately orthogonal.
    wide = bool(wide and projection == "BOX" and period < 2.0)
    if wide:
        drift = node("TexNoise", -2700, -1460, "Variation across a wide surface")
        feed(drift.inputs["Vector"], vector)
        drift.inputs["Scale"].default_value = 0.83
        drift.inputs["Detail"].default_value = 1.0
        offset = node("VectorMath", -2440, -1400)
        offset.operation = "SUBTRACT"
        feed(offset.inputs[0], drift.outputs["Color"])
        offset.inputs[1].default_value = (0.5, 0.5, 0.5)
        flow = node("VectorMath", -2190, -1400)
        flow.operation = "SCALE"
        feed(flow.inputs[0], offset.outputs[0])
        flow.inputs["Scale"].default_value = 0.174 if spec.family == "cloth" else 0.243
        summed = node("VectorMath", -2190, -1090)
        summed.operation = "ADD"
        feed(summed.inputs[0], vector)
        feed(summed.inputs[1], flow.outputs[0])
        vector = summed.outputs[0]
    stain_coord = coords.outputs["Object"]
    slab = spec.family in {"stone", "marble"} and projection == "BOX"
    if slab:
        # A signed object property pairs two equal cuts. Offset and value
        # otherwise vary by instance even when the material is shared.
        pair = node("Attribute", -3100, -362)
        pair.attribute_type = "OBJECT"
        pair.attribute_name = "pm_pair"
        sign = pair.outputs["Fac"]
        independent = op(
            "SUBTRACT", 1, op("ABSOLUTE", sign, 0, -2930, -400), -2740, -400
        )
        rand = node("ObjectInfo", -2910, -690).outputs["Random"]
        phase = op(
            "MULTIPLY", independent, op("SUBTRACT", rand, 0.5, -2650, -642), -2400, -625
        )
        flip = op("MULTIPLY", op("LESS_THAN", sign, 0, -2740, -271), -2, -2560, -271)
        axis = node("CombineXYZ", -2340, -305)
        feed(axis.inputs[0], op("ADD", 1, flip, -2510, -80))
        axis.inputs[1].default_value = axis.inputs[2].default_value = 1
        mirrored = node("VectorMath", -2090, -330)
        mirrored.operation = "MULTIPLY"
        feed(mirrored.inputs[0], vector)
        feed(mirrored.inputs[1], axis.outputs[0])
        offset = node("VectorMath", -1880, -316)
        offset.operation = "ADD"
        feed(offset.inputs[0], mirrored.outputs[0])
        feed(offset.inputs[1], phase)
        vector = offset.outputs[0]
        stain_coord = vector
    woodcut = projection == "BOX" and spec.family == "wood"
    if woodcut:
        # A single cut through a virtual log. Annual rings stay continuous
        # on the pole and on the sawn edge instead of turning 90 degrees.
        u, v, w = separate(vector, -1830, -300)
        cut = node("ObjectInfo", -2510, -736).outputs["Random"]
        u = op("ADD", u, cut, -2060, -263)
        spread = op("MULTIPLY", cut, 0.069 / spec.period, -2260, -961)
        v = op("ADD", v, spread, -2050, -445)
        w = op("ADD", w, op("MULTIPLY", spread, 0.51, -2050, -878), -2040, -633)
        centre = (-0.093 if s.name == "oak" else -0.048) - 0.031 * (s.seed % 7) / 6
        v = op("ADD", v, centre / spec.period, -1820, -440)
        w = op("ADD", w, -0.012 / spec.period, -1820, -610)
        radius = op(
            "SQRT",
            op(
                "ADD",
                op("MULTIPLY", v, v, -1630, -431),
                op("MULTIPLY", w, w, -1630, -621),
                -1450,
                -610,
            ),
            0,
            -1220,
            -610,
        )
        uv = node("CombineXYZ", -1380, 53)
        # Small tangential offset exposes rays along the cut end.
        feed(
            uv.inputs[0],
            op("ADD", u, op("MULTIPLY", v, 0.074, -1590, -809), -1460, -776),
        )
        feed(uv.inputs[1], radius)
        vector = uv.outputs[0]
    view = node("CameraData", -2040, 760)
    # One reference pixel subtends roughly 1/2000 radian at a normal lens.
    a, b, _ = levels(s)
    near, mid = 2000 * period / a, 2000 * period / b
    if distance is None:
        weights = [
            ramp(view.outputs["View Distance"], d * 0.78, d * 2.1, -1750 + i * 230, 800)
            for i, d in enumerate((near, mid))
        ]
        selected = range(3)
    else:
        selected = [int(distance > near * 1.35) + int(distance > mid * 1.35)]

    def sample(role, x, y):
        result = None
        for i in selected:
            f = path / (role + ("_" + str(i) if i else "") + ".png")
            im = bpy.data.images.load(str(f), check_existing=True)
            im.colorspace_settings.name = "sRGB" if role == "color" else "Non-Color"
            if pack and not im.packed_file:
                im.pack()
            tex = node("TexImage", x, y - 323 * i, role + " L" + str(i))
            tex.image = im
            tex.extension = "REPEAT"
            tex.interpolation = (
                "Cubic"
                if distance is not None and distance < 0.15 and spec.period > 0.55
                else "Linear"
            )
            if projection == "BOX" and not woodcut:
                tex.projection = "BOX"
                tex.projection_blend = 0.51
            feed(tex.inputs[0], vector)
            result = (
                tex.outputs[0]
                if result is None
                else mix(
                    weights[i - 1],
                    result,
                    tex.outputs[0],
                    x + 222 * i + 142,
                    y - 188 * i,
                )
            )
        return result

    rgb = sample("color", -1440, 390)
    data = sample("surface", -1440, -675)
    rough, metal, height = separate(data, -633, -884)
    if fast and spec.transmit:
        # A distant thin sheet: one colour lookup, no internal reflections
        # or caustic paths. The physically refractive mode remains the default.
        through = node("BsdfTransparent", 110, 150)
        attenuation = mix(0.53, (1.0, 1.0, 1.0, 1.0), rgb, -292, 186)
        feed(through.inputs[0], attenuation)
        out = node("OutputMaterial", 420, 150, "Thin transmission")
        feed(out.inputs[0], through.outputs[0])
        mat["recipe"] = s.key
        mat["tile_metres"] = period
        mat["lod"] = "camera" if distance is None else str(distance)
        mat["fast"] = True
        return mat
    if (
        s.name != "basalt"
        and s.resolution >= 2048
        and spec.period > 0.72
        and spec.family in ("wood", "marble", "earth", "road", "stone")
        and (distance is None or distance < 0.85 * s.scale)
    ):
        im = bpy.data.images.load(str(micro(s, directory)), check_existing=True)
        im.colorspace_settings.name = "Non-Color"
        if pack and not im.packed_file:
            im.pack()
        multiplier = node("VectorMath", -1430, -1850, "Grains / 160 mm")
        multiplier.operation = "SCALE"
        feed(
            multiplier.inputs[0],
            scale.outputs[0] if woodcut and s.name == "oak" else vector,
        )
        multiplier.inputs["Scale"].default_value = spec.period / 0.16
        detail = node("TexImage", -1180, -1850, "Pores and fine fibres")
        detail.image = im
        if projection == "BOX" and (not woodcut or s.name == "oak"):
            detail.projection = "BOX"
            detail.projection_blend = 0.51
        feed(detail.inputs["Vector"], multiplier.outputs[0])
        r, g, b = separate(detail.outputs[0], -844, -1850)
        strength = (
            ramp(
                view.outputs["View Distance"],
                0.85 * s.scale,
                0.31 * s.scale,
                -840,
                -2030,
            )
            if distance is None
            else max(0.0, min(1.0, (0.85 - distance / s.scale) / 0.54))
        )
        rgb = mix(
            op("MULTIPLY", 0.53, strength, -510, 53), rgb, r, -272, 161, "OVERLAY"
        )
        delta = op(
            "MULTIPLY", op("SUBTRACT", g, 0.5, -628, -1692), strength, -424, -1692
        )
        amplitude = min(0.31, 0.53 / spec.depth)
        height = op(
            "ADD", height, op("MULTIPLY", delta, amplitude, -199, -1692), 92, -1634
        )
        rough = op(
            "ADD",
            rough,
            op(
                "MULTIPLY",
                op("SUBTRACT", b, 0.5, -626, -1962),
                op("MULTIPLY", strength, 0.48, -426, -2114),
                -157,
                -1962,
            ),
            99,
            -1973,
            True,
        )

    # Untagged objects have zero wear. No mesh-wide Pointiness bias.
    def wear(name, side, base):
        attr = node("Attribute", -2060, base + 100)
        attr.attribute_name = name
        x, y, z = separate(attr.outputs["Color"], -1820, base + 90)
        xy = op("MAXIMUM", x, y, -1610, base + 136)
        za = op("MAXIMUM", z, attr.outputs["Alpha"], -1610, base - 52)
        closest = op("MAXIMUM", xy, za, -1420, base + 129)
        falloff = (0.009 + 0.026 * s.age) * s.scale
        mask = ramp(closest, 1.0 - falloff, 1.0, -1230, base + 155)
        return mask

    if s.name.endswith("_leather"):
        cut = node("Attribute", -1720, 2800)
        cut.attribute_name = "pm_cut"
        flex = node("Attribute", -1720, 3000)
        flex.attribute_name = "pm_bend"
        cut_mask = cut.outputs["Fac"]
        crease = op(
            "MULTIPLY",
            flex.outputs["Fac"],
            ramp(height, 0.51, 0.28, -720, 2790),
            -480,
            2790,
        )
        height = op(
            "SUBTRACT", height, op("MULTIPLY", 0.23, crease, -265, 2780), 6, 2670, True
        )
        rgb = mix(crease, rgb, (0.021, 0.009, 0.003, 1), -60, 2590)
        fibres = mix(0.46, (0.49, 0.268, 0.119, 1), rgb, 124, 2820)
        rgb = mix(cut_mask, rgb, fibres, 372, 2860)
        rough = op(
            "MAXIMUM", rough, op("MULTIPLY", cut_mask, 0.83, 252, 2590), 475, 2670
        )
    if s.edge_wear > 0 or s.dust > 0:
        edge = wear("pm_convex", False, 1660)
        cavity = wear("pm_cavity", True, 2200)
        factor = op("MULTIPLY", height, s.edge_wear * (0.17 + s.age * 0.83), -314, 1152)
        factor = op("MULTIPLY", edge, factor, -80, 1142, True)
        rub = (0.64, 0.44, 0.24, 1) if s.spec.metal else (0.67, 0.58, 0.44, 1)
        rgb = mix(factor, rgb, rub, 109, 1088)
        rough = op(
            "SUBTRACT", rough, op("MULTIPLY", factor, 0.29, 96, -842), 292, -820, True
        )
        dirt = op(
            "MULTIPLY",
            cavity,
            min(0.96, s.dust * 0.83 + 0.21 * s.age),
            -266,
            1520,
            True,
        )
        rgb = mix(dirt, rgb, (0.194, 0.128, 0.069, 1), 398, 1002)
        metal = op("MULTIPLY", metal, op("SUBTRACT", 1.0, dirt, 70, -1083), 358, -1053)
    # Break regular repetitions in space, independently of the tile UV.
    stain = node("TexNoise", -699, 460, "Object-space weathering")
    stain.inputs["Scale"].default_value = (3.9 if wide else 1.64) / s.scale
    stain.inputs["Detail"].default_value = 2.0
    feed(stain.inputs["Vector"], stain_coord)
    if slab:
        rgb = mix(
            1,
            rgb,
            op("ADD", 1, op("MULTIPLY", phase, 0.29, -480, 350), -260, 350),
            381,
            450,
            "MULTIPLY",
        )
    factor = ramp(stain.outputs["Fac"], 0.19, 0.82, -428, 566)
    modulation = op(
        "MULTIPLY", factor, (0.235 if wide else 0.094) + 0.34 * s.age, -82, 547
    )
    rgb = mix(modulation, rgb, (0.48, 0.421, 0.367, 1), 647, 843, "MULTIPLY")
    bump = node("Bump", 677, -451, "Relief in metres")
    feed(bump.inputs["Height"], height)
    bump.inputs["Strength"].default_value = 0.23 if s.name == "basalt" else 0.72
    bump.inputs["Distance"].default_value = spec.depth * s.scale * 0.001
    bs = node("BsdfPrincipled", 994, 753, s.name)
    for key, val in [
        ("Base Color", rgb),
        ("Roughness", rough),
        ("Metallic", metal),
        ("IOR", spec.ior),
        ("Normal", bump.outputs[0]),
        ("Subsurface Weight", spec.scatter),
        ("Coat Weight", spec.coat),
        ("Transmission Weight", spec.transmit),
        ("Sheen Weight", spec.sheen),
    ]:
        feed(bs.inputs[key], val)
    if spec.scatter:
        bs.inputs["Subsurface Scale"].default_value = 0.006 * s.scale
    if spec.coat:
        bs.inputs["Coat Roughness"].default_value = 0.103
    out = node("OutputMaterial", 1360, 725)
    if fast:
        # A preintegrated surface is enough when scattering and the
        # clear finish are smaller than a pixel. Skip secondary lobes.
        for key in ("Subsurface Weight", "Sheen Weight", "Coat Weight"):
            bs.inputs[key].default_value = 0.0
        out.label = "Baked surface"
    feed(out.inputs[0], bs.outputs[0])
    mat["wide"] = wide
    mat["fast"] = bool(fast)
    mat["recipe"] = s.key
    mat["tile_metres"] = period
    mat["lod"] = "camera" if distance is None else str(distance)
    return mat
