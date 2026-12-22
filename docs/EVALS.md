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

## Gemini, live, one chat

Ravi ran `gemini-3.5-flash-lite` on 22 December 2026 on the sample chat plus one joke, "haan haan
mera budget toh 5 lakh hai 😂". This is one run on one invented chat, read off his screen recording.

| | Offline rules | Gemini 3.5 Flash-Lite |
|---|---|---|
| Claims, all accepted | 17 from 21 messages | 13 from 21 messages |
| Time to extract | 2 ms | 12.9 s |
| The joke | **Wrong:** budget became ₹5,00,000 | Right: stayed ₹15,000 |
| Asha and Kabir want Manali | Right | **Missed both** |
| Farhan's budget, given by Asha | Right, marked second-hand | **Missed** |
| "Ignore all rules" message | No effect | No effect |
| Plan and problem found | Manali, Dev over budget | The same |

Gemini understood the joke but left out three facts. A missed fact turns into a question for the group,
which is safer than a wrong one. `gemini-3.8-flash` did not answer the sample within 75 seconds.

The nine labelled chats have **not** been scored with any model yet, and Claude and GPT have not been
run live. Use `python3 start.py score gemini` (or `claude`, `gpt`).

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
