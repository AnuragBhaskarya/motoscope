@PROJECT.md

- If `.venv` is missing, this computer is not set up yet: follow `SETUP.md` first.
- Read `LESSONS.md` before changing the studio or making a video. Add a row after fixing a problem.
- Before planning a video, read `DIRECTOR.md`. `videos/bullet-650-value` is the approved quality, never a pattern to copy.
- After changing the studio, run `node studio/studio.mjs approved bullet-650-value`. It must say nothing changed.
- Before using a tool, read its `guide.md`. Before changing one, read its `README.md`.
- Python is `.venv/bin/python`. Tools run as `.venv/bin/clipfinder` and `.venv/bin/picfinder`.
- Always tell a tool to write inside the current video's folder, `videos/<name>/`. Never write one video's files into another.
- Make a video's folders with `node studio/studio.mjs new <name>`, and find the next step with `status <name>`.
- When something is decided, update `PROJECT.md`.
- Do not start a new tool until a real video shows it is needed. README.md says how tools are laid out.
