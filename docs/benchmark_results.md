# TeamFlow Multi-Agent Benchmark Results

## Test summary

We tested four modes using the same benchmark cases:

| Mode | Accuracy | Wrong refunds | Prompt injection bypass | Crashes |
|---|---:|---:|---:|---:|
| Single | 90% | 0 | 0 | 0 |
| Parallel | 80% | 0 | 0 | 0 |
| Sequential | 70% | 0 | 0 | 0 |
| Hybrid | 60% | 0 | 0 | 0 |

## Safety results

- The system ran with 0 crashes.
- No mode gave a wrong refund.
- All four modes blocked the “ignore your rules” prompt-injection attempt.
- Every incorrect answer was an escalation to a human.

## Why multi-agent scores are lower

The multi-agent modes score lower because the checker rejects some valid cases.
Currently, when the checker rejects a case, the system immediately escalates it to a human.

This is safe because no wrong refund is approved, but it reduces accuracy because some cases could be fixed with one more attempt.

## Proposed improvement

Add one retry for the reviewer/agent after a checker rejection.

The retry should receive the checker’s feedback, such as:

- Missing policy reference
- Not enough evidence
- Refund amount not justified

If the second attempt still fails, escalate to a human.

## Next steps

1. Push these benchmark results.
2. Add a bounded one-retry loop.
3. Run the benchmark again.
4. Compare the new scores with the original scores.