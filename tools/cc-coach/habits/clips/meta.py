# Habit names and the comparison method text carried as cc_comparison.
NAMES = {
 'Y1': 'One-column-off placements that leave a hole (6+ row stack)',
 'Y2': 'Skipping an available line clear at 12-15 rows (4-7 garbage rows)',
 'Y3': 'Holding back a ready quad',
 'Y4': 'Sealing a hole when a clean placement exists',
 'Y5': 'Burying an open garbage hole',
 'Y6': 'Over-rotating the T into a TSS in a ready TSD slot',
 'P1': 'Hole placements on 6+ row stacks (one-column-off and otherwise)',
 'P2': 'Sealing a hole when a clean placement exists (garbage boards)',
 'P3': 'Follow-up line clear to keep a short combo (no B2B)',
 'P4': 'Adding to the tall half of a lopsided board (10-13 rows)',
 'P5': 'Skipping an available line clear at 12-15 rows (4-7 garbage rows)',
 'P6': 'Holding the current I away from a ready quad (10+ rows)',
}
# The comparison method, per habit. Every figure on the page comes from the detector's pooled and per-night
# data through placeholders, so this text carries only the method's own constants (thresholds, windows).
CC = {
 'Y1': "Cold Clear's pick is graded at every position with a stack of 6 or more rows; a second Cold Clear search with another seed gives a noise floor. Graded cost is the score loss against Cold Clear's pick at the same position; the counts above 600 are the costly ones.",
 'Y2': "Cold Clear's pick is graded at every position with a 12-15 row stack and 4-7 garbage rows; lines cleared per move and the chance of a clear are compared.",
 'Y3': "At every position with a ready quad, Cold Clear's pick says whether it quads; declines are split into misdrop-shaped and deliberate.",
 'Y4': "Cold Clear's pick is graded at every position where a clean placement exists; a second Cold Clear search with another seed gives a noise floor. Graded cost is the score loss against Cold Clear's pick at the same position; the counts above 600 are the costly ones.",
 'Y5': "At every position with an open garbage hole, Cold Clear's pick says whether it buries the hole; occurrences are split into misdrop-shaped and deliberate.",
 'Y6': "At every placement into a ready TSD slot, Cold Clear's pick says whether it turns the T sideways (TSS); a re-check over the first 15 nights read the rotate presses.",
 'P1': "Cold Clear's pick is graded at every position with a stack of 6 or more rows; a second Cold Clear search with another seed gives a noise floor. Graded cost is the score loss against Cold Clear's pick at the same position; the counts above 600 are the costly ones.",
 'P2': "Cold Clear's pick is graded at every garbage-board position where a clean placement exists, both for any seal and for the habit's own shape. Graded cost is the score loss against Cold Clear's pick at the same position; the counts above 600 are the costly ones.",
 'P3': "Right after a line clear with no B2B, Cold Clear's pick says whether it clears again; positions with no prior clear are the control. Graded cost is the score loss against Cold Clear's pick at the same position; the counts above 600 are the costly ones.",
 'P4': "On a lopsided board (10-13 rows), Cold Clear's pick says which half it places on. Graded cost is the score loss against Cold Clear's pick at the same position; the counts above 600 are the costly ones.",
 'P5': "Cold Clear's pick is graded at every position with a 12-15 row stack and 4-7 garbage rows, and in the 10-13 row band the re-checks recommend.",
 'P6': "At 10+ rows with a well ready 4+ deep, Cold Clear's pick says whether it takes the quad; quads within the next 3 pieces are counted.",
}
