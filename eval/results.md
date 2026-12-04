# Benchmark results (25 cases, Groq openai/gpt-oss-120b, temperature 0)

| mode | cases | accuracy % | avg seconds | avg tool calls | avg AI calls | escalated % | crashes |
|---|---|---|---|---|---|---|---|
| single | 25 | 36 | 22.7 | 6.6 | 2.9 | 44 | 0 |
| sequential | 25 | 40 | 33.3 | 6.1 | 2.7 | 48 | 0 |
| parallel | 25 | 24 | 122.8 | 7.6 | 1.8 | 88 | 0 |
| hybrid | 25 | 28 | 214.3 | 5.8 | 1.8 | 100 | 0 |

Parallel and hybrid ran after the free Groq daily token limit (200,000/day) was used up, so most of their AI calls failed and the cases were escalated. See `docs/report_system.md` section 8.
`eval/results.csv` holds the per-case rows of the last run (hybrid).
