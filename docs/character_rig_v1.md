# Shanara Humanoid Rig v1

## Coordinate system
- Right-handed coordinate system.
- Units: 1.0 = 1 meter.
- Axes: X = right, Y = up, Z = forward.
- Rest pose: A-pose with arms slightly away from the body and palms facing forward/down.

## Bone hierarchy
Root
- Hips
  - Spine
    - Chest
      - UpperChest
        - Neck
          - Head
            - Jaw (optional)
            - Eye_L (optional)
            - Eye_R (optional)
        - Shoulder_L
          - UpperArm_L
            - LowerArm_L
              - Hand_L
                - Thumb_01_L (optional)
                - Index_01_L (optional)
                - Middle_01_L (optional)
                - Ring_01_L (optional)
                - Pinky_01_L (optional)
        - Shoulder_R
          - UpperArm_R
            - LowerArm_R
              - Hand_R
                - Thumb_01_R (optional)
                - Index_01_R (optional)
                - Middle_01_R (optional)
                - Ring_01_R (optional)
                - Pinky_01_R (optional)
  - UpperLeg_L
    - LowerLeg_L
      - Foot_L
        - Toe_L (optional)
  - UpperLeg_R
    - LowerLeg_R
      - Foot_R
        - Toe_R (optional)

## Required bones
Root, Hips, Spine, Chest, UpperChest, Neck, Head, Shoulder_L, UpperArm_L, LowerArm_L, Hand_L, Shoulder_R, UpperArm_R, LowerArm_R, Hand_R, UpperLeg_L, LowerLeg_L, Foot_L, UpperLeg_R, LowerLeg_R, Foot_R.

## Optional bones
Jaw, eyes, fingers, and toes.

## Rig type
Character definitions use `rigType: "humanoid"` to declare compatibility with this rig.
