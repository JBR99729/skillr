## Product sitemap maintenance — 31 December 2026

Keep all canonical product detail URLs under `/products/<slug>/` in `sitemap-products.xml` only (the `/products/` catalogue hub remains in `sitemap-site.xml`). Preserve their actual lastmod dates, update the product sitemap index lastmod to the newest child after each sync, and never reinsert detail URLs into the general sitemap. Do not rerun the November 19 one-off reconciliation workflow. For genuinely new products, generate a readable URL from the exact verified product title and single curriculum code (when available), with its stable numeric TpT ID suffix using scripts/product_detail_url.py. Preserve previously published URLs and separate previewUrl fields; do not create aliases or bulk migrations.

## Product sync includes real product previews — owner instruction, 28 December 2026

When the owner says “sync the products”, reconcile active TpT listings to the existing SkillrHub catalogue by exact numeric TpT product ID (from `tptUrl`), preserve URLs and product/checkout identity, and include actual inside-resource previews, not merely cover images. For each product, locate and verify the exact seller promotional preview against curriculum edition, resource type, title and version. Publish only small, clearly labelled promotional samples, normally 3–5 pages, with the real dimensions, accessible captions and source page/provenance. Never expose complete paid buyer files, assessments or answer keys, invent missing previews, or borrow images from a different same-code listing. A verified component preview on a bundle must describe the component and be supported by actual bundle membership. For matching topic guides, include a useful worked teaching example or worksheet visual only when relevant to the exact skill; preserve existing teaching content and visuals, avoid duplicate product rows/images, and keep all purchases on TpT. Direct-to-TpT rows may get a separate first-party `previewUrl` when genuine inside previews exist; retain existing `url` and `tptUrl`. Preserve existing preview fields and manifest on subsequent catalogue rebuilds. Report separately active listings with real previews, matching topic-guide visuals, and missing/unverified sources; cover images are not completed previews. Run the release-integrity and normal review gates before deployment.

### Selected free-resource excerpts — December 31, 2026

For the seven evergreen US K–6 Back to School four-page mini-packs, the owner-authorized original upload archive is corroborated by the exact active free listing, code, native PDF length and matching cover. Because these have no native promotional PDF, the reviewed single page 1 only may be shown as a watermarked **selected free-resource excerpt** with the distinct source type `seller-authorized-free-resource-excerpt`. Keep the full free pack and its answer key available on TpT, not on SkillrHub. The validator explicitly allowlists exact evidence and the reviewed image digest for each of these free SKUs; do not apply this exception to paid products, bundles, unknown IDs or additional pages. Any extension to other free products needs equivalent exact source evidence and review. Paid 3–5-page promotional previews and bundle membership rules remain unchanged.

The existing free Australian Year 3 Telling Time mini-pack (AC9M3M04, TpT ID 17492537) is separately reviewed: its 7-page owner-authorized original PDF exactly matches the already hosted source, independently corroborated by the active free native listing filename, title/code, count and byte length. Only watermarked guided examples on page 3 may be shown as an excerpt. The validator pins the existing original PDF and reviewed output SHA; the native cover digest is separate and does not establish a native PDF byte match. Maintain all existing free download paths, the original seller link and all paid preview checks.

## Main-card navigation — owner instruction, 31 October 2026

Across Foundation–Year6 Maths, English and Science topic pages, hide Quiz/Practice and Test/Assessment links on the main card and retain one floating **Practice now** button. Link it to the matching verified published app bank, using guest practice only where supported and the existing account route otherwise. Keep Topic Guide, Classroom View, worksheets, authored lessons and assessment access within the app. Unpublished app banks must not be advertised as available. The targeted link synchronizer must preserve this layout and native HTML navigation.

## Topic entry order — owner instruction, 30 October 2026

Across existing topic pages, retain authored content and use heading → introduction → detailed lesson → practice and assessment actions → optional video at the end of the topic content. This supersedes earlier video-first and video-before-lesson preferences. Run `python scripts/normalize_topic_entry_order.py` to check, or add `--write` to normalize presentation order without rebuilding lessons. Preserve all lesson and video content.

## Topic-page links and free-learning discovery — owner instruction, 29 October 2026

Every new or revised question-bank delivery includes its Practice and separate Test banks. Check the matching public topic page during DEV QA, and update that same code's links when the verified bank is promoted to app.skillrhub.com. A DEV-only bank must not be advertised as live.

