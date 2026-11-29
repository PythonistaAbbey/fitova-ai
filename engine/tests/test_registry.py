from fitova_engine.registry import load_registry


def test_registry_loads_and_is_unique():
    reg = load_registry()
    ids = reg.ids()
    assert len(ids) == len(set(ids)) == 66
    assert "draft" in reg.status


def test_bilateral_measurements_are_independent():
    reg = load_registry()
    for base in ["arm_length", "sleeve_length", "upper_arm_circ", "calf_circ", "shoulder_length"]:
        left, right = reg.get(f"{base}_left"), reg.get(f"{base}_right")
        assert left.side == "left" and right.side == "right"
        assert "left" in (left.start_landmark or left.level_landmark)


def test_section_21_targets_are_recorded():
    reg = load_registry()
    targets = {d.id: d.provisional_target_mae_cm for d in reg.definitions if d.provisional_target_mae_cm}
    assert targets["shoulder_width"] == 0.5
    assert targets["chest_circ"] == targets["natural_waist_circ"] == targets["full_hip_circ"] == 1.5
    assert targets["inseam"] == 1.0
    assert targets["sleeve_length_left"] == 0.7


def test_manual_first_definitions_are_not_mesh_methods():
    for d in load_registry().definitions:
        if d.feasibility == "tier_3_manual_first":
            assert d.method in {"manual_tape", "customer_preference"}, d.id
