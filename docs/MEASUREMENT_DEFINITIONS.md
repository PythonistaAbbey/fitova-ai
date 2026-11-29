# FITOVA AI: Measurement Definitions

> Generated from `engine/fitova_engine/registry/definitions.json` by `scripts/gen_definitions_doc.py`.
> Do not edit by hand. Registry version **0.2.0**. Status: *draft: definitions paraphrased, not yet verified against a licensed copy of ISO 8559-1:2017*.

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

* **standard_rotation_a_pose**: Standing erect, weight evenly on both feet, feet ~15 cm apart, arms abducted ~20-30 deg from torso, head in Frankfurt plane, normal breathing (end of normal expiration).
* **manual_only**: As specified in the manual measurement instructions.
* **bent_arm_pose**: Standing erect, arm abducted ~20 deg, elbow flexed ~90 deg, hand toward camera-side midline.
* **seated_pose**: Seated erect on a firm, flat, horizontal surface, thighs horizontal.

## Definitions


### Calibration

| Key | Name | Kind / method | Start → end / level | Plane / path | Capture | Feasibility | ISO 8559-1 term | Target MAE | Notes |
|---|---|---|---|---|---|---|---|---|---|
| `stature@v1` | Stature (barefoot height) | linear / `vertical_height_difference` | floor_contact → vertex | vertical | standard_rotation_a_pose | tier 1 candidate | body height / stature |  | Hair volume biases silhouette-based vertex detection upward; compress hair or verify. |

### Upper Body

