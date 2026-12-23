# Spatial Landmark Mapping & Blank Space Detection

This reference details the mathematical and architectural implementation of **Spatial Landmark Mapping & Blank Space Detection** with Segment Anything (SAM). It maps 100% of the image space by identifying both **Foreground Entities** and **Empty Negative Spaces (Background Voids)** with exact directional boundaries (Top, Bottom, Left, Right, Center).

---

## 1. The Dual-Space Grounding Concept

Most computer vision systems only identify foreground objects and completely ignore the empty areas around them. For UI layouts, robotics, visual agents, and design, knowing **where empty space exists** is just as critical as knowing where objects exist.

```
+-------------------------------------------------------------+
| TOTAL IMAGE CANVAS (100% Geometry)                          |
|                                                             |
|   [Blank Space 1: Upper Background Void]                    |
|   Top: (387, 0) | Bottom: (1023, 438) | Center: (758, 120)  |
|                                                             |
|         +-----------------------+   +-------------------+   |
|         | Object: Woman Subject |   | Object: Dog       |   |
|         | Top: (0, 0)           |   | Top: (758, 67)    |   |
|         | Center: (207, 342)    |   | Center: (777, 360)|   |
|         +-----------------------+   +-------------------+   |
|                                                             |
|   [Blank Space 2: Lower Pavement Floor]                     |
|   Top: (437, 279) | Bottom: (436, 681) | Center: (492, 478) |
+-------------------------------------------------------------+
```

---

## 2. Blank Space Mathematical Formulation

1. **Foreground Union**:
   $$M_{\text{foreground}} = \bigcup_{i=1}^K M_i$$
2. **Negative Space Inversion**:
   $$M_{\text{blank}} = \neg M_{\text{foreground}}$$
3. **Morphological Noise Cleaning**:
   $$\widetilde{M}_{\text{blank}} = (M_{\text{blank}} \ominus B) \oplus B$$
4. **Connected Region Decomposition**:
   $$\widetilde{M}_{\text{blank}} = \bigcup_{j=1}^M R_j$$
   Every contiguous empty space $R_j$ is filtered by minimum area threshold to eliminate noise specks, leaving distinct macro voids (e.g. Upper Void, Ground Floor, Central Gap).

---

## 3. Extremal Directional Landmarks for Every Region

For both objects and blank spaces, the engine computes:
* **⬆️ Top Point**: Highest vertical boundary pixel ($y_{\min}$)
* **⬇️ Bottom Point**: Lowest baseline boundary pixel ($y_{\max}$)
* **⬅️ Left Point**: Leftmost lateral pixel ($x_{\min}$)
* **➡️ Right Point**: Rightmost lateral pixel ($x_{\max}$)
* **🎯 Center**: Centroid center of mass $(C_x, C_y)$

---

## 4. Total Coverage JSON Ledger Schema

```json
{
  "dimensions": "1024x682",
  "total_area_px": 698368,
  "foreground_objects": [
    {
      "name": "Dog Subject",
      "category": "object",
      "top_point": [758, 67],
      "bottom_point": [803, 680],
      "left_point": [444, 279],
      "right_point": [1023, 679],
      "center": [777, 360],
      "area_px": 177582
    }
  ],
  "blank_spaces": [
    {
      "name": "Blank Space 1 (Upper Background Void)",
      "category": "blank_space",
      "top_point": [387, 0],
      "bottom_point": [1023, 438],
      "left_point": [387, 0],
      "right_point": [1023, 438],
      "center": [758, 120],
      "width_px": 636,
      "height_px": 438,
      "area_px": 110002
    }
  ]
}
```
