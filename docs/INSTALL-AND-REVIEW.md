# Install and review PausePoint

## Offline startup

1. Extract the full release ZIP into a writable folder. Do not open the launcher directly inside the archive.
2. On Windows, install [Python 3](https://www.python.org/downloads/) if there is no Python 3.10+ available. Double-click `Start-PausePoint.cmd`; the console prints the local address and opens it after binding successfully. Keep the console open while viewing the simulator.
3. On Linux/macOS, open a terminal in the extracted folder and run `python3 -m backend.server --open-browser`. For a port conflict, run `python3 -m backend.server --port 8766 --open-browser`; in Windows PowerShell use `py -3 -m backend.server --port 8766 --open-browser`.
4. Click **Run comparison demo**. Step 4/9 is the refusal. Back up to step 3/9 to see the common recorded lane-occupancy marker, then play the rest of the trace.
5. To exit, return to the console and press Ctrl+C. No server is exposed publicly. The application does not require packages, login or network for the deterministic demonstration.

The first run creates `.local/pausepoint.sqlite3`. Version-0 preview databases are upgraded in place without removing records. If reviewing an old project, stop the app and make a backup copy first. Preserve the SQLite database and logs before deleting or moving anything; the application preserves legacy replay records, but cannot reconstruct their missing world geometry. Different versions can be reviewed side by side by using a separate folder and database.

## Optional local model

Do not download anything just to judge the deterministic demonstration. If a local Ollama model is already installed, the app checks `127.0.0.1:11434` and accepts a simple, local GGUF model tag. Set `$env:PAUSEPOINT_OLLAMA_MODEL = 'qwen2.5-coder:1.5b'` in PowerShell before running the launcher if overriding the default. The separate llama.cpp adapter is selected with `PAUSEPOINT_PROVIDER=llama` and expects the loopback endpoint and alias documented in the README. No keys, automatic model downloads, cloud fallback or paid services are required. Review the selected runtime's own security settings before use.

## One Windows acceptance session

- Start the extracted package with a fresh local database and a current installed browser. Confirm the Windows launcher opens the right local app tab on a free port and handles a port conflict. Stop it cleanly from the console.
- Check **3D REPLAY / LANE MODEL**, click through the refusal and occupancy steps, play/pause and scrub. Check that there is no distracting stutter during normal laptop use and that browser zoom and keyboard controls work.
- Run the paired case and one intervention case. Confirm the two policies see identical fixed hazards and the proposal is still recorded when it is replaced by STOP.
- Download JSON and CSV, reopen the saved run, and verify it survives a restart. On a separate copy, open a legacy review database and check it did not lose rows.
- Check SVG fallback if 3D is unavailable. Do not lower browser protections or install drivers for the test without permission.
- If a local Ollama model is already authorized and installed, optionally test it through the app. Record the provider, tag, result, latency and whether fallback was used.
- Watch the new 4K video on the laptop to approve subjective voice pacing, captions and readability. Clear the event's current-student eligibility before any submission.

Nothing in this package is an instruction to publish, upload or submit automatically.
