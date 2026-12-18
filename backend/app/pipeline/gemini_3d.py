"""
Gemini-Guided Parametric 3D Blueprint Synthesizer
Converts any arbitrary natural language 3D object name into a structured multi-part
Y-up primitive & lathe-profile assembly, then constructs the 3D mesh via Trimesh.
"""

import json
import math
import re
import httpx
import numpy as np
import trimesh


SYSTEM_INSTRUCTION = """You are a senior 3D CAD & Technical Artist.
Decompose the requested 3D object into 10 to 24 clean, recognizable Y-up 3D geometric parts so that the assembled mesh clearly looks like the requested object from every 3D angle.

Rules:
- Y is UP (object rests cleanly on or near Y = 0, total major extent ~1.6 to 2.4 units).
- X is left/right width, Z is front(+Z)/back(-Z) depth.
- Prefer smooth sculpted forms ("sphere" ellipsoids, "capsule", "cylinder", "lathe") for curved ergonomic bodies, cushions, straps, and handles; reserve "box" for crisp panels/frames.
- Ensure all parts physically touch or overlap their parent parts cleanly (no disconnected floating pieces).
- Keep thin trims/louvers/struts at least 0.03 units thick so mesh decimation preserves them cleanly.
- Choose realistic natural object colors ([r, g, b, 255]) with authentic material contrast — avoid muddy pure black ([0,0,0]) or random rainbow colors.

Allowed part "type" values and their "dims" arrays:
- "box": [width_x, height_y, depth_z]
- "cylinder": [radius, height_y] (upright along Y; rotate 90 deg on X for Z-axis or 90 deg on Z for X-axis)
- "cone": [radius, height_y] (points along +Y)
- "sphere": [radius] (or [scale_x, scale_y, scale_z] ellipsoid radii)
- "torus": [major_radius, minor_radius] (ring lies flat in XZ plane; rotate 90 deg on X to stand upright)
- "capsule": [radius, height_y] (upright along Y)
- "lathe": [[r0, y0], [r1, y1], ...] (4 to 10 [radius, y] profile points revolved 360 deg around Y)

Return ONLY valid JSON with this exact schema:
{
  "name": "string",
  "parts": [
    {
      "name": "part_name",
      "type": "box|cylinder|cone|sphere|torus|capsule|lathe",
      "dims": [...],
      "position": [x, y, z],
      "rotation_deg": [rx, ry, rz],
      "color": [r, g, b, 255]
    }
  ]
}"""


def _rot_matrix_deg(rx: float, ry: float, rz: float) -> np.ndarray:
    return trimesh.transformations.euler_matrix(
        math.radians(rx), math.radians(ry), math.radians(rz), axes="sxyz"
    )


def _create_lathe_mesh(points_ry: list) -> trimesh.Trimesh:
    profile = np.asarray(points_ry, dtype=np.float64)
    if profile.ndim != 2 or profile.shape[1] != 2 or len(profile) < 2:
        return trimesh.creation.cylinder(radius=0.3, height=0.8, sections=24)
    profile[:, 0] = np.clip(profile[:, 0], 0.005, 5.0)
    # Build revolved surface cleanly
    sections = 28
    angles = np.linspace(0, 2 * math.pi, sections, endpoint=False)
    n_rings = len(profile)
    verts = []
    for r, y in profile:
        for a in angles:
            verts.append([r * math.cos(a), y, r * math.sin(a)])
    # Add bottom & top cap centers
    bottom_center_idx = len(verts)
    verts.append([0.0, float(profile[0, 1]), 0.0])
    top_center_idx = len(verts)
    verts.append([0.0, float(profile[-1, 1]), 0.0])

    faces = []
    for ring in range(n_rings - 1):
        row0 = ring * sections
        row1 = (ring + 1) * sections
        for s in range(sections):
            sn = (s + 1) % sections
            faces.append([row0 + s, row0 + sn, row1 + sn])
            faces.append([row0 + s, row1 + sn, row1 + s])

    for s in range(sections):
        sn = (s + 1) % sections
        faces.append([bottom_center_idx, sn, s])
        top_row = (n_rings - 1) * sections
        faces.append([top_center_idx, top_row + s, top_row + sn])

    mesh = trimesh.Trimesh(vertices=np.array(verts), faces=np.array(faces), process=True)
    trimesh.repair.fix_winding(mesh)
    return mesh


