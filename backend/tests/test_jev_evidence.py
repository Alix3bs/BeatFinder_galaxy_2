from pathlib import Path
import json
import tempfile
import unittest
from unittest.mock import patch

from models.audio.jev_evidence import INSTRUMENTS, instrument_evidence


class InstrumentEvidenceTests(unittest.TestCase):
    def test_disabled_does_not_require_audio_or_model(self) -> None:
        with patch("models.audio.jev_evidence.subprocess.run", side_effect=AssertionError("unexpected process")):
            self.assertIsNone(instrument_evidence(Path("missing.wav")))

    def test_opt_in_requires_explicit_local_checkpoint(self) -> None:
        with self.assertRaisesRegex(ValueError, "checkpoint"):
            instrument_evidence(Path("missing.wav"), enabled=True)

    def test_enabled_returns_the_choice_distribution(self) -> None:
        answer = {"type": "choice", "choice": "guitar", "probabilities": {
            label: float(label == "guitar") for label in INSTRUMENTS
        }}
        def emit_response(command, **kwargs):
            output = Path(command[command.index("--output") + 1])
            output.write_text(json.dumps({"model": "qwen-audio-jev", "answers": {"instrument": answer}}))

        with tempfile.TemporaryDirectory() as temp, patch(
            "models.audio.jev_evidence.subprocess.run", side_effect=emit_response
        ) as run:
            checkpoint = Path(temp)
            clip = checkpoint / "clip with spaces.wav"
            clip.touch()
            result = instrument_evidence(clip, enabled=True, checkpoint=checkpoint, jev_cli="isolated-jev")
            command = run.call_args.args[0]
            self.assertEqual(command[0], "isolated-jev")
            self.assertEqual(command[command.index("--audio") + 1], str(clip.resolve()))
            self.assertEqual(command[command.index("--gpus") + 1], "0")
            self.assertEqual(command[command.index("--question-id") + 1], "instrument")
            self.assertEqual(json.loads(command[command.index("--criteria") + 1]), list(INSTRUMENTS))
        self.assertEqual(result, answer)
