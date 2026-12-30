# AI usage

OpenAI Codex assisted with the PDF requirements, source checks, Python implementations, generated policy, independent-formula fixtures, browser transcription of official calculator results, corruption experiments, tests, reports and local demo. The generated JSON policy was compared with the explicit table and checked against regression cases. It still needs the candidate’s own review. The audit file records actual Gemini response coverage. Tests using mocked transport contribute no measured model results.

## A concrete mistake

The first injector assigned Loud Music/Party to complaints outside Noise - Residential. That descriptor was already present on some street and commercial noise records. A regression test compared the labeled positions against actual changes and failed at rows 31 and 94 of the seeded demo batch. The fix selects a different descriptor for noise complaints and checks the changed positions on every benchmark batch. Complaint recall changed from 66.8% to 88.0% on the same sample with the original forward lookup. The current hybrid uses a reverse lookup. The broader substitutions in RESULTS_B.md show why fixed examples overstate performance. The original score understated performance because it counted unchanged records as misses.

The PII expression also missed capitalized Caller. A field-level inspection prompted case-insensitive matching for the label while keeping name capitalization constraints. Synthetic examples are easier than arbitrary prose. Broader testing is still needed.
