# Add a workflow phase

Use a completed session, the author's corrections and accepted deliverables to define a reusable phase. Identify the target article-workflow installation or checkout, the phase name, its inputs, its outputs and any author decisions. Use existing phase references as examples.

### Step 1: Identify the Phase

First confirm which phase of the article optimization workflow overview the current session is crystallizing.

Record:

- Phase number and name
- Original goal
- Recommended input
- Recommended output
- Requirements the user added or revised during actual execution

### Step 2: Review the Current Session

Distill from the current session:

- How the user initially described the task
- Which files the agent actually read
- Which files the agent actually wrote
- What author decisions arose mid-process
- Which decisions were filled in through conversation
- Which workflow design choices the user corrected
- Why the final result was considered acceptable

Focus on finding reusable patterns, not on recording the article content itself.

### Step 3: Define the New Phase's Boundaries

Clarify for the new phase:

- Which phase problem it solves
- What problems it does not solve
- Whether it is allowed to edit the main text
- Whether it is allowed to generate intermediate documents
- Whether it must ask the author
- Which ambiguities, when encountered, require proactively asking the author; if no such points exist, do not force questions
- What file it ultimately writes
- Which goal-alignment questions the sub-agent should review after deliverable completion

For the article optimization workflow, defaults are:

- AI does diagnosis, organization, and execution
- The author makes judgments
- Unconfirmed author decisions that would affect progress are collected via dialog
- Ambiguities are proactively confirmed with the user, not advanced by guessing; but do not force questions for phases that are already clear
- Unless the user explicitly requests, do not write unresolved questions into the final deliverable
- The sub-agent only raises deliverable review opinions; the main agent decides which suggestions to adopt

### Step 4: Design Dialog Questions

If the phase involves author judgment that would affect the deliverable's direction, scope, facts, style, or downstream phase inputs, you must design `AskQuestion` questions.

If no such ambiguities exist, explicitly state: "This phase does not require mandatory author confirmation; the agent may execute directly and explain assumptions in the final response." Do not fabricate questions just to satisfy the template.

Dialog questions should:

- Collect the 3-8 most critical decisions at once
- Offer clear options per question, not requiring the author to write long prose
- Include an "Other / need to add more" escape option
- Derive from the real session, not from generic writing templates
- Cover all ambiguities that would affect the deliverable's direction, scope, facts, style, or downstream phase inputs
- Not re-ask information already provided by the brief, author decision files, or the user's current request
- Not ask about low-risk details that do not affect this phase's progress; such content can be recorded in intermediate notes or the final response

Example question types:

- Final direction
- Target audience
- Technical detail ratio
- Whether to acknowledge risks
- Evidence presentation style
- Which material enters the main text
- Which content is only a footnote, personal wrap-up, or source material

### Step 5: Write the phase

Write `references/<phase-name>.md` in the selected article-workflow directory. Use a short lowercase hyphenated name based on the task. Add a row to the phase table in `SKILL.md` with its number, link and purpose. Keep one manual entry point for the whole workflow.

Include the phase goal, required inputs, outputs, actions, author decisions, read-only review and verification. Keep article-specific conclusions out of general instructions.

### Step 6: Launch Sub-Agent Review of the New Phase

After writing the new phase, the main agent must launch a read-only sub-agent review. The sub-agent only raises review opinions, checking whether the new phase is reusable, aligned with the current workflow phase, and correctly preserves necessary author-decision confirmation rules and review steps.

Sub-agent review focus:

- Whether the new phase comes from a real session rather than being designed from scratch
- Whether there are clear inputs, outputs, and prohibitions
- Whether necessary author decisions are turned into dialog flows
- Whether it requires the agent to proactively confirm ambiguities that would affect progress, and does not force unnecessary questions
- Whether it explicitly prohibits writing critical uncertainties only into notes or waiting for the user to correct
- Whether it includes a sub-agent review step
- Whether it avoids hard-coding the current article's specific conclusions as general rules
- Whether it is consistent with the workflow table and reference structure

After the main agent receives the review:

- Judge for itself which opinions are valid
- Only adopt suggestions that improve the phase's reusability
- Do not introduce article-specific content due to review opinions
- If adopting, update the new phase
- If not adopting, briefly explain why in the final response

### Step 7: Verify

After completion, check:

- Whether the phase row points to its reference file
- Whether the table explains when to use the phase
- Whether there are clear inputs, outputs, and prohibitions
- Whether necessary author decisions are turned into dialog flows
- Whether it includes a sub-agent review step
- Whether it avoids hard-coding the current article's specific conclusions as general rules
- Whether the sub-agent review has been completed and the main agent has judged adoption
- Whether recently edited files have been read and lints checked

## Phase template

```markdown
# Phase N — <task>

## Trigger Scenarios

## Input and Output

## Core Principles

- When encountering ambiguities that would affect this phase's deliverable direction, scope, facts, style, or downstream phase inputs, proactively use a dialog to ask the user for confirmation; do not guess.
- If no such ambiguities exist, do not force questions for formality; execute directly and explain key assumptions in the final response.

## Workflow

### Step 1: Read Source Materials

### Step 2: Form Diagnosis

### Step 3: Collect Author Decisions via Dialog (if needed)

If ambiguities exist that would affect progress or deliverable quality, first compress them into a few multiple-choice questions and ask the user for confirmation; only write the final deliverable after confirmation. If no such ambiguities exist, skip this step.

### Step 4: Write Final Deliverable

### Step 5: Launch Sub-Agent for Review

After the deliverable is written, the main agent must launch a read-only sub-agent for goal-alignment review.

The sub-agent only raises review opinions, focusing on:

- Whether the deliverable aligns with this phase's goals
- Whether input, output, and prohibition rules are followed
- Whether author decisions confirmed via dialog are preserved (if any)
- Whether ambiguities that should be proactively confirmed with the user are missing, or unnecessary confirmations are forced
- Whether key materials, judgments, or evidence lines are missing

After the main agent receives the review:

- Judge for itself which opinions are valid
- Only adopt suggestions consistent with this phase's goals
- If adopting, update the deliverable
- If not adopting, briefly explain why in the final response

### Step 6: Verify

## Output Style

Use English unless the user specifies otherwise.

## Relationship to the Workflow
```