On public topic pages, Practice/Quiz becomes **Free practice**, linking to `https://app.skillrhub.com/?try=1&skill=CODE` where guest practice is supported, or `?login=1&skill=CODE` for a bank requiring a free account. Test becomes **Assessment**, linking to `https://app.skillrhub.com/?assessment=CODE` only when its published Test bank exists. Preserve authentication, test agreement and explicit student-profile selection. Never silently choose another code or learner. Suppress unavailable activity links.

Update `JBR99729/skillr/data/app-question-banks.json` from verified production availability, then run `python scripts/sync_topic_bank_links.py --code CODE --write` in that repository. Verify static HTML with JavaScript disabled, the actual matching practice and assessment destinations, correct/incorrect feedback, saved progress and contribution to the global questions-answered summary (including genuine guests, excluding QA). Record this evidence in the code release handoff; links, bank availability and counting are part of completion. Maintain free-learning catalogue and llms.txt descriptions when availability/access changes. Existing content and independent review/release gates remain in force.

# Skillr Repository Instructions

## Current QA reference standard — 14 October 2026

For QA after building each skill (curriculum code) and before the nightly production build, follow [docs/QA_REFERENCE_STANDARD.md](docs/QA_REFERENCE_STANDARD.md).

This owner-approved checklist supersedes older, broader QA procedures for these two stages, including conflicting review-round requirements below. Run per-code Software QA and Teacher QA only for the requested code; run the nightly checklist before the production build. Stop once applicable checks pass. Fix and retest failures, repeating related checks only where the fix could affect them. Do not add extra QA rounds or broader audits unless the owner requests them.

**Any Critical Path failure blocks submission of the nightly build.**

## Canonical product and business philosophy

Before making product, UX, commercial, funnel, SEO, catalogue, curriculum-expansion or positioning decisions, read and preserve:

`docs/SKILLRHUB_PRODUCT_BUSINESS_PHILOSOPHY.md`

That document is the owner’s long-term SkillrHub philosophy and survives individual chats and implementation cycles. Where a proposed change conflicts with it, surface the conflict rather than silently changing the product direction.


## RED ALERT: preserve the complete site on every release

On 2026-09-06, a changed-files-only Git tree replaced main and removed the site and CNAME. This caused a production outage. Site integrity takes precedence over content throughput.

- Before any publication, read the current remote main commit and its tree. When using the GitHub tree API, `base_tree_sha` MUST be that complete tree. Never publish a tree built only from changed files, and never replace directory tree entries with partial subtrees.
- Before moving main, compare the complete candidate tree with that exact remote base. Run `node scripts/check_release_integrity.mjs BASE CANDIDATE` when the objects are available locally. For connector publication, perform the equivalent complete-tree comparison through GitHub: zero deleted paths, all core files present, unchanged CNAME, and only intended paths modified. A truncated tree response is not sufficient verification; traverse subtrees or fetch the Git objects.
- Any unexpected deletion blocks publication. Intentional deletion needs a separately reviewed maintenance change; never waive the check to publish a question bank.
- Re-read remote main immediately before updating it. If it advanced, rebuild on the new complete tree and repeat verification. Use a non-forced update only.
- After publication, verify the Pages deployment succeeded and load the live homepage and an affected practice route. A successful commit alone is not a successful deployment.
- The Release integrity workflow is a detection check until repository rules require it before merging and Pages deployment depends on it. Do not claim it alone prevents direct API pushes or deletion of the workflow itself.

## Current operating mode: stability / QA freeze

### Ongoing curriculum-code review standard

The owner confirmed on 2026-09-08 that, for all website development, **IXL is the primary external teaching and assessment benchmark; Khan Academy and other free resources are supplementary**. The official Australian Curriculum remains the authority for code requirements and year-level boundaries. Inspect relevant IXL teaching/help and representative questions before using supplementary resources to address gaps. If IXL has no suitable match or access/progression is limited, record that gap explicitly; do not describe an uninspected skill as reviewed or silently substitute another primary benchmark. Use only one IXL browser tab with human-paced interaction.

The owner confirmed this full-resource review standard on 2026-09-08. Apply it to each curriculum code being reviewed, while keeping work scoped to the requested code batch:

