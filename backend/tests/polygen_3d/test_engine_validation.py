"""Unit tests for game engine asset validation."""
from app.polygen_3d.engine_validator import validate_for_game_engine

def test_validate_unreal_pass():
    res = validate_for_game_engine(10_000, True, True, "unreal")
    assert res["passed"] is True