def build_mesh_from_blueprint(blueprint: dict) -> trimesh.Trimesh | None:
    parts_spec = blueprint.get("parts")
    if not isinstance(parts_spec, list) or len(parts_spec) == 0:
        return None

    meshes = []
    for item in parts_spec[:32]:
        try:
            ptype = str(item.get("type", "box")).lower().strip()
            dims = item.get("dims", [0.4, 0.4, 0.4])
            pos = item.get("position", [0.0, 0.0, 0.0])
            rot = item.get("rotation_deg", [0.0, 0.0, 0.0])
            col = item.get("color", [180, 185, 195, 255])

            if ptype == "box":
                ext = [max(0.03, float(dims[i])) if i < len(dims) else 0.3 for i in range(3)]
                m = trimesh.creation.box(extents=ext)
            elif ptype == "cylinder":
                r = max(0.025, float(dims[0])) if len(dims) > 0 else 0.2
                h = max(0.03, float(dims[1])) if len(dims) > 1 else 0.6
                m = trimesh.creation.cylinder(radius=r, height=h, sections=28)
                m.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [1, 0, 0]))
            elif ptype == "cone":
                r = max(0.025, float(dims[0])) if len(dims) > 0 else 0.25
                h = max(0.03, float(dims[1])) if len(dims) > 1 else 0.6
                m = trimesh.creation.cone(radius=r, height=h, sections=24)
                m.apply_transform(trimesh.transformations.rotation_matrix(-math.pi / 2, [1, 0, 0]))
            elif ptype == "sphere":
                if len(dims) >= 3:
                    m = trimesh.creation.icosphere(subdivisions=3, radius=1.0)
                    m.apply_scale([max(0.025, float(dims[0])), max(0.025, float(dims[1])), max(0.025, float(dims[2]))])
                else:
                    r = max(0.025, float(dims[0])) if len(dims) > 0 else 0.3
                    m = trimesh.creation.icosphere(subdivisions=3, radius=r)
            elif ptype == "torus":
                maj = max(0.045, float(dims[0])) if len(dims) > 0 else 0.4
                min_r = max(0.022, float(dims[1])) if len(dims) > 1 else 0.08
                m = trimesh.creation.torus(major_radius=maj, minor_radius=min_r, major_sections=32, minor_sections=16)
                m.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [1, 0, 0]))
            elif ptype == "capsule":
                r = max(0.015, float(dims[0])) if len(dims) > 0 else 0.15
                h = max(0.02, float(dims[1])) if len(dims) > 1 else 0.5
                m = trimesh.creation.capsule(radius=r, height=h, count=[16, 16])
                m.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [1, 0, 0]))
            elif ptype == "lathe":
                m = _create_lathe_mesh(dims)
            else:
                m = trimesh.creation.box(extents=[0.3, 0.3, 0.3])

            if len(rot) == 3:
                m.apply_transform(_rot_matrix_deg(float(rot[0]), float(rot[1]), float(rot[2])))
            if len(pos) == 3:
                m.apply_translation([float(pos[0]), float(pos[1]), float(pos[2])])

            rgba = [int(np.clip(int(c), 0, 255)) for c in (col[:4] if len(col) >= 4 else [*col[:3], 255])]
            m.visual.vertex_colors = np.tile(np.array(rgba, dtype=np.uint8), (len(m.vertices), 1))
            meshes.append(m)
        except Exception:
            continue

    if not meshes:
        return None
    return trimesh.util.concatenate(meshes)