- Retrieve `svgSkillrHub-IXL-Research-Log.md` before research and check the latest repository review status. Reuse observed evidence and distinguish it from proposed teaching ideas or unverified source matches.
- Verify the exact official ACARA v9 descriptor and map every assessable component. Compare the actual relevant IXL skill pages, opened worked examples/help and representative questions across the observed progression. A catalogue listing is not a completed comparison. Use relevant Khan Academy lessons as supplementary conceptual evidence, within the Australian year-level boundary. Record inspected sources and any access or progression limits honestly.
- Substantively review every question, answer choice, correct answer, explanation and visual. Check meaningful variety, unambiguous answers, age suitability and complete curriculum coverage. Year 3 and above require at least 48 Practice and 16 Test questions per code; counts and structural validators do not establish content quality.
- Review and strengthen the same code's Topic Guide, Classroom View and worksheet/homework alongside its Practice and Test banks. Correct gaps and weak explanations, provide useful worked examples and mathematical/scientific/language models, and keep the resources consistent. Preserve strong existing content, current design, functionality, free access, no-login access and the existing resource flow. Do not use this instruction as permission for a broad rebuild or an architecture change.
- Use parallel research/authoring with separate independent reviewers when running the owner's delegated review workflow. The independent reviewer must inspect the final authored content, identify corrections by question/resource, recheck fixes and record the reviewed artifact identity before publication. An author cannot independently approve their own work.
- Publish only reviewed content through the review-aware publisher and ledger below. Preserve the complete latest main tree, unrelated changes and all existing paths; perform non-forced updates and verify release checks, GitHub Actions, Pages and live activities. A year-and-subject Content Verified badge remains off until every code in that group is reviewed.

### Content verification badge release condition

When publishing a reviewed production bank, use the review-aware publisher:

`node scripts/publish_production_question_bank.mjs PATH_TO_BANK.json --reviewed`

If a code was published through a specialised script, immediately run:

`node scripts/update_content_verification_status.mjs --record CURRICULUM_CODE`

The command is the required review ledger update. It refuses to record a code unless both published question files exist. A year-and-subject badge activates only when every code listed on that subject's curriculum hub is recorded as reviewed. Commit the ledger and all generated About, Editorial Standards, subject-hub, `ai-index.json`, `llms.txt` and `llms-full.txt` changes with the final code release. Never add or claim a verified badge manually. Run `node scripts/update_content_verification_status.mjs --check` before publishing any verification-status change.

Until the owner explicitly lifts this freeze, do **not** add new product features or perform broad curriculum rebuilds. Work is limited to QA, bug fixes, SEO/indexability fixes, accessibility fixes, factual/content corrections, and changes driven by real user, teacher or parent feedback.

Individual curriculum-code maintenance is allowed. A request to fix or improve one curriculum code, or a clearly named small set of curriculum codes, must stay scoped to those codes and must not be expanded into a site-wide rewrite.

Protect the core user journey for every curriculum code: **Topic Guide → Teacher Slides → Practice Sheet / Worksheet → Practice → Test**. A change that breaks, removes, empties or silently reroutes any of these is a release blocker.

Existing mass-build and migration workflows are maintenance tools, not permission to regenerate the site. Do not run, introduce or expand broad generators that rewrite all topic pages, teacher decks, worksheets or practice content unless the owner explicitly asks for that site-wide operation. Prefer the smallest direct patch to the affected curriculum code(s).

SEO is also in light-touch maintenance mode. Preserve the current titles, descriptions, canonicals, sitemap strategy and keyword architecture unless a specific page has a verified defect or the owner explicitly requests an SEO change. Weekly SEO cleanup should be evidence-led from Search Console: prioritise queries/pages ranking worse than position 30, improve only the relevant individual pages, and do not use that cleanup as a reason for site-wide rewrites.

## Curriculum topic guides and teacher slides

The user explicitly unlocked Topic Guide + Teacher Slide v1.1 on 2026-08-17. The old live-renderer architecture is superseded.

Before creating, rebuilding or reviewing any curriculum topic guide or teacher slide, read and follow:

- `docs/static-curriculum-architecture-v2.md`
- `docs/skillr-long-life-curriculum-content-standard.md` for content-quality rules that do not conflict with v2

The **Static Topic Guide + Fixed Teacher Presentation standard (v2)** is mandatory for Foundation-Year 10 across Maths, English and Science.

### Non-negotiable topic-page rules

