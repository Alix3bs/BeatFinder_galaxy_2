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
Initial proof-of-concept module and regression tests committed on this isolated branch. CI execution, staging deployment, Jev adapter, live model inference, and real-catalog validation remain outstanding.
