# Code-change task briefs

Give the worker enough information to find the right code, distinguish adjacent behavior and verify completion. A single sentence can be enough. Use the points below as needed, in any format.

- State the intended change, what must stay unchanged and how to observe success. Preserve the user's wording where it defines scope or a trade-off. Distinguish confirmed decisions from suggestions.
- Keep the exact name of the relevant module, setting, error or issue across handoffs. Add a stable source path or evidence link when it saves investigation. Cite a method or line only when the distinction matters. Leave the implementation to the worker.
- Include findings the worker would otherwise have to rediscover. Point to the authoritative vocabulary or spec when terms matter. Prefer repository-relative paths and durable revisions over temporary worktree paths.
- Identify shared edits, dependencies and delivery permissions when relevant. For parallel work, identify the parent's changes and refresh the base before editing. Follow project checks before pushing.
- When the work touches machine configuration or credentials, tell the worker to print only the fields it needs. Workers have leaked live tokens by printing a whole config file. Name any approved credential helper so the worker can still connect.
- For batches, apply item-specific stop conditions to that item and report skipped items. State any batch-wide stop conditions. For document corrections, preserve unrelated wording.

Ask for the result, verification and unresolved issues. Surface additional decisions that affect scope, compatibility or the next worker. A follow-up can reference the same task and give only the changed requirement and its effect on acceptance.

## Example

> In `reports/export`, fix `CSV_EMPTY_RESULT` for a filtered report with no matches. The agreed output is a header-only CSV. Keep the JSON response unchanged. Verify both formats against the same empty filter and check a populated export.
