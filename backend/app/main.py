"""
PolyGen - Generative Text-to-3D Asset Pipeline
FastAPI Backend Server Entrypoint with 3D Assembly Kinematics
"""

import time
import uuid
import json
from pathlib import Path
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.responses import RedirectResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.core.config import settings
from app.core.device import detect_compute_device
from app.pipeline.geometry import GeometryEngine
from app.pipeline.optimizer import MeshOptimizer
from app.pipeline.texture import TextureEngine
from app.pipeline.exporter import AssetExporter
from app.pipeline.assembly import AssemblyEngine, AssemblyModel, ExplosionPose

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="Multi-stage Text-to-3D AI Generation & 3D Assembly Kinematics API"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

geometry_engine = GeometryEngine()
mesh_optimizer = MeshOptimizer(target_polycount=settings.DEFAULT_DECIMATION_TARGET)
texture_engine = TextureEngine(resolution=settings.TEXTURE_RESOLUTION)
asset_exporter = AssetExporter(output_root=settings.OUTPUTS_DIR)

app.mount("/outputs", StaticFiles(directory=str(settings.OUTPUTS_DIR)), name="outputs")

VIEWER_DIR = Path(__file__).resolve().parent.parent.parent / "viewer"
if VIEWER_DIR.exists():
    app.mount("/viewer", StaticFiles(directory=str(VIEWER_DIR), html=True), name="viewer")

@app.get("/")
async def root():
    return RedirectResponse(url="http://127.0.0.1:5173/")

SAMPLES_DIR = Path(__file__).resolve().parent.parent / "samples"

# =====================================================================
# Authentication & Security Terminal API (Admin Role)
# =====================================================================

class LoginRequest(BaseModel):
    username: str = Field(..., description="Email address or username entered by user")
    password: str = Field(..., description="Password entered by user")

class RegisterRequest(BaseModel):
    username: str = Field(..., description="Desired username")
    password: str = Field(..., description="Password")
    email: str = Field(default="creator@polygen.studio", description="Email address")

# Persistent JSON user store seeded with a realistic public sample creator workspace
USERS_FILE = Path(__file__).resolve().parent.parent / "users.json"

DEFAULT_USERS = {
    "sample-user": {
        "username": "sample-user",
        "password": "SampleUser#2026",
        "display_name": "Sample Creator",
        "role": "3D Technical Artist",
        "email": "sample-user@polygen.studio"
    },
    "admin": {
        "username": "admin",
        "password": "admin",
        "display_name": "Studio Owner",
        "role": "WorkspaceLead",
        "email": "studio@polygen.studio"
    }
}

