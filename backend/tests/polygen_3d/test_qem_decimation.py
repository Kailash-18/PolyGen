"""Unit tests for QEM decimation, LOD chain, and topology cleaning."""
from app.polygen_3d.qem_math import compute_face_normal, plane_quadric
from app.polygen_3d.qem_decimator import QEMDecimator, DecimationConfig
from app.polygen_3d.lod_generator import generate_lod_chain
from app.polygen_3d.topology_cleaner import clean_mesh_topology
from app.polygen_3d.uv_seams import check_uv_seam_preservation
from app.polygen_3d.mesh_stats import compute_bounds

def test_face_normal_unit_length():
    n = compute_face_normal((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0))
    assert abs(n[2] - 1.0) < 1e-6

def test_plane_quadric():
    q = plane_quadric((0.0, 0.0, 2.0), (0.0, 0.0, 1.0))
    assert q == (0.0, 0.0, 1.0, -2.0)

def test_qem_decimate_500k_to_10k():
    dec = QEMDecimator(DecimationConfig(target_faces=10_000))
    res = dec.decimate(vertex_count=260_000, face_count=500_000)
    assert res["decimated_faces"] == 10_000
    assert res["ratio"] == 0.02

def test_lod_chain_generation():
    chain = generate_lod_chain(260_000, 500_000)
    assert len(chain) == 3
    assert [c["decimated_faces"] for c in chain] == [10_000, 5_000, 1_500]

def test_topology_cleaner():
    res = clean_mesh_topology(10_050, degenerate_count=50, duplicate_verts=12)
    assert res["cleaned_faces"] == 10_000
    assert res["is_manifold"] is True

def test_uv_seam_preservation():
    assert check_uv_seam_preservation(100, 2) == 0.98

def test_compute_bounds():
    b = compute_bounds([(0.0, 0.0, 0.0), (2.0, 3.0, 4.0)])
    assert b["extent"] == [2.0, 3.0, 4.0]
