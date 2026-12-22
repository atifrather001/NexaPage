# Context ranking evaluation (0.2.5 development preview)

The packaged word-sequence statistics were trained from 6,000,356 Urdu
Wikipedia tokens. They contain 6,054 unigrams, 78,002 bigrams and 38,171 trigrams.
The training corpus is not included in the application.

The independent evaluation constructs ambiguous Roman input by replacing a
matching Urdu word in a Tatoeba Urdu sentence. The expected candidate is the
original Urdu word. Both preceding and following Urdu text are available to
the ranker; the baseline is the same engine's context-free lookup. The test
uses the ten ambiguity groups defined in scripts/evaluate_context.py.

| Metric | Result |
| --- | ---: |
| Constructed cases | 1,218 |
| Context-free first candidate correct | 549 / 1,218 (45.1%) |
| Context-aware first candidate correct | 1,129 / 1,218 (92.7%) |
| Cases marked safe for automatic conversion | 452 / 1,218 (37.1%) |
| Automatic candidates correct | 449 / 452 (99.3%) |

These are targeted, synthetic ambiguity tests, **not** full transliteration
accuracy, a realistic typing benchmark or a guarantee. Cases are imbalanced
and the surrounding text is already in Urdu; live typing typically has only
left context. The selected ambiguity groups are known to the developers.
Three automatic choices were incorrect. Unknown words, alternate spellings,
names, sentence grammar, and other real-world conditions need additional
validation. The algorithm abstains on uncertain choices and preserves
alternative candidates for the user.

Reproduce with the Tatoeba Urdu archive:
https://downloads.tatoeba.org/exports/per_language/urd/urd_sentences.tsv.bz2

Archive SHA-256:
`a3c527c10f3504e91f9d2da6ee4bb4c23af1f52334b296c4b45e83033daf2ef0`.

Run `python scripts/evaluate_context.py /path/to/urd_sentences.tsv.bz2`.
Tatoeba contributors, CC BY 2.0 France; the corpus is used only for independent
evaluation. It is not redistributed or used to train this model. See
nexapage/assets/language/NOTICE.md for attribution and license links.
