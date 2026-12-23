# AI Handoff: Rextag scrollytelling website concept

Read this first. It tells you what the user wants, what is decided, what was rejected, and what to avoid. When this file and the user's own words disagree, the user's words win.

## 1. Project

A premium, cinematic scrollytelling website concept for **Rextag** (rextag.com, energy infrastructure data: GIS data, analytics, Energy DataLink, printed products). It is a design exercise at a "$50k website" level of polish. The user is making a **low-fidelity wireframe first**, in PowerPoint, then a higher-fidelity one in Figma.

Reference feel: Apple product pages (scroll-scrubbed pre-rendered frames, one line of text per beat), Cartier's pull-back reveal and Wamos Air's zoom-through (from a motion breakdown the user supplied), 21st.dev components, Awwwards-type 3D sites.

## 2. How the user works

- Draws their own sketches and screenshots them. **Their sketches are the spec.** Build from them, and don't add your own design ideas on top.
- Wants things concrete: prompts, slide-by-slide plans, files.
- Gets frustrated by generic, "AI-looking" output. A chip-style headline idea (images replacing a word, copied from a Cercli reference) was proposed for slide 1 and **rejected**. Don't bring it back.
- Cinematic does not mean realistic. They want what is aesthetically pleasing: a dark planet, a soft horizon, visible stars, and city lights that stand out.

## 3. Tools in play

- Google Antigravity (Windows) connected to Blender through an MCP server (`mcp-for-blender`, formerly `blender-mcp`). Working.
- Figma connected to Antigravity read-only. It can read designs but cannot draw in them.
- Nano Banana for still images. A video model (Veo, Runway or Kling) is possible for motion between stills.
- PowerPoint for the low-fi wireframe deck.
- Planned web stack: Next.js or Vite, Lenis, GSAP ScrollTrigger, Three.js (React Three Fiber optional).

## 4. The deck (Rextag_Scrollytelling_Wireframe.pptx, 8 slides)

Each slide: a grey placeholder shape plus Camera / Interaction / Build notes.

1. **Globe hero.** From the user's recording: headline "REXTAG energy company" above a globe dome that spins on hover and lights up via a hidden image. Row of "Trusted by the best energy companies" logo placeholders under the globe. Slide 1 is back to this version.
2. **Drone descent** from orbit to North America. Pipelines act as leading lines.
3. **Wind farm hero.** Built from the user's sketches: the globe zoomed in so its curved horizon is at the bottom with two turbines standing on it. The headline is in two staggered text blocks (top-left, mid-right) **behind** the turbines, so blades cover some letters. Layer order back to front: sky, text, turbines, planet. Mouse acts as wind (blades speed up, towers lean).
4. **Zoom-through:** push through a surface into the interior.
5. **Dissection:** exploded turbine or substation with Owner, Operator, Status, Capacity callouts.
6. **Layer peel:** pull back to reveal network layers (wells, pipelines, power, fiber).
7. **Stage to card:** the hero object stays anchored while the background inverts to white, then the Rextag Edge cards and dashboard.
8. **Pull back and CTA:** back out to the globe, industry tiles, Free trial.

PowerPoint transitions (Morph, Fade) were not added by code. The user applies them in PowerPoint.

## 5. Content source

The real Rextag website copy is the content. Key facts: 95% of major U.S. energy companies supported, 19 years in operation, millions of data records, 5M+ oil and gas wells, 4M+ miles of pipelines, powerlines and fiber, tens of thousands of facilities and substations, eight supply-chain segments, six "Rextag Edge" benefits, deliverables (file geodatabases, WMS/WFS/REST, Energy DataLink), nine industries served. Do not invent statistics, client names or logos.

## 6. The 10-second hero video

- 1920x1080, 24 fps, 240 frames, scroll-scrubbed (not a looping video).
- Composition: top ~55-60% empty dark space for the headline, a planet dome rising from the bottom, camera pushing in slowly while Earth rotates toward North America.
- Start still: North America just entering at the right of the dome, city lights visible, no pipelines. End still: North America centered, thin pipeline lines laid across the central and southern U.S.
- Use real pipeline routes (HIFLD / EIA open data) in Blender for the line work. Don't trust AI-drawn routes.
- Prompts were written for Nano Banana (start and end stills) and for a video tool, plus a Blender prompt for Antigravity.

## 7. Light and style rules (important, and it evolved)

1. First, the user asked for this block in every generation prompt: no fairy-dust or sparkle lights, no neon outlines, nothing made of light, unless specified as solid. This is also saved as a preference.
2. Then flat, matte, hard-edged output looked like "a PowerPoint", and the user sent two reference images of Earth from orbit. They said they want the stars and city lights **visible**, a soft blue horizon, and an aesthetically pleasing look, not strict realism.
3. Working interpretation now: keep banning the cheap effects (sparkle particles, neon outlines, glowing line art, lens flares, starbursts, halos). **Allow** the thin atmosphere rim, faint stars, and small warm city lights. Pipeline lines stay thin, crisp and opaque. This was proposed, not explicitly confirmed. Confirm with the user if it matters.
4. Whatever the version, include the rule in every generation prompt you write.

## 8. Open items

- The user has not said whether the start and end stills have been generated.
- Client logos: placeholders only. Real logos need permission.
- Wind farm video prompt, supply-chain (layer peel) prompts, zoom-through and dissection prompts: not written yet.
- The Figma high-fidelity wireframe: not started. Figma access is read-only for the AI.
- Mobile behavior and performance (frame counts, WebP sequences, reduced-motion fallbacks): only outlined.

## 9. Don'ts

- Don't add generic AI-looking design ideas the user didn't ask for.
- Don't reuse the rejected image-chip headline.
- Don't invent data, clients, or logos.
- Don't claim to have watched or seen things you haven't. Video can be sliced into frames and viewed as stills.
