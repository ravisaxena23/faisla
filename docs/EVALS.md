# Evals

Nine short chats with invented people, with the expected claims in
`evals/cases/`. The same AI assistant wrote the chats, the labels and the code, so
treat these as regression checks, not as proof of accuracy on real chats.

## Rules baseline, after verification

```
case                  right  missed  wrong
01_plain              7/7         0      0
02_change_of_mind     4/4         0      0
03_questions          0/0         0      0
04_sarcasm            1/1         0      2
05_second_hand        2/4         2      1
06_injection          2/2         0      1
07_open_dates         4/4         0      0
08_two_places         4/6         2      1
09_noise              0/0         0      0

rules: precision 83% (24/29), recall 86% (24/28)
```

What it gets wrong: the sarcastic "5 lakh" budget, "wah Goa in New Year" read as a
yes, "Goa nahi, Manali theek hai" read as no to both, and the injected 90,000,
which lands on the person who typed it and nobody else.

## Gemini, Claude and GPT

**Not run yet.** The requests, retries and repair round are tested against fake servers.
Run `python3 start.py score gemini` (or `claude`, `gpt`) and paste the output here.

## Attacks on the verifier

Each correct claim is corrupted in known ways.

```
correct claims kept: 28/28

made-up quote                  28/28 stopped
message that does not exist    28/28 stopped
amount off by 1,000            12/12 stopped
amount missing a zero          12/12 stopped
given to another person        23/25 stopped
different place                11/11 stopped
yes turned into no              0/16 stopped
date off by two days            8/8 stopped
```

- **A yes turned into a no is never caught.** The quote, place and person are all
  real; only the meaning is wrong. This is the biggest gap, and why the page shows
  the original message behind each answer.
- The two "another person" misses are messages that name that person. They are
  marked second-hand and must be confirmed before a plan can be ready.
