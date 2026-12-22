# Design

## Problem

Ten friends try to settle a New Year trip on WhatsApp. Budgets, dates and vetoes
are all in the chat, spread over hundreds of Hinglish messages, and people change
their minds. Nobody can say what has been agreed or who still has to answer.

## Why it needs a system

A single "summarise this chat" prompt gives a fluent answer that cannot be
checked. It may give one person's budget to another, miss a change of mind, or
treat silence as a yes. Someone then books on it.

## Flow

```mermaid
flowchart LR
  A[WhatsApp export or copied messages] --> B[Parser]
  T[Telegram group] --> C
  B --> C[Hide names and phones]
  C --> D[Extractor: rules, Gemini, Claude or GPT]
  D --> E{Verifier}
  E -- rejected, once --> D
  E -- accepted --> F[Ledger: latest word wins]
  F --> G[Planner: dates, budget, vetoes]
  G --> H[Proposal, open questions, draft message]
```

Only the extractor uses a model. Everything after it is ordinary, tested code.

## Decisions

| Decision | Alternative | Why | Cost |
|---|---|---|---|
| Model extracts claims, code plans | Model writes the plan | Same chat gives the same plan, and each step can be tested | More code, fixed claim types |
| Every claim carries a message id and an exact quote | Trust the model | Made-up facts can be caught by a string check | A correct but paraphrased claim is lost |
| One repair round | Loop until clean | Bounded cost and time | Some claims stay rejected |
| Latest message wins, history kept | Ask the model for the final view | Changes of mind are visible | Sarcasm posted last can win |
| Second-hand claims never beat a person's own words | Treat all alike | "Dev can do 20k" is not Dev agreeing | Needs a follow-up question |
| User brings a key, held in the tab | A key in `.env` or on a server | Nobody pays for others, and there is no stored key to leak | Paste it again after a refresh |
| Ask the provider which models a key has | A fixed list | A list in code goes out of date | One more call |
| WhatsApp by export or hand copy | An agent that reads WhatsApp Web | WhatsApp treats scraping as a breach of its terms and may ban the account. The agent would also see every chat | A manual step |
| Telegram for live groups | WhatsApp's official Groups API | That API needs an Official Business Account and does not take in existing groups | The group has to use Telegram |
| Bot answers only to a command | Post updates by itself | Less noise, and nobody is surprised | Someone has to ask |
| Bot keeps messages in memory for 14 days | A database | A restart or a leak loses little | A restart forgets the chat |
| Ask for the group size | Trust the export | An export can miss silent members, and silence is not agreement | One more thing to type |
| Look back 60 days | Read everything | Old trips would mix with this one | A decision made earlier is missed unless changed |
| No database | Save chats | The safest private chat is one we never stored | No history between runs |

## Privacy

Members become P1, P2 and so on before a model call, and phone numbers and emails
are masked. Nicknames that match no part of a member's name are **not** caught. The page holds
a chat in memory for one request. The Telegram bot holds allowed groups in memory for 14 days.

## At larger scale

- Long chats: chunks run one by one today; run them in parallel with a rate limit.
- Repeat runs: process only messages after the last id and merge into a stored ledger.
- Many groups: queue the extraction, keep the planner in-process.
- Quality: sample rejected claims for human review and add them to the evals.
