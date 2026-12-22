# PausePoint 3D review

Launch with `Start-PausePoint.cmd` on Windows with Python installed, or `python3 -m backend.server` from the project root. Open the local address printed by the launcher and choose **Run comparison demo** to jump to the same refusal for both policies.

The 3D viewport is a rendering of the original replay data, not a new decision maker or a physical navigation simulation. In the refusal scene, compare the robot that continues toward the recipient against the robot that backs off. Scrub back one step to see the route obstruction. The written actions and independent rule findings remain the authoritative comparison record.

The local app requires no internet or account. WebGL renders the original procedural geometry; when WebGL cannot start, the accessible 2D lane remains available. Scene differences represent scripted signals, not inferred feelings or CCTV data. No motion is sent to hardware.

Editable dark and light brand lockups and exported PNGs are in `assets/branding`. The older demo video in the conversation predates this 3D UI. Use the 3D screenshots in `assets/screenshots/3d` for this revision.

## Verify

The normal test suite and browser checks still apply. To specifically verify real rendering and the 2D fallback, use a fresh local database, install Playwright and Pillow for testing, then run:

```sh
python tests/verify_3d.py --url http://127.0.0.1:8765 --screenshots assets/screenshots/3d
```

Set `CHROMIUM_BIN` only if supplying an explicit Chromium build. Model/runtime weights and browsers are not packaged.
