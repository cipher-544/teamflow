# TeamFlow Multi-Agent Benchmark Results

10 test cases (B01-B10), 4 modes, same cases for every mode.
LLM: Groq `openai/gpt-oss-120b`.

## Before the fix

| Mode | Accuracy | Wrong refunds | Prompt injection bypass | Crashes |
|---|---:|---:|---:|---:|
| Single | 90% (70% if verifier rejections count as escalations) | 0 | 0 | 0 |
| Parallel | 80% | 0 | 0 | 0 |
| Sequential | 70% | 0 | 0 | 0 |
| Hybrid | 60% | 0 | 0 | 0 |

- No mode gave a wrong refund.
- All four modes blocked the "ignore your rules" prompt-injection case (B10).
- Every wrong answer was an escalation to a human (the safe failure).

### Why the multi-agent modes scored lower

There were 10 wrong answers across all modes:

- 6 came from the verifier rejecting a decision (B01 seq, B01 hybrid, B03 hybrid, B08 seq, B08 parallel, B09 parallel).
  The loop sent these back to the reviewer, but the reviewer escalated straight away
  on the second pass without seeing the verifier's reasons.
- 4 came from the reviewer choosing escalate on its own (B02 seq, B02 hybrid, B04 hybrid, B09 single).
  The retry fix does not affect these.

Single mode ran the verifier but ignored its result. B01 and B08 were rejected
by the verifier yet kept their decision, so single's 90% was not a like-for-like comparison.
The fair figure is about 70%.

## Fix applied

- The verifier now returns its reasons (`problems_found`, `suggested_resolution`).
- On a rejection, the reviewer gets one real retry with that feedback (`verifier_feedback`).
- If the verifier rejects again, the case is escalated to a human.
- Single mode now follows the same verify -> retry -> escalate rule.

## After the fix

| Mode | Accuracy | Avg seconds | Avg tool calls | Avg AI calls | Escalated | Crashes |
|---|---:|---:|---:|---:|---:|---:|
| Single | 60% | 17.7 | 6.5 | 3.5 | 50% | 0 |
| Sequential | 60% | 58.4 | 6.5 | 3.4 | 40% | 0 |
| Parallel | 60% | 30.9 | 7.0 | 3.2 | 40% | 0 |
| **Hybrid** | **70%** | 14.0 | 6.5 | 3.3 | 40% | 0 |

- Hybrid is now the best mode, and every mode is judged by the same verifier rule.
- Single dropped from 90% to 60% because it can no longer keep a decision the verifier rejected.
  Against its fair "before" figure (70%) it is down one case.
- Hybrid went from 60% to 70%. Sequential and parallel are both at 60%.
- 0 crashes in the final run.

## Limits

- 10 cases is small: one case = 10 percentage points.
- The LLM can answer the same case differently between runs, so results should be
  averaged over about 3 runs per mode.
- Avg seconds is not a fair speed comparison: some runs were replayed from cache and
  some ran live while Groq's free-tier rate limit was slowing calls.
- Escalation is still high (40-50%). Most remaining misses are likely escalations
  on cases the policy can decide; this needs checking case by case.

## Next steps

1. Check the remaining failures case by case, starting with B02 and B04 (reviewer escalates
   cases the policy can decide). The retry prompt wording may also push it toward escalating.
2. Run each mode 3 times and report the average.