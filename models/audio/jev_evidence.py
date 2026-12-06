"""Optional instrument-family evidence for offline BeatFinder experiments."""
from __future__ import annotations

import argparse
import json
import subprocess
import tempfile
from pathlib import Path


# Keep the question ID, wording and label order from Jev's public instrument task.
INSTRUMENTS = (
    "bass", "brass", "flute", "guitar", "keyboard", "mallet",
    "organ", "reed", "string", "synth_lead", "vocal",
)


def instrument_evidence(
    audio: Path, *, enabled: bool = False, checkpoint: Path | None = None,
    jev_cli: str = "qwen-audio-jev",
) -> dict | None:
    """Return the selected family and its full Choice distribution when enabled."""
    if not enabled:
        return None
    if checkpoint is None or not checkpoint.is_dir():
        raise ValueError("Choose a local Jev-Tiny checkpoint directory")
    clip = audio.resolve(strict=True)

    with tempfile.TemporaryDirectory(prefix="beatfinder-jev-") as tmp:
        output = Path(tmp) / "answer.json"
        subprocess.run(
            [jev_cli, "--checkpoint", str(checkpoint.resolve()), "--variant", "tiny",
             "--gpus", "0", "--task", "choice", "--question-id", "instrument",
             "--question", "Identify the instrument family in audio_0.",
             "--criteria", json.dumps(INSTRUMENTS), "--audio", str(clip), "--output", str(output)],
            check=True, stdout=subprocess.DEVNULL,
        )
        answer = json.loads(output.read_text(encoding="utf-8"))
    return answer["answers"]["instrument"]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("audio", type=Path, help="Path to an authorized audio clip")
    parser.add_argument("--enable-jev", action="store_true", help="Run the optional Jev-Tiny CPU worker")
    parser.add_argument("--checkpoint", type=Path, help="Local Tiny checkpoint directory")
    parser.add_argument("--jev-cli", default="qwen-audio-jev", help="Executable from the separate Jev environment")
    args = parser.parse_args()
    result = instrument_evidence(args.audio, enabled=args.enable_jev, checkpoint=args.checkpoint, jev_cli=args.jev_cli)
    print(json.dumps({"instrument": result}, allow_nan=False))


if __name__ == "__main__":
    main()