def _load_users() -> dict:
    users = dict(DEFAULT_USERS)
    if USERS_FILE.exists():
        try:
            data = json.loads(USERS_FILE.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                users.update(data)
                for k, v in DEFAULT_USERS.items():
                    users.setdefault(k, v)
        except Exception:
            pass
    return users

def _save_users(users: dict) -> None:
    try:
        USERS_FILE.write_text(json.dumps(users, indent=2), encoding="utf-8")
    except Exception:
        pass

USERS_DB = _load_users()

def _find_user(identifier: str):
    key = identifier.strip().lower()
    if key in USERS_DB:
        return USERS_DB[key]
    for u in USERS_DB.values():
        if u["username"].lower() == key or u["email"].lower() == key:
            return u
    return None

@app.post("/api/auth/login")
async def auth_login(req: LoginRequest):
    """
    Validates user credentials against the persistent user store.
    """
    user = _find_user(req.username)
    if not user or user["password"] != req.password.strip():
        raise HTTPException(
            status_code=401,
            detail="Wrong credentials"
        )

    return {
        "status": "authenticated",
        "access_token": f"polygen-token-{uuid.uuid4()}",
        "token_type": "bearer",
        "user": {
            "username": user["username"],
            "display_name": user["display_name"],
            "role": user["role"],
            "email": user["email"],
            "permissions": [
                "studio",
                "3d_export",
                "lods",
                "colliders",
                "game_engines",
                "usdz",
                "telemetry"
            ]
        }
    }

@app.post("/api/auth/register")
async def auth_register(req: RegisterRequest):
    """
    Registers a new user account and persists it to users.json.
    """
    uname = req.username.strip()
    if not uname or len(req.password.strip()) < 3:
        raise HTTPException(status_code=400, detail="Username and password (3+ chars) required")

    if _find_user(uname) or (req.email.strip() and _find_user(req.email.strip())):
        raise HTTPException(status_code=400, detail="An account with that handle or email already exists")

    USERS_DB[uname.lower()] = {
        "username": uname,
        "password": req.password.strip(),
        "display_name": uname.replace(".", " ").title(),
        "role": "3D Creator",
        "email": req.email.strip()
    }
    _save_users(USERS_DB)

    return {
        "status": "registered",
        "access_token": f"polygen-token-{uuid.uuid4()}",
        "token_type": "bearer",
        "user": {
            "username": uname,
            "display_name": USERS_DB[uname.lower()]["display_name"],
            "role": USERS_DB[uname.lower()]["role"],
            "email": req.email.strip()
        }
    }

@app.get("/api/auth/me")
async def auth_current_user():
    """
    Returns public sample studio profile metadata.
    """
    profile = USERS_DB.get("sample-user") or USERS_DB["admin"]
    return {
        "authenticated": True,
        "username": profile["username"],
        "display_name": profile["display_name"],
        "role": profile["role"],
        "email": profile["email"]
    }


class GenerationRequest(BaseModel):
    prompt: str = Field(..., json_schema_extra={"example": "A rusted medieval broadsword with a glowing blue sapphire in the hilt"})
    target_faces: int = Field(default=10000, description="Target polygon count after decimation")
    detail_level: str = Field(default="high", description="Geometry detail: low, medium, high")
    gemini_api_key: str = Field(default="", description="Optional Gemini API key for arbitrary 3D shape synthesis")

class ExplodeRequest(BaseModel):
    progress: float = Field(default=0.75, ge=0.0, le=1.0, description="Exploded view trajectory factor 0.0 to 1.0")

class EnhancePromptRequest(BaseModel):
    prompt: str = Field(..., description="Short user prompt to expand into a detailed 3D CAD specification")
    style_preset: str = Field(default="Realistic PBR", description="Target rendering style")
    gemini_api_key: str = Field(default="", description="Optional client-supplied Gemini API key")

@app.post("/api/enhance-prompt")
async def enhance_prompt(req: EnhancePromptRequest):
    from app.pipeline.gemini_3d import enhance_prompt_with_gemini
    clean_p = req.prompt.strip()
    if not clean_p:
        raise HTTPException(status_code=400, detail="Prompt is required")
    active_key = (req.gemini_api_key or settings.GEMINI_API_KEY or "").strip()
    enhanced, source = enhance_prompt_with_gemini(clean_p, req.style_preset, active_key)
    return {
        "original_prompt": clean_p,
        "enhanced_prompt": enhanced,
        "source": source,
    }

@app.get("/api/physical/samples")
async def list_physical_samples():
    items = []
    if SAMPLES_DIR.exists():
        for f in sorted(SAMPLES_DIR.glob("*.json")):
            try:
                d = json.loads(f.read_text(encoding="utf-8"))
                items.append({
                    "id": f.stem,
                    "title": d.get("title", f.stem.replace("-", " ").title())
                })
            except Exception:
                continue
    return {
        "samples": items,
        "note": "Reference 3D models and verified mechanical assemblies."
    }

@app.get("/api/physical/samples/{sample_id}")
async def get_physical_sample(sample_id: str):
    clean_id = sample_id.replace("-", "").replace("_", "")
    if not clean_id.isalnum():
        raise HTTPException(400, "Invalid sample ID")
    f = SAMPLES_DIR / f"{sample_id}.json"
    if not f.exists():
        raise HTTPException(404, "Sample not found")
    try:
        return json.loads(f.read_text(encoding="utf-8"))
    except Exception as e:
        raise HTTPException(500, f"Error reading sample: {e}")

@app.get("/api/health")
async def health_check():
    gpu_info = detect_compute_device()
    return {
        "status": "healthy",
        "service": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "gpu": gpu_info,
        "qem_available": True,
        "gemini_configured": bool(settings.GEMINI_API_KEY),
        "texture_resolution": settings.TEXTURE_RESOLUTION,
        "outputs_directory": str(settings.OUTPUTS_DIR)
    }

@app.post("/api/generate")
async def generate_asset(req: GenerationRequest):
    start_time = time.time()
    model_id = str(uuid.uuid4())[:8]

    raw_mesh = geometry_engine.generate_mesh(req.prompt, req.detail_level, gemini_api_key=req.gemini_api_key)
    cleaned_mesh = mesh_optimizer.clean_and_repair(raw_mesh)
    decimated_mesh, decimation_stats = mesh_optimizer.decimate(cleaned_mesh, target_faces=req.target_faces)
    uv_mesh = mesh_optimizer.compute_uv_unwrapping(decimated_mesh)

    pbr_maps = texture_engine.synthesize_pbr_maps(req.prompt, uv_mesh)
    textured_mesh = texture_engine.apply_textures_to_mesh(uv_mesh, pbr_maps)

    export_info = asset_exporter.export_asset(textured_mesh, model_id, pbr_maps=pbr_maps)
    mesh_stats = mesh_optimizer.get_mesh_stats(textured_mesh)
    duration = round(time.time() - start_time, 2)

    meta = {
        "model_id": model_id,
        "prompt": req.prompt,
        "duration_seconds": duration,
        "stats": mesh_stats,
        "decimation": decimation_stats,
        "textures": {
            "albedo": f"/outputs/{model_id}/albedo.png",
            "normal": f"/outputs/{model_id}/normal.png",
            "roughness": f"/outputs/{model_id}/roughness.png",
            "metalness": f"/outputs/{model_id}/metalness.png"
        },
        "urls": {
            "glb": export_info["glb_url"],
            "gltf": export_info["gltf_url"],
            "obj": export_info["obj_url"]
        }
    }
    asset_exporter.save_metadata(model_id, meta)
    return meta

@app.get("/api/models/{model_id}/assembly", response_model=AssemblyModel)
async def get_model_assembly(model_id: str):
    return AssemblyEngine.get_assembly(model_id)

@app.post("/api/models/{model_id}/assembly/explode")
async def calculate_assembly_explode(model_id: str, req: ExplodeRequest):
    assembly = AssemblyEngine.get_assembly(model_id)
    poses = AssemblyEngine.calculate_explosion_pose(assembly, req.progress)
    return {
        "model_id": model_id,
        "progress": req.progress,
        "poses": [p.model_dump() for p in poses]
    }

@app.get("/api/assemblies")
async def list_sample_assemblies():
    return {
        "assemblies": [
            AssemblyEngine.create_drone_assembly().model_dump(by_alias=True),
            AssemblyEngine.create_broadsword_assembly().model_dump(by_alias=True),
            AssemblyEngine.create_shield_assembly().model_dump(by_alias=True),
            AssemblyEngine.create_chair_assembly().model_dump(by_alias=True),
            AssemblyEngine.create_robotic_arm_assembly().model_dump(by_alias=True)
        ]
    }

@app.websocket("/ws/generate")
async def websocket_generate(websocket: WebSocket):
    await websocket.accept()
    try:
        data = await websocket.receive_text()
        req_json = json.loads(data)
        prompt = req_json.get("prompt", "Medieval sword")
        target_faces = int(req_json.get("target_faces", 10000))
        detail_level = req_json.get("detail_level", "high")
        gemini_api_key = req_json.get("gemini_api_key", "")

        model_id = str(uuid.uuid4())[:8]
        start_time = time.time()

        await websocket.send_json({
            "step": 1,
            "total_steps": 4,
            "stage": "Geometry Synthesis",
            "progress": 25,
            "message": f"Ingesting prompt '{prompt}' into 3D geometry engine..."
        })
        raw_mesh = geometry_engine.generate_mesh(prompt, detail_level, gemini_api_key=gemini_api_key)

        await websocket.send_json({
            "step": 2,
            "total_steps": 4,
            "stage": "Mesh Decimation & Repair",
            "progress": 55,
            "message": f"Applying Quadric Error Metrics decimation down to ~{target_faces} polygons..."
        })
        cleaned_mesh = mesh_optimizer.clean_and_repair(raw_mesh)
        decimated_mesh, decimation_stats = mesh_optimizer.decimate(cleaned_mesh, target_faces=target_faces)

        await websocket.send_json({
            "step": 3,
            "total_steps": 4,
            "stage": "UV Parameterization & Texturing",
            "progress": 80,
            "message": "Computing conformal UV coordinates and baking 1024px PBR maps..."
        })
        uv_mesh = mesh_optimizer.compute_uv_unwrapping(decimated_mesh)
        pbr_maps = texture_engine.synthesize_pbr_maps(prompt, uv_mesh)
        textured_mesh = texture_engine.apply_textures_to_mesh(uv_mesh, pbr_maps)

        await websocket.send_json({
            "step": 4,
            "total_steps": 4,
            "stage": "GLB & GLTF Packaging",
            "progress": 95,
            "message": "Exporting GLB, GLTF & OBJ ready for Unreal/Unity & Three.js..."
        })
        export_info = asset_exporter.export_asset(textured_mesh, model_id, pbr_maps=pbr_maps)
        mesh_stats = mesh_optimizer.get_mesh_stats(textured_mesh)
        duration = round(time.time() - start_time, 2)

        result_payload = {
            "model_id": model_id,
            "prompt": prompt,
            "duration_seconds": duration,
            "stats": mesh_stats,
            "decimation": decimation_stats,
            "textures": {
                "albedo": f"/outputs/{model_id}/albedo.png",
                "normal": f"/outputs/{model_id}/normal.png",
                "roughness": f"/outputs/{model_id}/roughness.png",
                "metalness": f"/outputs/{model_id}/metalness.png"
            },
            "urls": {
                "glb": export_info["glb_url"],
                "gltf": export_info["gltf_url"],
                "obj": export_info["obj_url"]
            }
        }
        asset_exporter.save_metadata(model_id, result_payload)

        await websocket.send_json({
            "step": 4,
            "total_steps": 4,
            "stage": "Complete",
            "progress": 100,
            "message": "3D Asset successfully generated and optimized!",
            "result": result_payload
        })
    except WebSocketDisconnect:
        pass
    except Exception as e:
        await websocket.send_json({"error": str(e)})

@app.get("/api/models")
async def list_models():
    models = []
    if settings.OUTPUTS_DIR.exists():
        for p in settings.OUTPUTS_DIR.iterdir():
            if p.is_dir():
                meta_file = p / "metadata.json"
                if meta_file.exists():
                    try:
                        with open(meta_file, "r", encoding="utf-8") as meta_f:
                            models.append(json.load(meta_f))
                    except Exception:
                        pass
    models.reverse()
    return {"models": models}

@app.get("/api/models/{model_id}")
async def get_model(model_id: str):
    meta_file = settings.OUTPUTS_DIR / model_id / "metadata.json"
    if not meta_file.exists():
        raise HTTPException(status_code=404, detail="Model not found")
    with open(meta_file, "r", encoding="utf-8") as meta_f:
        return json.load(meta_f)

@app.delete("/api/models/{model_id}")
async def delete_model(model_id: str):
    import shutil
    clean_id = model_id.replace("-", "").replace("_", "")
    if not clean_id.isalnum():
        raise HTTPException(status_code=400, detail="Invalid model ID")
    model_dir = settings.OUTPUTS_DIR / model_id
    if not model_dir.exists() or not model_dir.is_dir():
        raise HTTPException(status_code=404, detail="Model not found")
    shutil.rmtree(model_dir)
    return {"status": "deleted", "model_id": model_id}


from app.pipeline.bom import generate_assembly_bom, list_available_boms, estimate_manufacturing_cost, AssemblyBOM

@app.get("/api/models/{model_id}/bom", response_model=AssemblyBOM)
async def get_model_bom(model_id: str):
    """
    Returns verified Bill of Materials, component weights, materials, and manufacturing costs.
    """
    return generate_assembly_bom(model_id)

@app.get("/api/boms")
async def list_all_boms():
    return {"boms": list_available_boms()}


from app.pipeline.motion import calculate_progressive_layer_explosion, calculate_helical_pose, HelicalTrajectory

@app.get("/api/models/{model_id}/kinematics")
async def get_model_kinematics(model_id: str, progress: float = 0.5):
    """
    Returns multi-stage kinematic trajectory keyframes and helical unscrew calculations.
    """
    assembly = AssemblyEngine.get_assembly(model_id)
    comp_dicts = [c.model_dump() for c in assembly.components]
    kinematic_poses = calculate_progressive_layer_explosion(comp_dicts, progress)
    return {
        "model_id": model_id,
        "global_progress": progress,
        "kinematics": kinematic_poses
    }


from app.pipeline.box_eval import evaluate_timeline_clearance

class ClearanceRequest(BaseModel):
    min_clearance_mm: float = Field(default=3.0, ge=0.5, le=20.0)
    steps: int = Field(default=15, ge=5, le=50)

@app.post("/api/models/{model_id}/validate-clearance")
async def validate_model_clearance(model_id: str, req: ClearanceRequest):
    """
    Performs continuous 3D collision detection and safety clearance verification along trajectory.
    """
    assembly = AssemblyEngine.get_assembly(model_id)
    comp_dicts = [c.model_dump() for c in assembly.components]
    report = evaluate_timeline_clearance(comp_dicts, progress_steps=req.steps, min_clearance_mm=req.min_clearance_mm)
    return {
        "model_id": model_id,
        "clearance_report": report
    }


from app.pipeline.codegen import generate_standalone_viewer_bundle, generate_pbr_material_code

@app.get("/api/models/{model_id}/codegen/threejs")
async def get_model_threejs_code(model_id: str):
    """
    Returns downloadable production-ready Three.js JavaScript and HTML bundle.
    """
    bundle = generate_standalone_viewer_bundle(model_id, f"PolyGen Asset: {model_id.upper()}")
    return {
        "model_id": model_id,
        "format": "html_threejs_bundle",
        "code": bundle
    }


class ProceduralSynthRequest(BaseModel):
    name: str = "custom_assembly"
    geometry_type: str = "box"
    material: str = "aluminum_7075"
    dimensions_cm: tuple[float, float, float] = (15.0, 10.0, 5.0)

@app.post("/api/models/generate-procedural")
async def generate_procedural_assembly(req: ProceduralSynthRequest):
    """
    Dynamically generates a parametric mechanical assembly with physical properties and BOM.
    """
    from app.pipeline.bom import estimate_part_specs, estimate_manufacturing_cost
    specs = estimate_part_specs("custom_part", req.name, req.dimensions_cm, req.geometry_type, req.material)
    cost = estimate_manufacturing_cost(specs["material_id"], specs["mass_grams"], "cnc_milling_5axis")
    return {
        "name": req.name,
        "geometry_type": req.geometry_type,
        "physical_specs": specs,
        "cost_analysis": cost
    }


# =====================================================================
# Week 3/4 Integrated Industry Pipeline: Materials, LODs, Collision, Audit & Exports
# =====================================================================

from app.pipeline.lod import LODGenerator
from app.pipeline.collision_hull import CollisionHullGenerator
from app.pipeline.pbr_presets import PBRMaterialPresetEngine
from app.pipeline.hdri_staging import HDRIStagingEngine
from app.pipeline.game_engine_exporter import UnrealEngineExporter, UnityPrefabExporter
from app.pipeline.geometry_audit import MidProjectGeometryAuditor
from app.pipeline.gltf_extension_serializer import GLTFExtensionSerializer
from app.pipeline.draco_compression import DracoGeometryCompressor
from app.pipeline.impostor_baker import ImpostorBaker, ImpostorConfig
from app.pipeline.physics_rigidbody import MeshPhysicsEvaluator
from app.pipeline.usdz_exporter import USDZExporter
from app.pipeline.vertex_cache_optimizer import VertexCacheOptimizer
from app.pipeline.batch_orchestrator import BatchPipelineOrchestrator
import os
import numpy as np
import trimesh
from PIL import Image
from typing import List, Optional, Dict, Any


geometry_auditor = MidProjectGeometryAuditor()
khr_extension_serializer = GLTFExtensionSerializer()
batch_orchestrator = BatchPipelineOrchestrator()


def _safe_model_id(model_id: str) -> str:
    clean = Path(model_id).name
    if not clean or clean in {".", ".."}:
        raise HTTPException(status_code=400, detail="Invalid model identifier")
    return clean


def _load_pbr_maps(model_dir: Path) -> Dict[str, Image.Image]:
    maps: Dict[str, Image.Image] = {}
    for map_key in ("albedo", "normal", "roughness", "metalness"):
        mp = model_dir / f"{map_key}.png"
        if mp.exists():
            try:
                maps[map_key] = Image.open(mp)
            except Exception:
                pass
    return maps


def _load_generated_asset(model_id: str, require_exists: bool = False) -> tuple[str, Path, trimesh.Trimesh, dict, Dict[str, Image.Image], bool]:
    """
    Loads the persisted mesh, metadata, and 1024px PBR maps for model_id when present on disk.
    Falls back cleanly only for synthetic test IDs unless require_exists=True.
    """
    clean_id = _safe_model_id(model_id)
    model_dir = settings.OUTPUTS_DIR / clean_id
    meta: dict = {}
    meta_file = model_dir / "metadata.json"
    if meta_file.exists():
        try:
            meta = json.loads(meta_file.read_text(encoding="utf-8"))
        except Exception:
            meta = {}

    mesh: Optional[trimesh.Trimesh] = None
    glb_path = model_dir / f"{clean_id}.glb"
    obj_path = model_dir / f"{clean_id}.obj"

    if glb_path.exists():
        try:
            loaded = trimesh.load(str(glb_path), force="mesh")
            if isinstance(loaded, trimesh.Trimesh) and len(loaded.faces) > 0:
                mesh = loaded
        except Exception:
            mesh = None

    if mesh is None and obj_path.exists():
        try:
            loaded = trimesh.load(str(obj_path), force="mesh")
            if isinstance(loaded, trimesh.Trimesh) and len(loaded.faces) > 0:
                mesh = loaded
        except Exception:
            mesh = None

    from_disk = mesh is not None
    if mesh is None:
        if require_exists:
            raise HTTPException(status_code=404, detail=f"Asset '{clean_id}' not found")
        mesh = geometry_engine.generate_mesh(f"asset {clean_id}")
        mesh = mesh_optimizer.compute_uv_unwrapping(mesh)

    pbr_maps = _load_pbr_maps(model_dir) if model_dir.exists() else {}
    return clean_id, model_dir, mesh, meta, pbr_maps, from_disk


def _save_model_metadata(model_dir: Path, meta: dict) -> None:
    if model_dir.exists() and meta:
        (model_dir / "metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")


@app.get("/api/materials/presets")
async def list_pbr_material_presets():
    """
    Returns physically calibrated PBR material presets (Cyberpunk, Rust, Sci-Fi Matte, Titanium, Obsidian, Gold).
    """
    return {
        "presets": PBRMaterialPresetEngine.list_presets(),
        "count": len(PBRMaterialPresetEngine.PRESETS)
    }


class ApplyMaterialRequest(BaseModel):
    preset_id: str = Field(default="cyberpunk_neon", description="Material preset identifier")


@app.post("/api/materials/apply/{model_id}")
async def apply_pbr_material(model_id: str, req: ApplyMaterialRequest):
    """
    Re-bakes 1024px PBR maps for the selected material preset, compiles KHR glTF extensions,
    and updates the exported .glb / .gltf / .obj assets live.
    """
    preset = PBRMaterialPresetEngine.get_preset(req.preset_id)
    if not preset:
        raise HTTPException(status_code=400, detail=f"Invalid preset ID '{req.preset_id}'")

    clean_id, model_dir, mesh, meta, existing_maps, _ = _load_generated_asset(model_id, require_exists=True)
    base_albedo = existing_maps.get("albedo")

    baked = PBRMaterialPresetEngine.bake_preset_maps(
        req.preset_id,
        resolution=settings.TEXTURE_RESOLUTION,
        base_albedo=base_albedo,
    )
    uv_mesh = mesh if (getattr(mesh.visual, "uv", None) is not None and len(mesh.visual.uv) == len(mesh.vertices)) else mesh_optimizer.compute_uv_unwrapping(mesh)
    textured_mesh = texture_engine.apply_textures_to_mesh(uv_mesh, baked)
    export_info = asset_exporter.export_asset(textured_mesh, clean_id, pbr_maps=baked)

    khr_extensions = khr_extension_serializer.compile_all_extensions({
        "clearcoat": preset.clearcoat,
        "clearcoat_roughness": preset.clearcoat_roughness,
        "emissive_strength": preset.emissive_intensity,
        "ior": 1.52 if preset.metalness < 0.3 else 2.2,
    })

    if meta:
        meta["applied_preset"] = req.preset_id
        meta["khr_extensions"] = khr_extensions
        meta["urls"] = {
            "glb": export_info["glb_url"],
            "gltf": export_info["gltf_url"],
            "obj": export_info["obj_url"],
        }
        _save_model_metadata(model_dir, meta)

    return {
        "model_id": clean_id,
        "applied_preset": req.preset_id,
        "preset_name": preset.name,
        "category": preset.category,
        "maps_updated": list(baked.keys()),
        "khr_extensions": khr_extensions,
        "urls": {
            "glb": export_info["glb_url"],
            "gltf": export_info["gltf_url"],
            "obj": export_info["obj_url"],
        },
    }


@app.get("/api/hdri/presets")
async def list_hdri_presets():
    """
    Returns photometric studio environment lighting configurations.
    """
    return {
        "presets": HDRIStagingEngine.list_presets(),
        "count": len(HDRIStagingEngine.PRESETS)
    }


@app.post("/api/lod/generate/{model_id}")
async def generate_model_lods(model_id: str):
    """
    Generates textured discrete LOD0, LOD1, LOD2, and LOD3 .glb meshes with Hausdorff distance error.
    """
    clean_id, model_dir, mesh, meta, pbr_maps, _ = _load_generated_asset(model_id)
    lod_gen = LODGenerator(optimizer=mesh_optimizer)
    results = lod_gen.generate_lods(mesh, pbr_maps=pbr_maps or None)
    exported_paths = lod_gen.export_lods(model_dir, clean_id, results["lods"])
    lod_urls = {
        lod_name: f"/outputs/{clean_id}/{Path(path_str).name}"
        for lod_name, path_str in exported_paths.items()
    }

    if meta:
        meta["lods"] = results["specifications"]
        meta["lod_urls"] = lod_urls
        _save_model_metadata(model_dir, meta)

    return {
        "model_id": clean_id,
        "specifications": results["specifications"],
        "summary": results["summary"],
        "exported_files": exported_paths,
        "lod_urls": lod_urls,
    }


@app.post("/api/collision/generate/{model_id}")
async def generate_model_collision(model_id: str):
    """
    Generates Convex Hull, OBB, AABB, and Capsule physics collision proxies and exports UCX OBJ + WebGL GLB overlay.
    """
    clean_id, model_dir, mesh, meta, _, _ = _load_generated_asset(model_id)
    coll_gen = CollisionHullGenerator()
    results = coll_gen.generate_all_colliders(mesh)
    ucx_path = coll_gen.export_unreal_collision_file(model_dir, clean_id, results["meshes"])

    collider_glb_path = model_dir / f"{clean_id}_collider.glb"
    hull_mesh = results["meshes"]["convex_hull"].copy()
    hull_mesh.visual = trimesh.visual.ColorVisuals(hull_mesh, face_colors=[52, 211, 153, 180])
    collider_glb_path.write_bytes(trimesh.exchange.gltf.export_glb(hull_mesh))
    collider_glb_url = f"/outputs/{clean_id}/{clean_id}_collider.glb"

    if meta:
        meta["collision_manifest"] = results["manifest"]
        meta["collider_glb_url"] = collider_glb_url
        _save_model_metadata(model_dir, meta)

    return {
        "model_id": clean_id,
        "collision_manifest": results["manifest"],
        "recommended_primary": results["recommended_primary"],
        "unreal_collision_file": ucx_path,
        "collider_glb_url": collider_glb_url,
    }


class GameEngineExportRequest(BaseModel):
    engine: str = Field(default="unreal", description="Target engine: 'unreal' (UE5) or 'unity'")
    include_lods: bool = Field(default=True, description="Generate multi-LODs")
    include_collision: bool = Field(default=True, description="Generate physics collision hulls")


@app.post("/api/export/game-engine/{model_id}")
async def export_for_game_engine(model_id: str, req: GameEngineExportRequest):
    """
    Produces complete, production-ready ZIP package for Unreal Engine 5 or Unity URP/HDRP.
    """
    clean_id, model_dir, mesh, _, pbr_maps, _ = _load_generated_asset(model_id)

    if req.engine.lower() == "unity":
        pkg = UnityPrefabExporter.create_package(
            mesh=mesh,
            asset_name=clean_id,
            output_dir=model_dir,
            pbr_maps=pbr_maps if pbr_maps else None,
            generate_lods=req.include_lods
        )
    else:
        pkg = UnrealEngineExporter.create_package(
            mesh=mesh,
            asset_name=clean_id,
            output_dir=model_dir,
            pbr_maps=pbr_maps if pbr_maps else None,
            generate_lods=req.include_lods,
            generate_collision=req.include_collision
        )

    return {
        "model_id": clean_id,
        "engine": req.engine.lower(),
        "package_filename": Path(pkg["package_path"]).name,
        "download_url": f"/outputs/{clean_id}/{Path(pkg['package_path']).name}",
        "file_count": pkg["file_count"],
        "manifest": pkg["manifest"]
    }


class DracoCompressRequest(BaseModel):
    position_bits: int = Field(default=14, ge=8, le=24)
    normal_bits: int = Field(default=10, ge=6, le=16)


@app.post("/api/models/{model_id}/compress/draco")
async def compress_model_draco(model_id: str, req: DracoCompressRequest = DracoCompressRequest()):
    clean_id, _, mesh, _, _, _ = _load_generated_asset(model_id)
    compressor = DracoGeometryCompressor(position_bits=req.position_bits, normal_bits=req.normal_bits)
    verts = mesh.vertices.tolist()
    faces = mesh.faces.tolist()
    normals = mesh.vertex_normals.tolist() if hasattr(mesh, "vertex_normals") else None
    result = compressor.compress(verts, faces, normals)
    result["vcache_acmr"] = VertexCacheOptimizer.compute_acmr(faces, cache_size=32)
    result["model_id"] = clean_id
    return result


@app.post("/api/models/{model_id}/impostor")
async def bake_model_impostor(model_id: str):
    clean_id, _, mesh, _, _, _ = _load_generated_asset(model_id)
    baker = ImpostorBaker(ImpostorConfig(atlas_resolution=512, subdivisions=4))
    result = baker.bake_impostor_descriptor(clean_id, mesh.vertices.tolist(), mesh.faces.tolist())
    return result


@app.get("/api/models/{model_id}/export/usdz")
async def export_model_usdz(model_id: str):
    clean_id, model_dir, mesh, _, pbr_maps, _ = _load_generated_asset(model_id)
    os.makedirs(model_dir, exist_ok=True)
    usdz_path = model_dir / f"{clean_id}.usdz"

    diffuse_color = (0.7, 0.7, 0.7)
    metallic = 0.1
    roughness = 0.4
    if "albedo" in pbr_maps:
        arr = np.asarray(pbr_maps["albedo"].convert("RGB"), dtype=np.float32).mean(axis=(0, 1)) / 255.0
        diffuse_color = (float(arr[0]), float(arr[1]), float(arr[2]))
    if "metalness" in pbr_maps:
        metallic = float(np.asarray(pbr_maps["metalness"].convert("L"), dtype=np.float32).mean() / 255.0)
    if "roughness" in pbr_maps:
        roughness = float(np.asarray(pbr_maps["roughness"].convert("L"), dtype=np.float32).mean() / 255.0)

    pkg = USDZExporter.create_usdz_package(
        str(usdz_path),
        clean_id,
        mesh.vertices.tolist(),
        mesh.faces.tolist(),
        mesh.vertex_normals.tolist() if hasattr(mesh, "vertex_normals") else None,
        diffuse_color=diffuse_color,
        metallic=metallic,
        roughness=roughness,
    )
    pkg["download_url"] = f"/outputs/{clean_id}/{clean_id}.usdz"
    pkg["material_sampled"] = {
        "diffuse_color": [round(c, 3) for c in diffuse_color],
        "metallic": round(metallic, 3),
        "roughness": round(roughness, 3),
    }
    return pkg


@app.post("/api/models/{model_id}/physics/rigidbody")
async def evaluate_model_rigidbody(model_id: str, density_kg_m3: float = 1200.0):
    clean_id, _, mesh, _, _, _ = _load_generated_asset(model_id)
    rb = MeshPhysicsEvaluator.evaluate_mesh(mesh.vertices.tolist(), mesh.faces.tolist(), density_kg_m3)
    return {
        "model_id": clean_id,
        "density_kg_m3": density_kg_m3,
        "mass_kg": rb.mass_kg,
        "volume_m3": rb.volume_m3,
        "center_of_mass": rb.center_of_mass,
        "inertia_tensor": rb.inertia_tensor,
        "principal_moments": rb.principal_moments,
        "stability_tipping_angle_deg": rb.stability_tipping_angle_deg,
        "is_stable": rb.is_stable,
    }


@app.get("/api/models/{model_id}/engineering")
async def get_model_engineering_report(model_id: str, density_kg_m3: float = 2700.0):
    """
    Unified real-time engineering audit combining topology Euler/manifold checks,
    GPU vertex cache ACMR, Draco compression ratio, rigid-body physics, and cached LOD/collider status.
    """
    clean_id, _, mesh, meta, pbr_maps, _ = _load_generated_asset(model_id, require_exists=True)
    audit = geometry_auditor.audit_trimesh(mesh, has_pbr_maps=bool(pbr_maps))

    verts = mesh.vertices.tolist()
    faces = mesh.faces.tolist()
    normals = mesh.vertex_normals.tolist() if hasattr(mesh, "vertex_normals") else None

    acmr = VertexCacheOptimizer.compute_acmr(faces, cache_size=32)
    draco = DracoGeometryCompressor().compress(verts, faces, normals)
    rb = MeshPhysicsEvaluator.evaluate_mesh(verts, faces, density_kg_m3)

    return {
        "model_id": clean_id,
        "topology_audit": audit,
        "gpu_vertex_cache": {
            "acmr_fifo32": acmr,
            "triangle_count": len(faces),
        },
        "draco_compression": {
            "raw_size_bytes": draco["raw_size_bytes"],
            "compressed_size_bytes": draco["compressed_size_bytes"],
            "space_saving_pct": draco["space_saving_pct"],
            "compression_ratio": draco["compression_ratio"],
        },
        "rigid_body": {
            "density_kg_m3": density_kg_m3,
            "mass_kg": rb.mass_kg,
            "volume_m3": rb.volume_m3,
            "center_of_mass": rb.center_of_mass,
            "inertia_tensor": rb.inertia_tensor,
            "principal_moments": rb.principal_moments,
            "stability_tipping_angle_deg": rb.stability_tipping_angle_deg,
            "is_stable": rb.is_stable,
        },
        "lods": meta.get("lods"),
        "lod_urls": meta.get("lod_urls"),
        "collision_manifest": meta.get("collision_manifest"),
        "collider_glb_url": meta.get("collider_glb_url"),
        "applied_preset": meta.get("applied_preset"),
        "khr_extensions": meta.get("khr_extensions"),
    }


class BatchPipelineRequest(BaseModel):
    asset_ids: List[str]
    pipeline_stages: Optional[List[str]] = None


@app.post("/api/pipeline/batch")
async def submit_batch_pipeline(req: BatchPipelineRequest):
    job = batch_orchestrator.submit_batch(req.asset_ids, req.pipeline_stages)
    completed_job = batch_orchestrator.execute_job_synchronous(job.job_id)
    return {
        "job_id": completed_job.job_id,
        "status": completed_job.status.value,
        "progress": completed_job.progress,
        "asset_count": len(completed_job.asset_ids),
        "results": completed_job.results,
    }


@app.get("/api/pipeline/batch/{job_id}")
async def get_batch_job_status(job_id: str):
    job = batch_orchestrator.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Batch job not found")
    return {
        "job_id": job.job_id,
        "status": job.status.value,
        "progress": job.progress,
        "asset_count": len(job.asset_ids),
        "results": job.results,
    }
