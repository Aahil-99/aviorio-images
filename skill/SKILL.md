---
name: aviorio-image-optimizer
description: Optimizes one Aviorio product's image gallery (lamps, rugs and mats, towel warmers, decor, kitchen, outdoor living, clothing) as the final step of adding a product. Audits every image for free on GitHub, checks every photo against the linked CJ listing, cuts low-quality, fake-looking and not-what-ships photos (Aahil confirms every photo in a numbered grid), keeps every good photo, upscales or cleans weak ones, picks a close-up, well-lit real photo as the main photo (or puts a real product shot on cream when none fits), orders the gallery, writes alt text, shows a before/after, and only after Aahil's yes applies it and sets the product live. Use when Aahil says optimize images, clean up photos, fix the gallery, or finish or launch a product.
---

# Aviorio image optimizer

Turns one product's gallery into sharp, real-looking photos in the order shoppers of that product type decide, at no cost, and changes the store only on Aahil's yes for that product.
Order of skills: aviorio-product-checklist, then this skill, then aviorio-google-ads-scenes (Aahil, Dec 13).

## Steps
```
- [ ] 1. Pull the product
- [ ] 2. Audit on GitHub
- [ ] 2b. CJ check (what actually ships)
- [ ] 3. Grade every image
- [ ] 4. Write the process plan
- [ ] 5. Review grid (Aahil sees every photo)
- [ ] 6. Preview (Aahil approves)
- [ ] 7. Apply and go live
- [ ] 8. Report
```

### 1. Pull the product
Shopify `graphql_query`: id, handle, title, status, description, variants (id, title, image id), and `media(first: 100)` with `id`, `alt`, `preview.image { url width height }`. Also read product metafield `aviorio.ads_scene_media_ids` (Google Ads scenes Aahil approved). Leave those media out of every cut, crop and recolour, and never give them an H-call. Write `plans/<handle>-audit.json`:
`{"product": "<handle>", "product_id": "gid://...", "status": "DRAFT or ACTIVE", "mode": "audit", "variants": [{"id", "title", "media_id"}], "images": [{"key": "m01", "media_id", "url"}]}` with images in current order. Use the Shopify handle everywhere (plans, `out/`, decisions).

### 2. Audit on GitHub
Commit the plan to `Aahil-99/aviorio-images` (attach with add_repo, git push). The workflow writes `out/<handle>-audit/audit/` with `contact_sheet.jpg`, `audit.json` and `status.txt`. Wait until a commit "Image results for <your plan commit>" lands (none after about 30 minutes: read the Actions log), then `git pull` and read the files locally (raw links can show an older run for a few minutes).
- audit.json per image: `w`, `h`, `sharpness`, `white_border`, `blown`, `text_boxes` (a count of text spots), `text`, `dup_group`.
- `status.txt` says failed: read the Actions job log (usually a dead image link), fix the plan, recommit.
- Then read `examples/decisions.jsonl` and open a few photos Aahil cut, so your eye matches his.

### 2b. CJ check (what actually ships)
Follow **CJ check**. Run it before grading so every call is made against what CJ ships (Aahil, Dec 13).
Good enough: you know the product's CJ listing and each variant's CJ variant (or that it has none), and you have looked at CJ's photos next to the store's.

### 3. Grade every image
Read the product's `productType` and find its row in **Product types** (lamps use Deciding 5, 7 and 8 as written). Give each image a role and a grade using **Grading**. Check every photo, the originals as much as new outputs, for a cut-off product at full size: look along all four edges. Run **Fake-photo check** on every image with a background (anything that isn't plain studio, white or a diagram). Judge at full size by opening its CDN url, never from the contact sheet.
Good enough: every image has a role, a grade and a call: `keep`, `cut` plus the reason (`cut H2 H6`, `cut copy of 8`, `cut German text`) or `ask` plus codes. Keep calls under 30 characters (the grid cuts longer ones).