- Canonical topic content must exist directly in the topic page HTML. Do not require JavaScript to fetch, assemble or render curriculum teaching content.
- Use semantic HTML and shared CSS only for the teaching page. JavaScript may support non-content utilities such as analytics, reporting, accessibility or PWA registration, but removing JavaScript must not remove the teaching content.
- Keep long pages compact with native `<details>` / `<summary>` sections. The learning goal / key concept section may be open by default; supporting sections should normally be collapsed.
- Preserve correct authored content. Before replacing or shortening a topic page, compare Git history and recover useful previous content. Do not silently overwrite a strong topic guide with a generic template.
- Stay inside the curriculum code's year-level boundary. Do not add next-year formalism as core content.
- Topic Guide, teacher presentation, worksheet, Practice and Test links must remain aligned to the same curriculum code.
- Topic pages must remain indexable, accessible and readable without a client-side curriculum renderer.
- Every migrated topic page must link to a fixed Teacher Slides viewer route for the same curriculum code. Do not expose a public `.pptx` or direct-download teacher-slide link.

### Non-negotiable teacher-presentation rules

- Teacher presentations are fixed authored assets, not browser-assembled curriculum decks.
- A clean, pre-generated 16:9 PPTX may be used as the build/master source, but the PPTX itself must not be publicly linked or exposed as the teacher-facing resource.
- Public delivery is a simple page-by-page slide viewer using pre-rendered fixed slide images/pages generated from the approved presentation. The viewer may use minimal JavaScript only for Previous/Next, slide number, keyboard navigation, fullscreen and copy deterrence; JavaScript must not assemble or alter curriculum content.
- No public Download PPTX or Download PDF control is permitted for Teacher Slides. Do not link directly to the source PPTX/PDF from topic pages or the viewer.
- The public viewer must make casual copying difficult: disable context-menu/right-click over slide content, text/image selection, image dragging and browser print output; intercept common Copy/Save/Print/View Source shortcuts while the viewer has focus or is fullscreen. Do not claim this is DRM or screenshot-proof.
- Every rendered slide must include visible SkillrHub branding and a persistent footer in the form: `CURRICULUM_CODE • SkillrHub • skillrhub.com`.
- Every rendered slide must include a subtle repeated `SkillrHub • skillrhub.com` watermark that does not interfere with teaching content.
- Branding, watermark and footer are baked into the fixed slide artwork before publication, not injected by website CSS or JavaScript.
- No slide may ship with clipped text, overlapping text/images, cropped diagrams, unreadable labels, footer collisions or content outside the 16:9 safe area.
- Images and diagrams must fit controlled bounding boxes and preserve aspect ratio.
- The source presentation must be rendered to PDF/images for visual QA before publication. A presentation fails release if any overlap, clipping, broken glyph, missing branding, missing watermark or missing footer is visible.
- Curriculum code, concept, examples and terminology must match the topic guide.

### Protected interactive areas

Do not convert Practice, Test, Daily Drills, Dashboard, search or PWA behavior to static content as part of this migration. Their JavaScript may remain. Only update their links when required to point to the new static topic page or fixed teacher presentation viewer.

### Architecture change control

Static Curriculum Architecture v2 is now locked. Cosmetic, accessibility, factual-correction, broken-link and overlap fixes are allowed. A future structural change requires a later explicit user confirmation containing the exact words:

`Unlock Static Curriculum Architecture v2`

Do not weaken or bypass these rules in bulk-generation scripts, validators or one-off topic rebuilds.


## Mandatory topic-page parity and completion gate — 11 October 2026

Owner instruction: because SkillrHub has many codes, a topic-page update must be correct by default and must not rely on the owner visiting each page to find mismatches.

Before declaring any topic-page change complete:
1. Select the approved Year 1 Maths topic-page reference and write the intended retained-section list for that task.
2. Inspect the final source section inventory (headings, `details` summaries, CTAs and navigation). Compare it directly against the retained list.
3. Remove every legacy, duplicate or competing block outside the approved pattern—not merely identify it. This includes legacy resource facts/option selectors, duplicated actions, research/checking/process disclosures, repeated curriculum metadata, feedback/promotional panels and obsolete equivalent/mapping blocks unless the owner explicitly asks to retain one.
4. Verify the topic heading, short introduction and learning actions appear before the optional video, followed by the detailed lesson, one clear matching-product CTA, concise teaching focuses/worked examples, and the required resource path. Verify there are no duplicate CTAs or old headings left.
5. Record the comparison and pass/fail result in the update handoff. A page with any unexplained extra legacy block is **NOT COMPLETE** and must not be described as matching the Year 1 style.

Apply this automatically to every future topic-page creation, refresh and revision. Do not treat a copied hero, shared CSS class or partial layout conversion as style parity.
