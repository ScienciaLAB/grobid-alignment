# Superseded: difflib-based similarity

These results use `difflib.SequenceMatcher` (Ratcliff–Obershelp). They are kept
for provenance only and are **not** the numbers reported in the paper.

`SequenceMatcher`'s `autojunk` heuristic disables matching for any character
occurring in more than 1% of a string longer than 200 characters, which collapses
the score on long documents: a real 36k-character extraction 98% identical to its
reference scores 0.045 under it, and 0.99 with the heuristic disabled.

Every similarity in the paper uses a deterministic Levenshtein implementation
(`rapidfuzz`) instead — see `../clipfix/` and `../grouped/`. The estimator was
replaced, not approximated, so these files are not comparable with the current
ones.