### 4. Write the process plan
Follow **Deciding** and **Alt text**. Copy the audit plan to `plans/<handle>.json`, set `"mode": "process"`, and give every image `position, role, action, alt`. Cut images get `"position": 0`. Each variant gets `"key"`: the image it should point to, chosen by **Variant photo check**. Every image also gets `"call"`, cut ones with their reason, so the grid never shows a bare cut. Positions start at 1 with no gaps. Roles are short words with hyphens (`light-colour`).
Actions: keep, cut, upscale, detext, studio, studio_brand, cream, cream_white, cream_chart, cream_flat, cream_flood, cream_wall. `cream` swaps a plain white background for Aviorio cream and keeps the photo itself, its shadow and its light (a BiRefNet mask protects the product). `cream_chart` does the same for a size chart that shows a real product photo: it protects the product and recolours only background joined to the image edge, so a white shade or globe stays white. `cream_white` is for a white or pale product on white (towel warmer, white flowers or towels beside it): nothing inside the product mask changes, and the thin ring around it changes only where it is still the old pure white, so there is no white halo. `cream_flat` recolours a pure line drawing as a whole. `cream_flood` uses no product mask: it recolours only the pure white joined to the image edge, plus small specks by text, so a white product with its own shading keeps its white with no box around it. Use it for a white product in a size chart when `cream_chart` or `cream_white` leaves a white box (candle warmer chart, Dec 12). It can leave a halo on a white product with soft edges, so check it. When a thin white or light grey rim or ghost is left round a product, add `"flood_tol": 25` (up to 35): the book lamp and post lantern charts came out clean at 35 and 25, where `cream_chart` and `cream_mirror` left a rim (Dec 13). `cream_mirror` is for a left-right symmetric product (most lamps) where a reflection washes one side into the white background: it keeps the product inside its visible outline joined with that outline mirrored, then turns the whole light background around it cream, soft white patches included (`cream_flood` left white streaks on the pendant chart's soft background, Dec 12). Give `"product_box": [x0,y0,x1,y1]` in source pixels around the product only (not text or dimension lines). `cream_wall` is for a plain wall with a colour of its own (beige, tan) that `cream` leaves patchy because the wall is too saturated: everything outside the product mask goes cream with the wall's brightness kept, so a lit lamp's glow stays (tiered pendant lit photo, Dec 14). Use it only on a bare wall with no props, since anything that isn't the product goes cream. None redraws anything. Join with + and they run left to right. Optional image fields: `"crop": [x0,y0,x1,y1]` cuts one product out of a group photo before any action, in the original's pixels (audit `w`, `h`), and `"lit": true` keeps a lit shade's own glow in `studio_brand` (without it the glow is washed toward the backdrop). Put detext first (`detext+upscale`), since its boxes are in the original's pixels. Any action other than keep or cut makes a new image at `out/<handle>/process/<position>-<role>-<key>.jpg`.
Commit it and wait for its results commit, as in step 2. Processing is free, so rerun whenever the plan changes. Push one plans commit at a time and wait for its run to start: GitHub keeps one waiting run, so a newer push cancels an older waiting one (a chart fix was lost this way, Nov 30). Put plans that must run together in one commit. Each image takes 1 to 3 minutes and the log prints `start` and the finished file per image. A run stuck past 20 minutes: `gh api -X POST repos/Aahil-99/aviorio-images/actions/runs/<id>/force-cancel`, then dispatch it again.

### 5. Review grid (checkpoint 1)
Read `out/<handle>/process/review_grid.jpg`. It shows EVERY photo of the product in store order, numbered, with the call under each (green keep, red cut, amber ask). Never show only the scene photos: Aahil wants to see and decide all of them (Aahil, Nov 30). Grid numbers are `review_no` in `plan_result.json`. Say the count ("All 10 photos, 8 keep, 2 cut"). Then: "Here are all the photos with my call under each. Reply with any you'd change, like cut 2, keep 5." Wait for his reply.
To show the grid again after a plan change without reprocessing, commit a copy of the plan as `plans/<handle>-grid.json` with `"mode": "grid"`. It writes only `out/<handle>-grid/grid/review_grid.jpg` in under a minute.
- His reply is final for those photos. "Your calls are fine" decides every keep and cut. "Fine except 3" flips number 3 (if 3 was an ask, ask him which). Any `ask` call still needs his answer, so ask it in one line.
- A photo he already decided in `examples/decisions.jsonl` (same url) keeps his call. Mark it "(yours, <date>)" in the call.
- Update the plan and rerun if anything changed.
- Append one line per newly decided photo to `examples/decisions.jsonl`: `{"date", "product": "<handle>", "key", "url", "aahil": "keep" or "cut", "why"}`. Where he overrode your call, write the rule into the section it belongs to.

### 6. Preview (checkpoint 2)
Read `preview.jpg` (tall, so read it in parts), `plan_result.json` and the `zoom-` sheets. Check every new image: no cut-off edges, no smeared text, no leftover watermark, main photo centred, upscale not waxy (keep the original if the upscale looks worse). Open every studio shot at 2x around the base and edges: fuzzy means it was stretched, so recrop from the original (see Deciding 5). Fix and rerun any that fail.
Show Aahil the preview with:
- one line per change ("6 upscaled 4x from 480 px. 11 cut: German text.")
- the alt text list
- the description changes the photos call for (Hard rules: the image is king), old and new wording
- the **CJ check** result: the CJ listing, which store photos or charts don't match what CJ ships and what you did, and any CJ photo added
- the variant table from **Variant photo check** (each option, the photo it opens, and whether it was already right before)
- essential shots still missing and any variant without a photo of its own finish
- over about 20 photos, the extras, for him to choose
- if ACTIVE, that shoppers see it at once. If DRAFT, that it will be published.
Ask: "Should I apply these to <product> and set it live?"

### 7. Apply and go live (only on his yes for this product)
Follow **Applying**.
Good enough: a re-read shows the planned count, order, main photo, alt text and status, and **Variant photo check** passes on the live product. The product is not done until it passes.

### 8. Report
Tell Aahil images before and after, what changed, which photo each option now opens on, what's still missing, and the product link. Nothing is spent. List every product now live and optimized that has no Google Ads scene yet (empty `aviorio.ads_scene_media_ids`) as "ready for a scene", so he can run aviorio-google-ads-scenes on them (Aahil, Dec 13). Products flagged needs a scene come first in that list, each with the shot it lacks.

## Human checkpoints
- Step 5: Aahil decides every photo.
- Step 6: nothing in the store changes until he says yes to that product's preview. His yes covers that product only.

## Hard rules
- Never ask Aahil for a Shopify token or any key. The pipeline needs none.
- No cap on photos. Every good photo stays (Aahil).
- Never cut a good photo because a similar one exists. A duplicate is the same photo resized or recropped. Keep the sharpest copy. The same scene in two light colours is not a duplicate (see S5).
- No generated scenes, relit photos, painted glow or new angles (Aahil, Nov 29). A real lit photo cut out onto the cream backdrop is fine: its glow is real. If he asks for a lifestyle scene, finish optimizing, then hand the product to aviorio-google-ads-scenes (and flag needs a scene if the gap is real). This skill never generates one itself.
- Exception: a Google Ads scene Aahil approved (its MediaImage id is listed in product metafield `aviorio.ads_scene_media_ids`) is never cut, recropped, recoloured or moved by this skill. Keep it as the 2nd photo, or right after its variant's photo, and show it in the grid marked "approved scene, kept". Only Aahil can remove one (Dec 13).
- No promo text, badges or watermarks on the main photo (Google Shopping rejects them).
- Never point a variant at a photo of another finish. A size variant opens on a photo of its own size whenever the gallery has one (Aahil, Dec 7: clicking a size must move the gallery), so the shopper sees the gallery change. Only variants with no photo of their own size, and light-mode variants, share their size's photo or the main photo. If a variant has no photo of its own finish, list it in step 6 and look for one (see More real photos).
- Never cut an image a variant uses until that variant points at its replacement. The exception: when a variant's only photo is cut off or otherwise bad, call it cut in the plan and flag it to Aahil by name in the grid reply and the preview ("Golden Sands white: its only photo is cut off on the left, cut it?"). He looks at it and decides, since it is rare (Aahil, Dec 13). Before asking, look for a whole photo of that exact version (CJ check, More real photos) so he can choose a replacement. Never keep a bad photo quietly to cover a variant: the Golden Sands white sand lamp photo was cut off on the left and showed a second size, and I kept it for that reason (Dec 13).
- Apply exactly the plan Aahil approved. Never keep a photo the approved plan cuts, or add one he didn't see in the grid. If applying it leaves a gap, apply it and tell him (Aahil, Dec 13).
- Missing essential shots don't block launch unless Aahil says so.
- Nothing copy-pasted or fake-looking stays in the gallery: a pasted-in hand, person or product makes the product look dropshipped and lowers its perceived value (Aahil, Nov 30). A real hand holding the product is fine. A scene that may be AI-made but is well made stays: light falls naturally, the product looks right and nothing is warped or pasted on (Aahil, Nov 30, he kept all 7 Glass Dome Table Lamp scenes). Cut it only when the fake shows.
- Every photo shows something the shopper can buy (Aahil, Nov 30). A colour, finish or pack size the variants don't offer gets cut, like a red shade when no red variant exists, or 2-light and 4-pack shots when only single lights are sold. If a matching variant exists (a pair, an RGB version), keep the photo and point that variant at it.
- Judge every photo against the whole gallery, never on its own (Aahil, Dec 14: "You have to always think about the context of all the images present"). Before cutting a weak photo, ask what it shows that no other kept photo shows: the only pair or pack shot, the only view of a part, the only photo of a variant or the only good look at the product in use. If nothing else shows it, keep the best of the weak photos and flag the product as needs a scene for that shot (see Scene hand-off). If other photos already cover it, cut it. Owl, Dec 14: he kept photo 2, the least pasted-in of the pair shots, because 2 Pieces needs one, and cut the others. Lantern, Dec 14: he let photo 15 go because so many other angles exist.
- Square photos (Aahil, Nov 30). A wide or tall photo gets a square `crop` (source pixels) when the product and everything that sells it stay whole in the square. If a square crop would cut the product, keep the photo at its own shape. Never pad a photo with white or cream bars to make it square.
- The image is king of information (Aahil, Nov 30). When a kept photo states a measurement, capacity, power source (battery, USB, solar, plug), an included part (remote, cable, mount), a certification (ETL, UL, CE) or a feature that the description leaves out or gives differently, change the description to match the photo. Add it without asking, certifications included (Aahil, Nov 30: the image should be congruent with the product page). Copy the photo's figure exactly, even when it looks wrong (a chart reading 15 cm and 5.5 in puts 5.5 in in the description, Aahil, Nov 30). Only two kept photos that disagree with each other go to Aahil as a question first. Show the description changes in step 6 and apply them in step 7 on his yes.
- No browser step in this skill. Everything runs in the cloud: GitHub, Shopify and the CJ connector (Aahil, Nov 30).

## Self-improvement
This skill is never finished. It lives in two places that must always match (Aahil, Nov 30):
- the working copy, `/mnt/project-files/aviorio-skill-updates/aviorio-image-optimizer/` (SKILL.md, SETUP.md, `scripts/imgtool.py`, `github-repo/`)
- the GitHub repo `Aahil-99/aviorio-images` (`skill/SKILL.md`, `skill/SETUP.md`, `imgtool.py`, `requirements.txt`, `.github/workflows/images.yml`)
Every change to the skill text or code is made in both and pushed to GitHub in the same turn, then checked with `cmp` that each pair is identical. Run the sync script `skill/sync-check.sh` in the repo: it prints any file that differs and exits with an error. Never report a skill update as done until it prints "all in sync" and the push has landed.
- When Aahil corrects a result, write the rule into the step or section it belongs to, marked (Aahil, date).
- Every grid decision goes to `examples/decisions.jsonl`.
- After a change, delete any line that no longer changes what the agent does, then send the SKILL.md path to the channel chat so it posts a save card. Aahil saves it himself.

## Routing
| Step | Section |
|---|---|
| 2b | CJ check |
| 3 | Product types, Grading, Fake-photo check |
| 4 | Deciding, Product types, More real photos, Alt text |
| 4, 6, 7 | Variant photo check |
| 7 | Applying |

## Scene hand-off
The optimizer runs first, then aviorio-google-ads-scenes fills gaps it can't (Aahil, Dec 14). Flag a product as needs a scene when, after the calls, a variant, pack or pair has only a weak or pasted-looking photo, there is no good lit or in-use photo, or fewer than about 4 good photos remain. Write the gap into the plan as `"scene_needed": "<missing shots>"`, say it in the preview under the product, and set the metafield at apply (Applying step 7). Never generate the scene here.

## CJ check
Every photo, chart and spec must match the product CJ actually ships (Aahil, Dec 13: older products were imported before the current POKY skills and research bot, so their galleries were never checked against CJ). Cloud only: Google Sheets, the CJ connector and GitHub. No browser, no paid calls.
1. Find the link. Sourcing Map (sheet `1481hAE96515QXvd_SpNjD77B3p7Og6z94kMkwF_r4KA`): `Product registry` row whose column A is the Shopify product id gives the CJ listing (H), image test evidence (I) and links confirmed (J). `Variant links` rows for the same product id give each variant's route, CJ variant SKU and vid. Shopify metafields alone are not enough: the sand lamp was linked in the Sourcing Map with nothing in Shopify (Dec 13). Never run a new CJ image search here: that runs once per product, in the checklist or research bot.
2. No CJ listing on record (or route DF or none for every variant): skip the rest, grade from photos and the description as before, and say "No CJ link on record" in the preview.
3. Read CJ: `get_product_detail` with `productSku` = the listing. Note `description` (dimensions, specs, packing list), every variant (`variantKey`, `variantImage`) and every image in `productImage` and the description's `<img>` links.
4. Look at them on GitHub, since CJ's image host is blocked here: write `plans/<handle>-cj.json` with `"mode": "grid"`, store photos first as `s01`, `s02`... (`"call": "ask store photo 3"`) then CJ photos as `c01`... with a call naming what each shows (`"keep CJ White Yellow"`, `"keep CJ 2PCS pack"`, `"keep CJ description"`). Commit and read `out/<handle>-cj/grid/review_grid.jpg`.
5. Compare and act, writing each finding into the plan's calls:
   - A store photo that shows something no linked CJ variant ships (another colour, frame, size, part or pack count): cut it (`cut not CJ`), unless a store variant that is sold out or routed elsewhere sells exactly that, then say so.
   - A size chart or spec photo whose figures differ from CJ's listed dimensions or specs: CJ decides (Aahil, Dec 13: consult the CJ link). If CJ has its own chart with the right figures, add it and cut the wrong one. Otherwise call the chart `ask` with both figures and use CJ's figure in the description change. With no CJ link, the image-is-king rule still decides.
   - CJ's own text and CJ's own chart disagree (sand lamp: text 28 x 17 cm, chart 27 x 18 cm, Dec 13): change nothing, show Aahil both figures and ask which to use.
   - Different angle, same product: keep. A side or top view of the same item is not a mismatch unless the variants differ (Aahil, Dec 13, sand lamp side views).
   - A variant with no photo of its own finish: use its CJ `variantImage` if it passes the fake-photo check, shows the whole product with no part cut off, and carries no size chart or text a crop can't remove without cutting the product, and the store has nothing better. Otherwise leave the variant without a photo and flag it to Aahil. A variant whose Variant links route is `none` and which is sold out needs no photo: list it as not made by CJ, never fill it with another finish.
   - CJ photos the store lacks that pass the fake-photo check: add them as new plan images with `"media_id": ""` when they fill a gap (More real photos).
6. CJ's photos only show what ships. They never override Aahil's keep on a store photo that shows the same product.
7. Page vs CJ (Aahil, Dec 14: photos congruent with the page, the page congruent with CJ). Compare the live title, description and options with CJ's description and variants: material, every dimension, IP rating, wattage, lumens, battery, voltage, light tones and which variants CJ makes. aviorio-product-checklist C-24 owns this, but products certified before C-24 compared copy with CJ were never checked: their registry Notes (column O) have no "copy to CJ spec" or C-24 entry (Solar Outdoor Lantern, certified 26 to 29 Nov, page said aluminum and IP65 while CJ says stainless steel). List every mismatch in the preview with the page's words and CJ's words, propose the description change (CJ wins, as in C-24), and apply it only on his yes. Variants CJ doesn't make go in the preview as a question, never removed here.
   Before calling anything a mismatch (Dec 14, batch 6: three wrong flags on the moon light and travertine sconce):
   - Read the registry Notes (column O) first. A CJ ticket answer recorded there (sconce J-059: 110-240V, E27, bulbs included) outranks CJ's listing text. A "copy rewritten to CJ spec" or C-24 entry means the copy was already checked, so only check what changed since.
   - Compare only with the CJ variants that Variant links routes to, never other variants on the same listing (the sconce's slotted 28 cm card says G9, the moon's older 36W size photo).
   - A page line about a variant that is sold out with route none is not a mismatch.
   - A spec that matches CJ is congruent even if it looks wrong for the US (220V). Raise that as its own question to Aahil, never as a page mismatch.

## Variant photo check
A required check (Aahil, Nov 30). When a shopper picks an option, the gallery jumps to that variant's photo, so every variant must open on a photo of itself. Products with only "Default Title" pass with nothing to do.
1. Plan (step 4): for each variant, read its option values (colour, finish, version, size, light mode) and give it a `key` whose photo shows that same thing. Black opens on a black photo, Gold on gold, Hardwired on the hardwired version. Size variants open on a photo of that size when one exists (Petite on the Petite shot, Grand on the Grand shot). Light-mode variants share their size's photo unless a photo of that light mode exists. Only when no photo of a size exists does that size share the main photo, and the preview lists it as a gap. Never point a variant at a cut photo, and if he cuts the photo a variant uses, move the variant to the next best photo of the same finish.
2. Preview (step 6): show one line per variant: option, the grid number and one-line description of its photo, and whether the live product already had it right ("Matte Black: 7, black light on cream. Before: black framed-pictures photo, right finish."). A variant with no photo of its own finish is a gap: say so and look for one (More real photos). Never fill it with another finish.
3. After applying: re-read `variants(first: 100) { title selectedOptions { name value } media(first: 1) { nodes { id } } }` and match every variant's media id to its planned `key`. Then open each variant's photo and confirm by eye it shows that option. Any mismatch: fix it with detach and append, re-read, and only then report. Say in the report that this check passed.

## Grading
Roles: hero, lit, unlit, in-setting (a room, porch or garden, for scale), in-use (the product doing its job, real hands fine), dimensions, specs, detail, texture (material or pile close-up), angle, open (inside, capacity, what fits), feature (sensor, remote, colour modes, solar, timer, controls), light-colour, finish, size-option, pack (how many come in a pack or set), model (clothing worn), box, lifestyle.
- **good**: short side 1,500 px or more, sharp at its size, clean, English or no text.
- **weak-fixable**: good content but 400 to 1,499 px (upscale helps a slightly soft one too), or a stray watermark at any size. A soft photo of 1,500 px or more can't be fixed: good if still usable, otherwise bad.
- **bad**: the product cut off (any part of the frame, base, shade or arc touching or past the photo's edge, or sliced by an earlier crop, Aahil, Dec 13: "a slightly cut off image is bad"), blurry, dark or noisy beyond repair, under about 400 px, foreign-language text or markings on the product or its box (Chinese characters count, Aahil, Nov 30), competitor branding, wrong product or variant, specs that contradict the listing, or fails the fake-photo check.

## Fake-photo check
Supplier scene photos are usually a product render pasted on a stock photo. Polish is not a pass. Compare each one with the cleanest real studio shot and crop the product edges at 2x.

First ask whether the setting fits where the product is used (Aahil, Nov 30). An outdoor solar light belongs in a garden, on a lawn or by a path, and those shots are encouraged. An indoor lamp, like the stained glass book lamp, never belongs in a garden: cut it as H7. A setting that fits is not a reason to cut, so don't call H1 on it unless the light clearly clashes. **Product types** lists where each other kind of product belongs (a rug in a room, a kindling splitter by a fireplace or log pile, a towel warmer in a bathroom).

Hard, one yes cuts it:
- H1 Light mismatch: anything lit differently from the scene (daylight plant in a night scene, housing evenly lit in the dark, shadows in different directions).
- H2 No contact: product or person floats, no bracket or contact shadow, haloed cut-out edges.
- H3 Not the real product: different colour or finish from the studio shot, missing or extra parts, too small or dark to read. Judge it by the frame's shape and proportions against the real unlit photos. Colour cast from the product's own glow, a dark or grey look from scene lighting, or a top-down angle that makes the frosted column read as a candle are not H3. When only colour or angle makes it look different, call it ask, not cut (Aahil, Nov 29).
- H4 Painted light (lit products only): `blown` 0.15 or more, a glow with a hard edge or no source, a light pool that doesn't fall off.
- H5 AI or editing damage: warped hands or geometry, smeared edges, blocky patches, nonsense text.
- H6 Overlaid effects: rain, arrows, rings or sparkles pasted over a scene. A well-made feature graphic that shows how the product works (heat glow, airflow, scent leaves) stays (Aahil, Nov 30, towel warmer).
- H7 Wrong setting: the scene doesn't fit where the product is used (indoor lamp outdoors, outdoor light on a bedside table).
- H8 Inset photo: a small second photo dropped into a corner of the shot, or a gallery photo reused with text and an inset added (Aahil, Nov 30, kindling splitter).

Soft, two yeses cut it, one means ask:
- S1 Scale looks off next to doors, people or furniture.
- S2 Product looks plastic or CGI against a real background.
- S3 Clearly less detail than the other photos.
- S4 Stock person who adds nothing about the product. Real people in a gift or lifestyle collage that shows who it's for are fine (Aahil, Nov 30, towel warmer).
- S5 Same scene twice with only the light colour changed, and the product doesn't sell both colours (keep the better one).

Worked examples, Solar Motion Sensor Wall Light, Nov 27 (Aahil's calls). Cut: woman walking under the light (H1 H2), rain over the light (H2 H6), light floating on a wall with charging arrows (H2 H6 S3), tiny dark light with a painted yellow floor glow (H3 H4), orange wall where the housing reads brown (H3 H4), warm close shot with a daylight plant (H1 H4). Kept: garage and grey wall dusk shots, cool-white lit wall with natural fall-off, plain studio shots. I first kept three of these because they looked professional.

Worked examples, Solar Outdoor Lantern, Nov 29 (Aahil's calls). Cut: white-frame lanterns (H3), rain over the lanterns (H6), two lit deck and patio shots whose glow looks AI and pasted in. Kept: a sunset wall shot and a dusk patio shot I first cut as wood-lined (the orange was the glow on black), a top-down deck shot I first cut as real candles (it was the frosted column), and a resort pool shot where grey frames were only the lighting. He cut two lit shots I had kept or cut for the wrong reason because the glow looked AI and pasted in: look hard at how the light falls on the ground and the product edges in every lit scene.

Worked example, Solar Outdoor Lantern, Nov 30 (Aahil's calls). Main photo: three lit lanterns cropped from the two night garden photos and placed on cream. Dusk wall crops failed (frame lost in the dark sky). The first set was fuzzy because it was cropped from the 2x outputs, and redone from the 800 px originals with 4x it was sharp. He picked the one with the strongest glow as the main photo. On Dec 7 he found the gallery didn't move when he clicked a size, because every variant pointed at that one photo. Each size now opens on its own size shot (Petite, Classic, Grand), with the 3-Tone variants following their size.

Worked examples, Nov 30 (Aahil's calls on 5 more). Retro Mushroom Lamp: cut the red-shade photo (no red variant), 4 exact copies and the size chart repeated in two other colours. Wireless Accent Spotlight: cut every 2-light and 4-pack shot (no pair variant), kept the RGB photo for the RGB variant. Glass Dome Table Lamp: kept all 7 possibly AI-made scenes because they look well made. Wall Reading Light: kept real photos of the light standing on a table, because they still show the product clearly. Solar Globe Wall Light: cut a 3-light-colour collage (only warm white is sold), product cropped out onto cream.

Worked examples, Nov 30 (Aahil's calls on 4 products). Solar Spotlight: I cut four garden scenes for light mismatch (H1) and he kept three of them. A lit spotlight in a daylight or dusk garden is fine, because that is where it is used. H1 needs a clear clash, like a daylight-bright plant in a night scene. He cut the one that looked pasted in. He called the clean grey studio render "perfect" (I had cut it as a copy of the white one, but the angle differed), so only exact copies are duplicates. Even so he chose garden photo 1 as the main photo, because it shows the product big, in nice light, in a scene that looks real, and the render went second, recoloured to cream. A hardwired variant shown without its solar panel is fine for that variant. Picture Light: he cut both photos of a hand holding the remote, only because the hand looks AI and pasted in. Rice Paper Lamp and Stacked Books Lamp: every photo kept, with photo 1 (the real lit scene) as the main photo on both, not a cream shot.

Worked examples, Nov 30 (Aahil's calls on 5 non-lamp products). Towel warmer: kept the gift collage with real people, the heat glow cutaway and the aromatherapy graphic I had cut or queried. Kindling splitter: cut two shots with a photo pasted into a corner (H8) and one that reused photo 3 with text, kept the in-use and lever shots, main photo is the one with every part. Grain container: cut the photo with Chinese markings, kept four containers in use. Wall clock: kept a dining room scene I cut as generated, because it looks really good.

## Deciding
1. Keep every good image.
2. Fix weak-fixable ones: `upscale` (4x under 800 px, 2x up to 1,500 px), `detext`, or both.
   - `detext` needs `"text_boxes": [[x0,y0,x1,y1]]` measured on the full-size original, each box around the centre of the watermark text. With no boxes it removes every piece of text, product labels included.
   - A logo with no letters isn't removed. List it for Aahil.
3. Cut bad images and duplicates.
4. Cutting can leave a job empty. Still cut, follow the variant rule in Hard rules, and list the gap.
5. Main photo for a lamp, in this order of preference (Aahil, Nov 30). Other product types: see **Product types**.
   - First choice: a real photo that already shows the product well. The lamp fills most of the frame, close up like a hero shot, switched on, in a natural, well-lit scene with a nice background (his example: rice lamp photo 1, the lamp glowing on a wooden dresser). Use it as is. Don't make a cream shot when a photo like this exists, even when a clean cream shot is already in the gallery (Aahil, Dec 14: on the solar outdoor lantern I kept a cream shot first and he moved photo 4, lit lanterns filling most of the frame in a real garden, to the main photo).
   - Second choice: the lamp switched on, on the Aviorio cream backdrop, when no photo passes that test (he chose spotlight garden photo 1 over a studio render he called perfect). Research on Nov 30: top dropship lamp sellers on Google Shopping show the lamp lit on a plain background, so this is the safe fallback.
   - Use `studio_brand` with `"lit": true` for indoor and outdoor lamps (Aahil approved it on the outdoor lantern). Cream runs (243,235,219) to (218,201,173), warmed on his ask Nov 30. Use plain `studio` (light grey) only if he asks.
   - No lit studio shot: take the clearest single lit product from a real lit scene photo with `crop` on the original's pixels, then `upscale+studio_brand`. Never crop a processed output from `out/`: it is already enlarged, and the result came out fuzzy (Aahil, Nov 30). Supplier photos are often only 800 px, so the 4x upscale must run on the small crop.
   - Pick a lamp against a mid-tone background with nothing solid inside its frame. A dark frame against a dark dusk sky lost its edges, and a crop with paving inside the frame kept a slab.
   - Variants still point at their own size shot, never all at this photo (Aahil, Dec 7). Keep the plain size shots in the gallery, since the size variants open on them.
   - The warm glow makes the inside of a black frame look bronze. That is the real light, so mention it, don't fix it.
   - No lit photo at all: unlit `studio_brand`, and list the lit main photo as missing.
6. Every photo on a plain white background gets `cream` (product shots), `cream_chart` (a size chart with a product photo) or `cream_flat` (a pure line drawing), so the gallery shares the Aviorio cream look (Aahil, Nov 30). The product's own white or light parts must stay as they were: `cream_flat` on a chart with a white globe and a white shade turned them cream (Aahil, Nov 30). Before the preview, compare every cream output with its original and redo any where the product changed colour. Also check that no part of the product was cut away (Aahil, Dec 12: the white pendant shade in the size chart lost its top-left corner where a reflection made it the same white as the background, and he called it low quality and cut-off looking). The process run checks this itself: any cream output whose product outline runs through a spot with no edge in the photo gets `edge_check` in plan_result.json and a before|after zoom `edge-<position>-<key>.jpg`. Open every edge zoom. If the outline there is cut, flat or jagged, rerun with `cream_mirror` for a symmetric product. If it still looks cut, keep the photo on white, and if the photo is also weak (under about 600 px or blurry), cut it. Never show Aahil a product that looks cut off. Also check the background has no white streaks or patches left, and that no label is cut off at the photo's edge (remove it with `detext` and `"clear_boxes": [[x0,y0,x1,y1]]` in source pixels, which clears the whole box, pointer lines included, where `text_boxes` only removes the words OCR reads. Always give `text_boxes` too: with none, detext removes every word in the photo, sizes included). Combine with upscale as `upscale+cream`. Only the colour changes: the shadow, the product and the light stay exactly as in the photo, so a good studio shot like the spotlight render keeps everything that made it good. Photos with a coloured, grey or photographic background stay as they are: cream is only for plain white (Aahil, Dec 12). Measure the edge colour before deciding, since light grey can look white in a grid. Say "on a cream backdrop" in the alt text.
   A white or pale product on white gets `cream_white`, so it still goes cream (Aahil, Nov 30: he wants cream on white products too). Check the output against the original: the product, and any white props beside it, must be the same white, with no white halo along the edge (the first try left one and looked pasted on). If it tinted or haloed, keep the original and tell Aahil it couldn't be done for that photo. Skip cream, and say why, only when the product fills the frame edge to edge (a rug shot from above).

7. Essentials for a lamp (other types: **Product types**): hero, lit, unlit, in-setting, dimensions, detail, each finish the variants offer. List any without a good photo. Dimensions come from the supplier, never guessed.
8. Order: hero, lit in a real setting, in-setting for scale, dimensions, lit vs unlit or light colours, details and finish, angles, features, colour options. Every other good photo follows, similar shots together (Aahil: photos past this order are fine if they are good). Box last.

## Product types
For anything that isn't a lamp, use its row below in place of the lamp lines in Deciding 5, 7 and 8. Everything else (grading, fake-photo check, cream, sold options only, variant check) applies the same. Match on the `productType` prefix. An unlisted type: use the closest row and say which in the preview.

Main photo for a non-lamp (his lamp rule, extended to other products on his ask, Nov 30): first a real photo where the product fills most of the frame, in a natural, well-lit setting that fits, used as is. Otherwise the clearest whole-product shot as `studio_brand` with `"keep_white": true` (no `lit`), or `cream` if it is already on white. Always set `keep_white` on non-lamps: without it `studio_brand` tints near-white parts toward cream, which suits clear lamp glass but turned white product parts cream. Clothing: the front view on the model, or flat front view if there is no model shot.

| Type | Belongs in (H7) | Essentials | Order after the main photo |
|---|---|---|---|
| Home Textiles (rugs, bath and door mats) | Rugs: a living room, bedroom or hallway floor. Bath mats: a bathroom floor. Door mats: at a front door. | full top view, in-room for scale, pile or texture close-up, edge and backing, size chart, each colour | in-room, full top view, texture, edge and backing, size chart, colours, other good shots |
| Bath > Towel Warmers | a bathroom, on a counter, floor or wall | hero, in-use with towels, open or inside, controls and timer, dimensions with what fits, each colour | in-use, open, controls, dimensions, colours, other good shots |
| Outdoor Living > Firewood Tools, Home Decor > Firewood Racks | by a fireplace, log pile, shed or patio, on the ground or a stump | hero, in-use (a real hand splitting a log is fine), scale next to logs, blade or weld and base detail, mounting holes, dimensions | in-use, scale, details, dimensions, other good shots |
| Outdoor Living (hammocks, cushions, shade sails) | a garden, patio or deck, set up as sold | installed outdoors, scale with a person or furniture, fabric close-up, fittings, size chart, each colour | installed, scale, fabric, fittings, size chart, colours, other good shots |
| Home Decor (clocks, frames, wall decor, candle warmers, entryway storage) | the room it is used in: wall, mantel, shelf, hallway | hero, on a wall or shelf for scale, detail and finish, dimensions, each finish | in-setting, detail, dimensions, finishes, other good shots |
| Kitchen & Storage | a kitchen counter, pantry or under a sink | hero, in-use, open or with food inside, capacity, dimensions, each colour or size | in-use, open, capacity, dimensions, options, other good shots |
| Clothing and Boots | on a model, or flat lay on a plain backdrop. No room scenes needed. | front, back, side, fabric close-up, detail (zip, buttons, sole), size chart, each colour | back, side, model shots, fabric, details, size chart, colours, other good shots |

- Packs and sets (2-packs, 4-packs, sets of pods or cushions): a photo showing a count stays only when a variant sells that count, and that variant points at it. A photo of more items than any variant sells gets cut (Hard rules: every photo shows something buyable).
- Several of the same item in use (four containers on a pantry shelf) is not a pack. It stays when it only shows the product in use (Aahil, Nov 30, grain container).
- Size variants of one colour open on a photo of their own size when one exists (Aahil, Dec 7), otherwise on that colour's main photo. A size chart is required for rugs, mats, outdoor fabrics and clothing. List it as missing if there is none.
- Dimensions and fit come from the supplier, never guessed.

## More real photos
When a product has few photos (5 or fewer) or few angles and settings, look for more real photos of the same product (Aahil, Nov 30). Cloud only, never a browser:
1. CJ connector: start with the linked listing from **CJ check**. Only with no link, `search_products` with the product's name, then `get_product_detail` on each close match. Its `productImageSet`, variant images and the `<img>` links in `description` are the candidates.
2. View them through GitHub, since CJ's image host is blocked here: write `plans/<handle>-cj-check.json` with `"mode": "grid"`, one image per url with a call naming its source, and commit it. Read `out/<handle>-cj-check/grid/review_grid.jpg`.
3. Keep only photos of the exact same product (same shapes, colours, lead lines, size) that pass the fake-photo check. Add each as a new plan image with `"media_id": ""`.
4. Nothing found is fine. Say so in one line.

## Alt text
One plain sentence per kept photo, 8 to 20 words, under 125 characters, all different.
- Say what it shows: product name, finish or colour, lit or unlit and the light colour, the setting, the angle or detail.
- Examples: "Solar motion sensor wall light lit cool white on a grey garage wall at dusk". "Kindling splitter on a tree stump with split oak logs beside a stone fireplace".
- A variant's photo names the variant. A dimensions photo says "Size chart for ... with width, height and depth".
- Only facts the photo and listing show. No "image of", promo words, prices or keyword lists.

## Applying
Shopify `graphql_mutation`, in this order:
1. Add every new image (action other than keep or cut): `productUpdate(product: {id}, media: [{originalSource: "https://raw.githubusercontent.com/Aahil-99/aviorio-images/main/out/<handle>/process/<file>", alt, mediaContentType: IMAGE}])`. Wait until each is READY.
2. Variants: `productVariantDetachMedia` then `productVariantAppendMedia` so each variant points at the image its `key` names. Re-read each variant's media right away and match it to its `key` before removing anything.
3. Remove cut images and the originals of new images: `fileUpdate(files: [{id: <media id>, referencesToRemove: [<product id>]}])`. They stay in Shopify Files.
4. Order: `productReorderMedia` with each photo at plan position minus 1 (0-based, as strings). Wait for its job to finish.
5. Alt on kept photos: `fileUpdate(files: [{id, alt}])` where it changed.
6. Description: on his yes, apply the description changes from the preview with `productUpdate(product: {id, descriptionHtml})`, changing only those sentences, then re-read it.
7. Mark it optimized: `metafieldsSet(metafields: [{ownerId: <product id>, namespace: "aviorio", key: "images_optimized", type: "date", value: "<today YYYY-MM-DD>"}])`. aviorio-google-ads-scenes only takes products with this set or an applied plan in the repo (Aahil, Dec 13). If the plan flagged needs a scene, also set `aviorio.scene_needed` (single_line_text_field) to the missing shots in plain words, like "real photo of the 2-piece pair in a garden".
8. Re-read media and alt text and confirm. Then run **Variant photo check** step 3 on the live product. Use `mediaUserErrors` on `productReorderMedia` (`userErrors` there is deprecated and refused).
8. Draft products: read the last aviorio-product-checklist result for this product (don't run it here, and ask Aahil if you can't find one). If it hasn't passed, tell Aahil and stop before going live. If it passed, `productUpdate(product: {id, status: ACTIVE})`, `publishablePublish` to the sales channels his other active products use, and re-read status. Then run aviorio-product-checklist's after-publish checks for this product (C-10 when it was recorded as "after publish", and C-30 to C-33), and set its Product registry Checklist status to Live.