# instep-recall

Retrieve relevant experience before processing a new task.

## Usage

```bash
python -m instep recall --task "write a formal competition proposal"
python -m instep recall --task "撰写正式比赛作品说明" --top-k 3
python -m instep recall --json --task "code review for auth module"
```

## Behavior

1. Normalize task description
2. Retrieve project-scoped active rules first (+4 score bonus)
3. Retrieve task-pattern matching rules (+4 for exact match)
4. Retrieve trigger/instruction overlap rules (weighted)
5. Exclude disabled, expired, conflicted, and exception-matched rules
6. Return at most configurable top-k
7. Show match reasons with scoring breakdown
8. Emit a prompt-ready `[InStep: relevant past learnings]` context block
9. Increment usage only when application is confirmed, not merely viewed

## Scoring

| Factor | Points |
|---|---|
| Project scope match | +4 |
| Exact task-pattern match | +4 |
| Trigger term overlap | +1/term (cap 4) |
| Instruction term overlap | +0.5/term (cap 3) |
| Recent success (7d) | +2 |
| Approved status | +2 |
| Contradiction present | -4 |

## Output Format

```
[InStep: relevant past learnings]
1. [active] start with friction (confidence: 0.85)
   - trigger: formal submission
   - instruction: Start with concrete workflow friction before solution
```
