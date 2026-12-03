"""
Week 3 Integrated Unit Verification Suite (stdlib unittest).
Validates QEM decimation prerequisites, tangent normal baking, ACES/AgX tone mapping,
HDRI staging luminance balance, glTF KHR materials, and binary rendering validation.
"""

import sys
import unittest
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.pipeline.normal_baker import HighToLowNormalBaker
from app.pipeline.tonemapper import HDRToneMapper
from app.pipeline.hdri_staging import HDRIStagingEngine
from app.pipeline.rendering_validator import RenderingValidationEngine
from app.pipeline.advanced_pbr import AdvancedPBRMaterial
from app.pipeline.draco_compression import DracoGeometryCompressor


class TestWeek3Integrated(unittest.TestCase):
    def test_tangent_basis_and_normal_baker(self):
        baker = HighToLowNormalBaker(resolution=64)
        verts = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0]], dtype=np.float64)
        faces = np.array([[0, 1, 2]], dtype=np.int64)
        uvs = np.array([[0.0, 0.0], [1.0, 0.0], [0.0, 1.0]], dtype=np.float64)

        tangents, bitangents = baker.compute_tangent_basis(verts, faces, uvs)
        self.assertEqual(tangents.shape, (3, 3))
        self.assertEqual(bitangents.shape, (3, 3))

        normals = np.array([[0, 0, 1], [0, 0, 1], [0, 0, 1]], dtype=np.float64)
        nmap = baker.bake_normal_map(verts, normals, verts, normals)
        self.assertEqual(nmap.shape, (64, 64, 3))

    def test_hdr_tonemapper_aces_and_agx(self):
        hdr = np.array([[[0.0, 0.5, 4.0], [1.5, 2.5, 8.0]]], dtype=np.float32)
        aces = HDRToneMapper.aces_filmic(hdr, exposure=1.0)
        agx = HDRToneMapper.agx_inset(hdr, exposure=1.0)
        bloom = HDRToneMapper.extract_bloom_mask(hdr, threshold=1.0)
        self.assertTrue(np.all((aces >= 0.0) & (aces <= 1.0)))
        self.assertTrue(np.all((agx >= 0.0) & (agx <= 1.0)))
        self.assertGreater(float(np.max(bloom)), 0.0)

    def test_hdri_luminance_balance(self):
        bal = HDRIStagingEngine.evaluate_luminance_balance("clean_industrial")
        self.assertTrue(bal["valid"])
        self.assertGreater(bal["contrast_ratio"], 1.0)
        bad = HDRIStagingEngine.evaluate_luminance_balance("nonexistent")
        self.assertFalse(bad["valid"])

    def test_glb_header_validator(self):
        res_bad = RenderingValidationEngine.validate_glb_bytes(b"bad")
        self.assertFalse(res_bad["valid"])
        fake_hdr = b"glTF" + (2).to_bytes(4, "little") + (12).to_bytes(4, "little")
        res_ok = RenderingValidationEngine.validate_glb_bytes(fake_hdr)
        self.assertTrue(res_ok["valid"])

    def test_khr_pbr_and_draco(self):
        mat = AdvancedPBRMaterial(name="Week3Clearcoat", clearcoat=0.8, transmission=0.2, ior=1.55)
        gltf_dict = mat.to_gltf_pbr_dict()
        self.assertIn("KHR_materials_clearcoat", gltf_dict["extensions"])
        comp = DracoGeometryCompressor().compress([[0, 0, 0], [1, 0, 0], [0, 1, 0]], [[0, 1, 2]])
        self.assertGreater(comp["space_saving_pct"], 0.0)


if __name__ == "__main__":
    unittest.main()