def synthesize_with_gemini(prompt: str, api_key: str) -> trimesh.Trimesh | None:
    """Calls Gemini Flash to synthesize an exact multi-part 3D shape blueprint for any prompt."""
    key = (api_key or "").strip()
    if not key:
        return None

    from app.pipeline.custom_shapes import extract_subject_prompt
    clean_subject = extract_subject_prompt(prompt)

    model_configs = [
        ("gemini-3.1-flash-lite", {"temperature": 0.2, "responseMimeType": "application/json"}),
        ("gemini-flash-lite-latest", {"temperature": 0.2, "responseMimeType": "application/json"}),
        ("gemini-3.5-flash-lite", {"temperature": 0.2, "responseMimeType": "application/json"}),
        ("gemini-3.5-flash", {"temperature": 0.2, "responseMimeType": "application/json", "thinkingConfig": {"thinkingBudget": 0}}),
    ]

    for model_name, gen_cfg in model_configs:
        payload = {
            "system_instruction": {"parts": [{"text": SYSTEM_INSTRUCTION}]},
            "contents": [{"parts": [{"text": f"Design a detailed, accurate 3D model for: {clean_subject}"}]}],
            "generationConfig": gen_cfg,
        }
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={key}"
        try:
            with httpx.Client(timeout=18.0) as client:
                resp = client.post(url, json=payload)
                if resp.status_code != 200:
                    continue
                data = resp.json()
                parts = data["candidates"][0]["content"]["parts"]
                text = "".join(p.get("text", "") for p in parts if not p.get("thought"))
                mjson = re.search(r"\{.*\}", text, re.S)
                if not mjson:
                    continue
                blueprint = json.loads(mjson.group(0))
                built = build_mesh_from_blueprint(blueprint)
                if built is not None and len(built.faces) > 0:
                    return built
        except Exception:
            continue
    return None


def enhance_prompt_with_gemini(prompt: str, style_preset: str, api_key: str) -> tuple[str, str]:
    """Expands a terse object prompt into a rich, multi-part 3D CAD specification (returns (enhanced_text, source))."""
    raw = (prompt or "").strip()
    if not raw:
        return "", "fallback"

    key = (api_key or "").strip()
    if key:
        sys_prompt = (
            "You are a 3D product designer & technical artist. "
            "Rewrite the user's short object idea into a crisp, realistic, single-sentence 3D modeling prompt "
            "(20 to 38 words) specifying exact structural parts, ergonomic/curved contours, proportions, "
            "and realistic material colors (e.g. brushed aluminum, warm walnut wood, cognac leather, matte ABS, tinted glass). "
            "Return ONLY the enhanced prompt text with no quotes or markdown."
        )
        user_msg = f"Object: {raw}\nPreferred style: {style_preset}"
        for model_name, gen_cfg in (
            ("gemini-3.1-flash-lite", {"temperature": 0.45}),
            ("gemini-flash-lite-latest", {"temperature": 0.45}),
        ):
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={key}"
            try:
                with httpx.Client(timeout=10.0) as client:
                    resp = client.post(
                        url,
                        json={
                            "system_instruction": {"parts": [{"text": sys_prompt}]},
                            "contents": [{"parts": [{"text": user_msg}]}],
                            "generationConfig": gen_cfg,
                        },
                    )
                    if resp.status_code == 200:
                        parts = resp.json()["candidates"][0]["content"]["parts"]
                        text = "".join(p.get("text", "") for p in parts if not p.get("thought")).strip().strip('"\n` ')
                        if len(text) >= 12:
                            return text, "gemini"
            except Exception:
                continue

    # Deterministic local enhancement fallback if API key is empty or offline
    return (
        f"Detailed {raw} featuring sculpted ergonomic contours, articulated multi-part assembly, "
        f"clean mechanical joinery, satin matte body surfaces, warm accent trim, and brushed metal hardware "
        f"crafted in {style_preset} finish"
    ), "local"
