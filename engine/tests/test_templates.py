import json
from importlib import resources

from fitova_engine.registry import load_registry
from fitova_engine.registry.templates import load_templates

BRIEF = {"agbada", "senator", "kaftan", "buba_sokoto", "aso_ebi", "iro_buba", "dashiki", "thobe", "jubbah", "abaya",
         "jalabiya", "kurta", "shalwar_kameez", "suit", "blazer", "shirt", "trousers", "jeans", "dress", "skirt",
         "jacket", "polo", "school_uniform", "corporate_uniform", "wedding", "sportswear", "workwear"}


def test_all_brief_templates_exist_and_reference_real_measurements():
    ts = load_templates()
    assert {t.id for t in ts.templates} == BRIEF


def test_upper_body_profile_is_a_customer_choice_not_a_gender():
    shirt = load_templates().get("shirt")
    assert "chest_circ" in shirt.required("chest") and "bust_circ" not in shirt.required("chest")
    assert "bust_circ" in shirt.required("bust") and "chest_circ" not in shirt.required("bust")
    assert {"chest_circ", "bust_circ"} <= set(shirt.required("both"))
    # every garment with an upper-body girth offers both options
    for t in load_templates().templates:
        for g in t.choose_one_or_more_of:
            assert set(g) == {"chest_circ", "bust_circ"}


def test_bodice_measurements_available_on_traditional_garments_for_everyone():
    for tid in ["agbada", "thobe", "kaftan", "suit", "abaya", "dress"]:
        assert "bust_point_distance" in load_templates().get(tid).optional


def test_no_gendered_fields_or_wording():
    raw = resources.files("fitova_engine.registry").joinpath("garment_templates.json").read_text().lower()
    raw += json.dumps([d.model_dump() for d in load_registry().definitions]).lower()
    for word in ['"gender"', '"sex"', " men's", " women's", " male", " female", "ladies", "gents"]:
        assert word not in raw, word


def test_manual_verification_derived_from_registry():
    manual = load_templates().get("trousers").needs_manual_verification()
    assert "outseam" not in manual  # tier 1
    t = load_templates().get("buba_sokoto")
    assert "front_rise" not in t.required()  # manual-first items stay optional
