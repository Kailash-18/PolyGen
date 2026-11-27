"""UV seam preservation checker during QEM edge collapse."""
def check_uv_seam_preservation(seam_edges: int, collapsed_seam_edges: int) -> float:
    if seam_edges <= 0:
        return 1.0
    preserved = max(0, seam_edges - collapsed_seam_edges)
    return round(preserved / seam_edges, 4)
