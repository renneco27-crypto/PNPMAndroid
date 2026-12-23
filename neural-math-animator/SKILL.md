---
name: neural-math-animator
description: Pretrained MathBERT + 1,024-Neuron PyTorch Scene Compiler, Cleanlab Confident-Learning Categorizer, Flan-T5 + spaCy Sentence Defect Creator/Notifier, and Line-by-Line .txt Formula-to-JSON Pipeline for zero-popping interactive SVG math & science animations.
---

# Neural Math Animator & Data-Centric Exam Pipeline Skill

Use this skill whenever building, training, categorizing, healing, or animating STEM/CET question banks with dynamic canvas/SVG step-by-step solutions.

## 1. Pretrained GitHub Neural Stack

| Layer | Model / Library | Role |
| :--- | :--- | :--- |
| **Mathematical Encoder** | `tbs17/MathBERT` (`transformers` + `torch`) | 109M-parameter (12×768 = 9,216 Transformer neurons) encoder pretrained on 100M K–12 & college math tokens. |
| **1,024-Neuron Animation Head** | `MathAnimationNet` (`Linear(784,1024) -> LayerNorm -> GELU -> Residual(1024) -> 512`) | Multi-head projection predicting Scene Topology (12 families), Step Micro-Operations (10 algebraic actions), and Viewport Scale `[font_size, row_gap, axis_range]`. |
| **Sentence Guard & Creator** | `spaCy` + `MathBERT` Masked Perplexity + `google/flan-t5-small` | Detects incomplete/corrupted stems, proposes repaired sentences, and logs notifications to `scratch/sentence_notifications.md` without silent overwrites. |
| **Categorization & Label QA** | `sentence-transformers/all-MiniLM-L6-v2` + `cleanlab` | Confident Learning (`find_label_issues`) flags misclassified items and assigns hierarchical `Subject::Subcategory` labels. |
| **Document & Equation OCR** | `pymupdf4llm` + `rapidocr-onnxruntime` | Local ONNX OCR for scanned exam PDFs with zero cloud token cost. |

## 2. Token-Conserving `.txt` Formula DSL

Subagents emit **1 line per question** in `data/formulas_5k.txt`:
```text
Q_ID | SUBJECT::SUBCAT | STEM | STEP_1 => STEP_2 [OP:ARGS] => STEP_3 [OP:ARGS] | ANSWER | DIST_1 ; DIST_2 ; DIST_3 | CLUE
```

Supported Algebraic & Visual Micro-Operations (`[OP:ARGS]`):
- `TRANSPOSE:term->flipped` — Bézier arc jump across `=` with horizontal cosine sign flip (`flip: true`).
- `CANCEL:factor` — Animated red slash (`k: 0 -> 1`) through canceled numerator/denominator or opposite terms.
- `MERGE:expr->val` — Dual-origin glide (`fx, fy`) condensing terms into `val` with a `ring()` highlight pulse.
- `DIVIDE:divisor` — Draws stacked fraction bars (`ln` with `from:{dr:0}`) under both sides.
- `EXP_ADD:a,b` / `EXP_SUB:a,b` — Base + shoulder superscript (`dy: -24`) expanding or combining powers.
- `FRAC_LCM:d1,d2,lcm` — Proportional area strips (`poly(rectPts)`) with dashed subdivision cuts.
- `FOIL:a,b,c,d` — Rainbow `bez()` multiplication arches + 2D area model boxes.
- `GRAPH:fn,vx,vy` — Scaled `axes` + 81-point `resamplePts(curvePts)` curve + live vertex/intercept `dot`s.
- `VERTICES:shape,labels` — Dynamic polygon/triangle vertices with question-specific side & angle labels.
- `BOX_FLOW:n1->n2->ans` — Labeled concept boxes connected by directional arrows + distractor strikeout.

## 3. Zero-Popping Invariants (`LAB.validate`)

1. Every newly appearing token on Step `n > 0` MUST declare origin coordinates `fx, fy` (or `m.from`) so it glides smoothly along a parabolic arc instead of popping at `(0,0)`.
2. Morphing `path` / `poly` objects sharing the same `id` across steps MUST preserve identical array lengths via `resamplePts(pts, 81)`.
3. Always run `LAB.validate(def)` across `P = 0.0, 0.1, ..., N-1` to guarantee zero `NaN`, `undefined`, or `Infinity` values and confirm Step `N-1` displays the exact keyed answer `o[a]`.
