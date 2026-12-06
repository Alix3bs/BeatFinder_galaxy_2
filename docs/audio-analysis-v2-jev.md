# Audio analysis v2 and Jev evaluation

## Goal
Improve exact instrumental identification from short snippets and songs with vocals without disrupting the established BeatFinder v1 search API or SwiftUI app.

## Initial prototype
The experimental `models/audio/landmark_fingerprint.py` implements spectral landmark hashes and time-offset voting. It is deliberately separate from the legacy feature and signature pipeline. It is not yet indexed in Supabase, integrated into the retrieval service, or validated on real licensed music.

## Required engineering stages
1. Run unit tests and tune landmark extraction on a real authorized benchmark.
2. Introduce a versioned landmark index in local and Supabase storage and implement batch ingest.
3. Add retrieval of top landmark candidates with temporal alignment verification and normalized evidence scores.
4. Compare a baseline without source separation to optional instrumental-source separation. Benchmark against recordings containing vocals and compression.
5. Evaluate learned music embeddings for candidate retrieval. Do not assume a handcrafted feature vector or a general-purpose model has production-grade similarity.
6. Integrate Qwen-Audio-Jev behind an optional adapter for **bounded audio decisions**, such as choosing among explicit genre, instrument, or vocal-presence labels. Use output probabilities only as additional evidence. It must not override verified temporal audio alignment or assert an exact identification.
7. Evaluate Jev versus no-Jev on the same real and held-out labeled queries, recording top-1, top-5, false exact matches, abstention rate, latency, cost and calibration.
8. Expose versioned score breakdowns and retain the existing no-confident-match option.

## Ground rules
- Process only audio whose use is authorized.
- Keep YouTube discovery restricted to permitted metadata APIs and externally accessible source links.
- Preserve the iOS interface and backwards-compatible search contracts.
- Do not advertise a real-world accuracy percentage until measured on a representative labeled set.
- Keep model and API secrets in backend environment variables, never Git or the app.
- Gate any experimental capability behind a feature flag until regression tests pass.

## Status
Initial proof-of-concept module and regression tests committed on this isolated branch. The optional instrument-family adapter is available for local experiments. CI on the experimental branch, staging deployment and held-out catalog validation remain outstanding.

## Try instrument-family evidence locally

Run the experiment from the repository root on a local clip you have permission to analyze. The adapter starts one CPU inference worker per invocation. Without `--enable-jev`, it returns `{"instrument": null}` and starts no worker. With the flag, it returns the selected family and probabilities over the 11 fixed [instrument candidates](https://github.com/QwenAudio/Qwen-Audio-Jev/blob/4e36693ca22d642b117d4270db0e8a08ff11dae3/examples/tasks/instrument/demo.json). The landmark matcher supplies timing and track evidence independently.

Keep the Jev CLI in a separate environment. BeatFinder requires NumPy 2 or later, and the tested Jev runtime pins NumPy 1.26.4. The example uses Python 3.12 and requires FFmpeg on `PATH`. Review the original Tiny weights’ noncommercial terms before using this research setup. [SDK release](https://github.com/QwenAudio/Qwen-Audio-Jev/releases/tag/sdk-v0.1.0) · [Checkpoint license](https://huggingface.co/FunAudioLLM/Qwen-Audio-3.1-Jev-Tiny/blob/63057b786f90c0faf5a98ffaa285e05c9bb76a5d/LICENSE)

```bash
python3.12 -m venv .venv-jev
.venv-jev/bin/python -m pip install torch==2.10.0 torchaudio==2.10.0 \
  'qwen-audio-jev[hf] @ https://github.com/QwenAudio/Qwen-Audio-Jev/releases/download/sdk-v0.1.0/qwen_audio_jev-0.1.0-py3-none-any.whl#sha256=014557e01f2a8792cfe9c2310ecff6e02e27a4badbd31fb28800eb316ab081be'
checkpoint=$(.venv-jev/bin/python -c 'from huggingface_hub import snapshot_download; print(snapshot_download("FunAudioLLM/Qwen-Audio-3.1-Jev-Tiny", revision="63057b786f90c0faf5a98ffaa285e05c9bb76a5d"))')
python -m models.audio.jev_evidence clip.wav --enable-jev \
  --checkpoint "$checkpoint" --jev-cli .venv-jev/bin/qwen-audio-jev
```

In a CPU check on seconds 8–12 of Kevin MacLeod’s *Vibe Ace*, the two leading probabilities were keyboard 0.4337 and mallet 0.2441. The existing matcher located that excerpt 8.000 seconds into the 20-second reference with 4,785 landmark votes before and after running Jev. This single known-offset example checks the separation of instrument evidence and alignment. A retrieval benchmark still requires independent positive and negative queries. [Recording and attribution, CC BY 3.0](https://librosa.org/data/audio/Kevin_MacLeod_-_Vibe_Ace.txt)
