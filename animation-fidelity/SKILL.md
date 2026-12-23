---
name: animation-fidelity
description: Enforces strict fidelity to existing animation code and reference videos. Activate whenever editing, fixing, or adapting an existing CSS/JS/GSAP animation or replicating a motion reference—never invent a new choreography when existing animation code or a video reference is provided.
---

# Animation Fidelity Skill

When working on animations where **existing animation code is already present** or a **reference video/recording is provided**:

## Core Rules

1. **Preserve Existing Choreography Verbatim**:
   - Never replace or rewrite existing keyframe states, `STOPS`, `states` arrays, `perspective(...)`, `rotateY`/`rotateX`/`rotateZ` angles, `scale(...)` formulas, stagger timings, `zIndex` ordering, or easing curves with your own invented animation.
   - Read the existing animation code carefully first and treat its motion path as the ground truth.

2. **Apply Only the Requested Delta**:
   - If the user asks to change **what is inside** animated cards (e.g., show real card elements instead of a black veil/placeholder), modify **only** the visibility/opacity/content reveal timing — keep the motion states and transforms untouched.
   - If the user asks to make a transition **continuous** (e.g., bridging a dot from one section to another), align the handoff endpoint to the **exact coordinates and size of State 0** of the existing animation rather than changing the downstream states.
   - If the user provides a **video reference**, match the exact sequence of stages, directions, angles, timing proportions, and visual transitions shown in the video frame-by-frame instead of improvising an alternative effect.

3. **Do Not "Improve" Motion Unsolicited**:
   - Do not swap `rotateY` for `rotateZ`, add unrequested arcs, change stacking order, or alter the stage progression unless the user explicitly asks to redesign the motion itself.

4. **Verification Checklist**:
   - Diff the animation script before and after your edit.
   - Confirm that the original state machine, transform structure, and stage sequence are preserved.
   - Verify rendered frames at each stage (start/handoff, mid-animation, settled state) with zero console errors.
