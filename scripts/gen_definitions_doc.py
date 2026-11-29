"""Generate docs/MEASUREMENT_DEFINITIONS.md from the registry (the registry JSON is the source of truth).

Usage: python scripts/gen_definitions_doc.py [--check]
"""
from __future__ import annotations

import sys
from pathlib import Path

from fitova_engine.registry import load_registry

OUT = Path(__file__).resolve().parents[1] / "docs" / "MEASUREMENT_DEFINITIONS.md"

HEADER = """# FITOVA AI: Measurement Definitions

> Generated from `engine/fitova_engine/registry/definitions.json` by `scripts/gen_definitions_doc.py`.
> Do not edit by hand. Registry version **{version}**. Status: *{status}*.

## How to read this

* **Definition key** = `id@vN`. Any change to landmarks, plane, posture or method bumps the version, and
  validation records are tied to a version (a changed definition must be re-validated).
* **Kind / method**
  * `tape_circumference_plane_section`: perimeter of the convex hull of the closed body cross-section in the stated
    plane. A tape bridges concavities, so this is the hull and not the raw contour. Estimated either from a mesh
    section or from multi-view silhouette widths (Cauchy), see `ARCHITECTURE.md` §5.1.
  * `surface_path_length`: length of the shortest path on the body surface between the landmarks along the stated route.
  * `euclidean_landmark_distance`: straight-line 3D distance between landmarks.
  * `vertical_height_difference`: difference of the landmarks' heights along the body's vertical axis.
  * `angle_between_vectors`: angle in degrees, as stated in the notes.
  * `manual_tape` / `customer_preference`: not estimated by the engine.
* **Feasibility**
  * `tier_1_candidate`: plausible from the standard rotation scan. Still needs validation before production use.
  * `tier_2_specialized`: needs a specialised capture, or is likely to need tailor confirmation.
  * `tier_3_manual_first`: the engine never outputs a value (occluded anatomy, seated posture, or a preference).
* **ISO 8559-1 term**: closest term in ISO 8559-1:2017. These definitions are paraphrased. They **must be
  checked against a licensed copy of the standard** before the registry leaves draft status. Standard text is
  copyrighted and is not reproduced here.
* **Target MAE**: provisional R&D goal from the master brief §21. Not demonstrated performance.
* **Inclusive by design**: every definition is available to every customer, whatever their gender. Bust-based and
  chest-based upper-body measurements are both offered, and the customer (or their tailor) chooses which to take.
  FITOVA never infers sex or gender from images. Garment templates select measurements by garment, not by gender
  (`engine/fitova_engine/registry/garment_templates.json`).

## Standard capture postures

{postures}

## Definitions
"""


def md_escape(s: str | None) -> str:
    return (s or "").replace("|", "\\|")


def build() -> str:
    reg = load_registry()
    postures = {}
    for d in reg.definitions:
        postures.setdefault(d.capture, d.posture)
    lines = [HEADER.format(version=reg.registry_version, status=reg.status,
                           postures="\n".join(f"* **{k}**: {v}" for k, v in postures.items()))]
    cats = []
    for d in reg.definitions:
        if d.category not in cats:
            cats.append(d.category)
    for c in cats:
        lines.append(f"\n### {c.replace('_', ' ').title()}\n")
        lines.append("| Key | Name | Kind / method | Start → end / level | Plane / path | Capture | Feasibility | ISO 8559-1 term | Target MAE | Notes |")
        lines.append("|---|---|---|---|---|---|---|---|---|---|")
        for d in reg.definitions:
            if d.category != c:
                continue
            se = d.level_landmark or " → ".join(x for x in (d.start_landmark, d.end_landmark) if x)
            pp = d.plane or d.path or ""
            tgt = f"{d.provisional_target_mae_cm} cm" if d.provisional_target_mae_cm else ""
            lines.append(
                f"| `{d.key}` | {md_escape(d.name)}{(' (also: ' + ', '.join(d.aliases) + ')') if d.aliases else ''} | {d.kind} / `{d.method}` | {md_escape(se)} | {md_escape(pp)} | "
                f"{d.capture} | {d.feasibility.replace('_', ' ')} | {md_escape(d.iso_8559_1_term)} | {tgt} | {md_escape(d.notes)} |"
            )
    lines.append("\n## Landmark glossary (initial)\n")
    lines.append("""| Landmark | Description | Detectability through clothing |
|---|---|---|
| vertex | Highest point of the head, head in Frankfurt plane | Silhouette top; hair volume biases upward |
| floor_contact | Floor plane under the feet | Calibrated ground plane / lowest silhouette points |
| cervicale | Spinous process of 7th cervical vertebra | Estimated from neck-shoulder silhouette and pose; not directly visible |
| jugular_notch | Suprasternal notch | Estimated |
| side_neck_point | Junction of neck and shoulder line, side | Silhouette curvature, front view |
| shoulder_point | Acromion, lateral tip of the shoulder | Silhouette curvature + pose shoulder joint offset; uncertain |
| axilla folds | Front/back armpit creases | Visible only with arms abducted |
| bust_point | Most prominent point of the bust | Side silhouette; bra-dependent |
| natural_waist | Minimum torso girth between lowest rib and iliac crest | Silhouette width minimum across views |
| iliac_crest | Top of the hip bone | Estimated from pose hip + silhouette |
| hip_max_girth / buttock_max_posterior | Max hip girth / max buttock prominence | Silhouette maxima |
| crotch_point | Lowest point of the crotch | Leg-gap silhouette; unreliable with loose trousers |
| olecranon | Tip of the elbow | Pose elbow joint offset |
| wrist_ulnar | Ulnar styloid, wrist bone | Pose wrist + silhouette |
| knee_mid_patella | Middle of the kneecap | Pose knee |
""")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    text = build()
    if "--check" in sys.argv:
        if not OUT.exists() or OUT.read_text(encoding="utf-8") != text:
            sys.exit("docs/MEASUREMENT_DEFINITIONS.md is out of date: run python scripts/gen_definitions_doc.py")
        print("up to date")
    else:
        OUT.write_text(text, encoding="utf-8")
        print(f"wrote {OUT}")
