# ARGUS video

Work only inside video/. Preserve the original source PDF, bilingual script, and all captured evidence. Never change application code, invent responses, or substitute UI mockups for recordings.

Edit src/config/timeline.json for narration and src/config/demo-edl.json for Demo shots. Preserve the screen recordings and use npm run conform after source trim changes. All frames are 30 fps and intervals are half-open. Keep the contiguous 9000-frame master and [5850,8550) demo. Studio and output share SlideScene. Use only frame-driven animation. Keep captions outside evidence and keep audio inside each scene.

Run npm run check after edits. Refresh media before preview. Inspect each changed shot and both demo boundaries. Render with npm run master, extract with npm run demo, then npm run verify. Do not label a cut with missing evidence as final. Generated media.json and ASSETS.md are overwritten by validation.