| Key | Name | Kind / method | Start → end / level | Plane / path | Capture | Feasibility | ISO 8559-1 term | Target MAE | Notes |
|---|---|---|---|---|---|---|---|---|---|
| `neck_circ@v1` | Neck circumference | circumference / `tape_circumference_plane_section` | neck_mid | perpendicular to the neck axis, just below the laryngeal prominence | standard_rotation_a_pose | tier 2 specialized | neck girth |  | Hair, collars and jewellery occlude. Often needs manual confirmation. |
| `neck_base_circ@v1` | Neck base circumference | circumference / `tape_circumference_plane_section` | neck_base | through cervicale, both side-neck points and the jugular notch | standard_rotation_a_pose | tier 2 specialized | neck base girth |  | Non-planar in reality; the plane approximation is documented as a limitation. |
| `shoulder_width@v1` | Shoulder width (across shoulders, surface) | surface_length / `surface_path_length` | shoulder_point_left → shoulder_point_right | over the back surface through cervicale level | standard_rotation_a_pose | tier 1 candidate | across shoulder | 0.5 cm | Acromion location is not directly observable through clothing; estimated from silhouette curvature + pose model. |
| `shoulder_length_left@v1` | Shoulder length (left) | surface_length / `surface_path_length` | side_neck_point_left → shoulder_point_left | along the shoulder ridge | standard_rotation_a_pose | tier 2 specialized | shoulder length |  |  |
| `shoulder_length_right@v1` | Shoulder length (right) | surface_length / `surface_path_length` | side_neck_point_right → shoulder_point_right | along the shoulder ridge | standard_rotation_a_pose | tier 2 specialized | shoulder length |  |  |
| `shoulder_slope_left@v1` | Shoulder slope (left) | angle / `angle_between_vectors` | side_neck_point_left → shoulder_point_left |  | standard_rotation_a_pose | tier 2 specialized |  |  | Angle below horizontal of the side-neck-point to shoulder-point line, frontal plane. |
| `shoulder_slope_right@v1` | Shoulder slope (right) | angle / `angle_between_vectors` | side_neck_point_right → shoulder_point_right |  | standard_rotation_a_pose | tier 2 specialized |  |  | Angle below horizontal of the side-neck-point to shoulder-point line, frontal plane. |
| `upper_chest_circ@v1` | Upper chest circumference (also: high bust, high chest) | circumference / `tape_circumference_plane_section` | axilla_front_fold | horizontal (perpendicular to the standing body's vertical axis) | standard_rotation_a_pose | tier 2 specialized |  |  | Arms must be clear of torso; tape passes just under the armpits. |
| `chest_circ@v1` | Full chest circumference (also: chest girth) | circumference / `tape_circumference_plane_section` | chest_max_or_nipple | horizontal (perpendicular to the standing body's vertical axis) | standard_rotation_a_pose | tier 1 candidate | chest girth | 1.5 cm | Available to every customer. For bust-based fitting use bust_circ (both can be taken). Tape bridges concavities, hence convex-hull perimeter of the section. |
| `chest_width@v1` | Chest width (across front) | surface_length / `surface_path_length` | front_axilla_fold_left → front_axilla_fold_right | horizontal over the front surface | standard_rotation_a_pose | tier 2 specialized | across front |  |  |
| `across_back_width@v1` | Across-back width | surface_length / `surface_path_length` | back_axilla_fold_left → back_axilla_fold_right | horizontal over the back surface | standard_rotation_a_pose | tier 2 specialized | across back |  |  |
| `back_length@v1` | Back length (nape to waist) (also: nape to waist) | surface_length / `surface_path_length` | cervicale → waist_level_back | along the spine surface | standard_rotation_a_pose | tier 2 specialized | back waist length |  |  |
| `front_torso_length@v1` | Front torso length (also: front waist length) | surface_length / `surface_path_length` | jugular_notch → waist_level_front | along the front midline surface | standard_rotation_a_pose | tier 2 specialized |  |  |  |
| `armhole_circ_left@v1` | Armhole circumference (left) | circumference / `manual_tape` | shoulder_point_left | oblique, around the shoulder joint through the axilla | manual_only | tier 3 manual first |  |  | Axilla is occluded in a standing scan; tape measurement required. |
| `armhole_circ_right@v1` | Armhole circumference (right) | circumference / `manual_tape` | shoulder_point_right | oblique, around the shoulder joint through the axilla | manual_only | tier 3 manual first |  |  | Axilla is occluded in a standing scan; tape measurement required. |

### Arms

| Key | Name | Kind / method | Start → end / level | Plane / path | Capture | Feasibility | ISO 8559-1 term | Target MAE | Notes |
|---|---|---|---|---|---|---|---|---|---|
| `arm_length_left@v1` | Arm length (shoulder to wrist) (left) | surface_length / `surface_path_length` | shoulder_point_left → wrist_ulnar_left | via the elbow (olecranon) | standard_rotation_a_pose | tier 1 candidate | arm length |  |  |
| `arm_length_right@v1` | Arm length (shoulder to wrist) (right) | surface_length / `surface_path_length` | shoulder_point_right → wrist_ulnar_right | via the elbow (olecranon) | standard_rotation_a_pose | tier 1 candidate | arm length |  |  |
| `shoulder_elbow_length_left@v1` | Shoulder-to-elbow length (left) | linear / `euclidean_landmark_distance` | shoulder_point_left → olecranon_left |  | standard_rotation_a_pose | tier 1 candidate | upper arm length |  |  |
| `shoulder_elbow_length_right@v1` | Shoulder-to-elbow length (right) | linear / `euclidean_landmark_distance` | shoulder_point_right → olecranon_right |  | standard_rotation_a_pose | tier 1 candidate | upper arm length |  |  |
| `elbow_wrist_length_left@v1` | Elbow-to-wrist length (left) | linear / `euclidean_landmark_distance` | olecranon_left → wrist_ulnar_left |  | standard_rotation_a_pose | tier 1 candidate |  |  |  |
| `elbow_wrist_length_right@v1` | Elbow-to-wrist length (right) | linear / `euclidean_landmark_distance` | olecranon_right → wrist_ulnar_right |  | standard_rotation_a_pose | tier 1 candidate |  |  |  |
| `upper_arm_circ_left@v1` | Upper arm circumference (left) | circumference / `tape_circumference_plane_section` | upper_arm_max_left | perpendicular to the local limb axis | standard_rotation_a_pose | tier 1 candidate | upper arm girth |  |  |
| `upper_arm_circ_right@v1` | Upper arm circumference (right) | circumference / `tape_circumference_plane_section` | upper_arm_max_right | perpendicular to the local limb axis | standard_rotation_a_pose | tier 1 candidate | upper arm girth |  |  |
| `elbow_circ_left@v1` | Elbow circumference (left) | circumference / `tape_circumference_plane_section` | olecranon_left | perpendicular to the local limb axis | bent_arm_pose | tier 2 specialized | elbow girth |  |  |
| `elbow_circ_right@v1` | Elbow circumference (right) | circumference / `tape_circumference_plane_section` | olecranon_right | perpendicular to the local limb axis | bent_arm_pose | tier 2 specialized | elbow girth |  |  |
| `forearm_circ_left@v1` | Forearm circumference (left) | circumference / `tape_circumference_plane_section` | forearm_max_left | perpendicular to the local limb axis | standard_rotation_a_pose | tier 2 specialized |  |  |  |
| `forearm_circ_right@v1` | Forearm circumference (right) | circumference / `tape_circumference_plane_section` | forearm_max_right | perpendicular to the local limb axis | standard_rotation_a_pose | tier 2 specialized |  |  |  |
| `wrist_circ_left@v1` | Wrist circumference (left) | circumference / `tape_circumference_plane_section` | wrist_ulnar_left | perpendicular to the local limb axis | standard_rotation_a_pose | tier 2 specialized | wrist girth |  | Small girth: 1 cm error is ~6% relative. Watches/cuffs occlude. |
| `wrist_circ_right@v1` | Wrist circumference (right) | circumference / `tape_circumference_plane_section` | wrist_ulnar_right | perpendicular to the local limb axis | standard_rotation_a_pose | tier 2 specialized | wrist girth |  | Small girth: 1 cm error is ~6% relative. Watches/cuffs occlude. |
| `sleeve_length_left@v1` | Sleeve length (left) | surface_length / `surface_path_length` | shoulder_point_left → wrist_ulnar_left | over the bent elbow | bent_arm_pose | tier 2 specialized |  | 0.7 cm | Tailoring conventions differ (shoulder point vs cervicale start); template selects the variant. |
| `sleeve_length_right@v1` | Sleeve length (right) | surface_length / `surface_path_length` | shoulder_point_right → wrist_ulnar_right | over the bent elbow | bent_arm_pose | tier 2 specialized |  | 0.7 cm | Tailoring conventions differ (shoulder point vs cervicale start); template selects the variant. |

### Torso

| Key | Name | Kind / method | Start → end / level | Plane / path | Capture | Feasibility | ISO 8559-1 term | Target MAE | Notes |
|---|---|---|---|---|---|---|---|---|---|
| `natural_waist_circ@v1` | Natural waist circumference (also: waist) | circumference / `tape_circumference_plane_section` | natural_waist | horizontal (perpendicular to the standing body's vertical axis) | standard_rotation_a_pose | tier 1 candidate | waist girth | 1.5 cm | Level = minimum torso girth between lowest rib and iliac crest; if no minimum exists, midpoint. |
| `trouser_waist_circ@v1` | Preferred trouser waist circumference | preference / `customer_preference` |  |  | manual_only | tier 3 manual first |  |  | A wearing preference, not an anatomical landmark. Customer indicates level; tape or reported value. |
| `abdominal_circ@v1` | Abdominal circumference | circumference / `tape_circumference_plane_section` | abdomen_max_anterior | horizontal (perpendicular to the standing body's vertical axis) | standard_rotation_a_pose | tier 1 candidate | abdominal girth |  |  |
| `high_hip_circ@v1` | High hip circumference | circumference / `tape_circumference_plane_section` | iliac_crest | horizontal (perpendicular to the standing body's vertical axis) | standard_rotation_a_pose | tier 1 candidate |  |  |  |
| `full_hip_circ@v1` | Full hip circumference (also: hips) | circumference / `tape_circumference_plane_section` | hip_max_girth | horizontal (perpendicular to the standing body's vertical axis) | standard_rotation_a_pose | tier 1 candidate | hip girth | 1.5 cm | Level = maximum horizontal girth between waist and crotch. |
| `seat_circ@v1` | Seat circumference (also: seat) | circumference / `tape_circumference_plane_section` | buttock_max_posterior | horizontal (perpendicular to the standing body's vertical axis) | standard_rotation_a_pose | tier 1 candidate |  |  | Level = maximum posterior buttock prominence. Often coincides with full hip. |
| `waist_to_hip_length@v1` | Waist-to-hip length | linear / `vertical_height_difference` | natural_waist → hip_max_girth |  | standard_rotation_a_pose | tier 1 candidate |  |  |  |
| `torso_length@v1` | Torso length (cervicale to crotch, vertical) | linear / `vertical_height_difference` | cervicale → crotch_point |  | standard_rotation_a_pose | tier 2 specialized |  | 1.0 cm |  |

### Lower Body

| Key | Name | Kind / method | Start → end / level | Plane / path | Capture | Feasibility | ISO 8559-1 term | Target MAE | Notes |
|---|---|---|---|---|---|---|---|---|---|
| `upper_thigh_circ_left@v1` | Upper thigh circumference (left) | circumference / `tape_circumference_plane_section` | thigh_below_gluteal_fold_left | horizontal (perpendicular to the standing body's vertical axis) | standard_rotation_a_pose | tier 1 candidate | thigh girth |  |  |
| `upper_thigh_circ_right@v1` | Upper thigh circumference (right) | circumference / `tape_circumference_plane_section` | thigh_below_gluteal_fold_right | horizontal (perpendicular to the standing body's vertical axis) | standard_rotation_a_pose | tier 1 candidate | thigh girth |  |  |
| `mid_thigh_circ_left@v1` | Mid-thigh circumference (left) | circumference / `tape_circumference_plane_section` | mid_thigh_left | horizontal (perpendicular to the standing body's vertical axis) | standard_rotation_a_pose | tier 1 candidate | mid-thigh girth |  |  |
| `mid_thigh_circ_right@v1` | Mid-thigh circumference (right) | circumference / `tape_circumference_plane_section` | mid_thigh_right | horizontal (perpendicular to the standing body's vertical axis) | standard_rotation_a_pose | tier 1 candidate | mid-thigh girth |  |  |
| `knee_circ_left@v1` | Knee circumference (left) | circumference / `tape_circumference_plane_section` | knee_mid_patella_left | horizontal (perpendicular to the standing body's vertical axis) | standard_rotation_a_pose | tier 1 candidate | knee girth |  |  |
| `knee_circ_right@v1` | Knee circumference (right) | circumference / `tape_circumference_plane_section` | knee_mid_patella_right | horizontal (perpendicular to the standing body's vertical axis) | standard_rotation_a_pose | tier 1 candidate | knee girth |  |  |
| `calf_circ_left@v1` | Calf circumference (left) | circumference / `tape_circumference_plane_section` | calf_max_left | horizontal (perpendicular to the standing body's vertical axis) | standard_rotation_a_pose | tier 1 candidate | calf girth |  |  |
| `calf_circ_right@v1` | Calf circumference (right) | circumference / `tape_circumference_plane_section` | calf_max_right | horizontal (perpendicular to the standing body's vertical axis) | standard_rotation_a_pose | tier 1 candidate | calf girth |  |  |
| `ankle_circ_left@v1` | Ankle circumference (left) | circumference / `tape_circumference_plane_section` | ankle_min_left | horizontal (perpendicular to the standing body's vertical axis) | standard_rotation_a_pose | tier 2 specialized | ankle girth |  | Socks and trouser hems occlude. |
| `ankle_circ_right@v1` | Ankle circumference (right) | circumference / `tape_circumference_plane_section` | ankle_min_right | horizontal (perpendicular to the standing body's vertical axis) | standard_rotation_a_pose | tier 2 specialized | ankle girth |  | Socks and trouser hems occlude. |
| `inseam@v1` | Inseam (crotch to floor) (also: inside leg) | linear / `vertical_height_difference` | crotch_point → floor_contact |  | standard_rotation_a_pose | tier 1 candidate | inside leg length | 1.0 cm | Crotch point is estimated from the leg-gap silhouette; loose trousers make it unreliable. |
| `outseam@v1` | Outseam (waist to floor at side) (also: side seam length) | surface_length / `surface_path_length` | natural_waist_side_right → floor_contact | down the lateral surface over the hip | standard_rotation_a_pose | tier 1 candidate |  |  |  |
| `front_rise@v1` | Front rise | surface_length / `manual_tape` | natural_waist_front → crotch_point |  | manual_only | tier 3 manual first |  |  | Passes through the occluded crotch region. |
| `back_rise@v1` | Back rise | surface_length / `manual_tape` | natural_waist_back → crotch_point |  | manual_only | tier 3 manual first |  |  | Passes through the occluded crotch region. |
| `crotch_depth@v1` | Crotch depth (body rise, seated) | linear / `manual_tape` | natural_waist_side_right → seat_surface |  | seated_pose | tier 3 manual first | body rise |  | Requires seated posture. |
| `waist_to_knee@v1` | Waist-to-knee length | linear / `vertical_height_difference` | natural_waist_side_right → knee_mid_patella_right |  | standard_rotation_a_pose | tier 1 candidate |  |  |  |
| `waist_to_floor@v1` | Waist-to-floor length | linear / `vertical_height_difference` | natural_waist_side_right → floor_contact |  | standard_rotation_a_pose | tier 1 candidate | waist height |  |  |

### Bust And Bodice

| Key | Name | Kind / method | Start → end / level | Plane / path | Capture | Feasibility | ISO 8559-1 term | Target MAE | Notes |
|---|---|---|---|---|---|---|---|---|---|
| `bust_circ@v1` | Bust circumference (also: full bust) | circumference / `tape_circumference_plane_section` | bust_point | horizontal (perpendicular to the standing body's vertical axis) | standard_rotation_a_pose | tier 1 candidate | bust girth | 1.5 cm | Available to every customer who wants bust-based fitting. Strongly bra-dependent: record the bra worn (or none). The tape bridges between the bust points, as does the convex-hull method. |
| `underbust_circ@v1` | Underbust circumference | circumference / `tape_circumference_plane_section` | inframammary_fold | horizontal (perpendicular to the standing body's vertical axis) | standard_rotation_a_pose | tier 2 specialized | underbust girth |  | Fold is hidden under clothing; frequently needs manual confirmation. |
| `bust_point_distance@v1` | Bust-point distance | linear / `euclidean_landmark_distance` | bust_point_left → bust_point_right |  | standard_rotation_a_pose | tier 2 specialized | bust point to bust point |  |  |
| `shoulder_to_bust_left@v1` | Shoulder-to-bust length (left) | surface_length / `surface_path_length` | side_neck_point_left → bust_point_left |  | standard_rotation_a_pose | tier 2 specialized |  |  |  |
| `shoulder_to_bust_right@v1` | Shoulder-to-bust length (right) | surface_length / `surface_path_length` | side_neck_point_right → bust_point_right |  | standard_rotation_a_pose | tier 2 specialized |  |  |  |
| `shoulder_to_waist_left@v1` | Shoulder-to-waist length (front, over bust) (left) | surface_length / `surface_path_length` | side_neck_point_left → natural_waist_front | over the bust point | standard_rotation_a_pose | tier 2 specialized |  |  |  |
| `shoulder_to_waist_right@v1` | Shoulder-to-waist length (front, over bust) (right) | surface_length / `surface_path_length` | side_neck_point_right → natural_waist_front | over the bust point | standard_rotation_a_pose | tier 2 specialized |  |  |  |
| `shoulder_to_knee@v1` | Shoulder-to-knee length | linear / `vertical_height_difference` | side_neck_point_right → knee_mid_patella_right |  | standard_rotation_a_pose | tier 2 specialized |  |  |  |
| `shoulder_to_floor@v1` | Shoulder-to-floor length | linear / `vertical_height_difference` | side_neck_point_right → floor_contact |  | standard_rotation_a_pose | tier 1 candidate |  |  |  |

## Landmark glossary (initial)

| Landmark | Description | Detectability through clothing |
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

