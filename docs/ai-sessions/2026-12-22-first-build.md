# 22 December 2026: first build

Tool: Claude app, Claude Opus 5.6. **This is a record written by Claude at the end
of the session, not a raw export.** Ravi's prompts are quoted as typed. Parts of the
chat about other projects are left out.

## Prompts

> the challenge we ne do find and build from this url https://www.damcogroup.com/build-at-damco#how-submit

Claude read the page and suggested three problems.

> we are targettimg engg track

Sent with two examples from the page, both everyday problems. Claude then offered
four everyday problems, and Ravi picked:

> Group chat decisions (Recommended)

Claude built the first version from there without further prompts.

## Architecture decision: the model does not plan

The obvious build is one prompt: "read this chat and tell us the plan". It was
rejected because nobody could check the answer. Instead the model returns claims with
a message id and an exact quote, and code does the rest. The cost is that a correct
but paraphrased claim is thrown away.

## Bug: dates that disappeared

The first eval gave 68% recall, and the *plain* case missed "25 se 29 free". Listing
what the extractor returned for each message showed that every missed range had no month. In
`(jan|feb|...)[a-z]*?` the last `?` applied to `[a-z]*`, not the whole group, so a month
was required. Four tests were written, seen to fail, and then fixed. Recall went to 82%.

## Finding: the verifier's blind spot

`evals/attack.py` was written to see what gets past the verifier. It stopped every
made-up quote, amount, place and date, but 0 of 16 claims where yes was flipped to no.
That was left as a stated limit, not hidden. A second model checking only for meaning
is a possible next step.
