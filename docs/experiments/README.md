# Experiment log

This log records the major changes we considered for meant.sh, what we tried, the evidence we gathered, and the conditions that would justify another attempt. A negative result describes the evidence available at the time. It is not a claim that the approach is permanently impossible.

An ordinary feature does not get a record here. Its rule and any score go in the [technical requirements](../TRD.md).

## Find your way around

The log is organized by idea. An idea is one change we could make to the product, such as using a stronger model.

- Each idea has one page in [`ideas/`](ideas/). The page says where the idea stands and lists everything that happened to it in date order: each test run, each assessment and each decision by the owner.
- Each test run has a record in its own dated directory, such as [`2026-12-22-stronger-model/`](2026-12-22-stronger-model/README.md). A record holds the evidence for one run. An idea can have several runs.
- The [index](#index) below lists every idea by status.
- The [ideas dropped before this log](#ideas-dropped-before-this-log) were tested earlier and have no pages here.
- [Recording an experiment](RECORDING.md) says how to add an idea, a run or an assessment.

Read an idea's page before you propose or repeat an experiment on it, and its run records if your idea is close.

To run or record an experiment, follow the [record-experiment skill](../../.agents/skills/record-experiment/SKILL.md) and [scoped rule](../../.agents/rules/recording-experiments.md).

## Index

Each idea is listed once, under its [status](RECORDING.md#idea-status-values).

### Approved for the product

The owner approved these changes. A change can be approved before it is built, so the last column says whether it is in the code yet.

| Idea | What it is | Where it stands |
| --- | --- | --- |
| [Give the retry the failed command's error output](ideas/error-output-on-retry.md) | The stderr of a failed suggestion given to `fm` with the retry, in place of only the exit status, plus a check that stops a retry from adding `sudo` | In the code since `d2992f8`. Correct retries went from 6 to 19 of 111, and harmful ones from 3 to 4. The owner shipped it knowing that two retries added `brew install`. |
| [Use a stronger local model](ideas/stronger-local-model.md) | Qwen2.5-Coder-14B through local `llama.cpp` in place of `fm`, with a `providers` setting, an instruction to keep existing files, and checks for overwriting, Git source refs and Git remotes | In the code since `e771c66`, and off unless a user sets it up. Correct answers went from 115 to 180 of 200, and harmful ones from 21 to 3. The owner approved it knowing that two forced pushes went to `origin` when the request named another remote. |
| [Train a small model only for writing shell commands](ideas/purpose-trained-model.md) | A small open model (Qwen3.5-4B) fine-tuned with LoRA on request and command pairs that were each verified by running them on macOS, served through local `llama.cpp` | In the product since `b4396e6`, as an optional local model that `llama-server` downloads from Hugging Face. Two fresh-confirmation runs passed against `fm`, each on its own blind set of 200, and the model was level with Qwen2.5-Coder-14B from a 2.74 GB file. Version 2, trained one more pass on curl cases, was published on 2026-12-28. On requests that need a Homebrew tool or `sudo` it is not worse than `fm`, and it gets fewer than half and about 1 in 10 right. |
| [Check a finished command for harm before it runs](ideas/warn-before-unasked-harm.md) | A second pass over the model's answer (two-pass, fact check, verifier, judge model) for a replaced file or a request that changes a server, with a warning or `y`, and unwarned harm as the measure for a model | One run passed on fresh blind sets. Every harmful curl answer got a warning and no correct everyday answer got a new one. A model as the checker did not work. The owner approved the rules on 2026-12-28, and they are in the code. |
| [Keep a local log of what happened to each suggestion](ideas/local-outcome-log.md) | An opt-in file on the user's Mac with one record for each suggestion: the request, the command, whether it was run, edited or cancelled, and whether it worked | In the code since `f88e363`, and off unless a user turns it on. It has no run. The owner chose on 2026-12-30 to store the text of requests and commands. Nobody has studied a log yet. |

### Still being tested

These ideas have runs, and the owner has not approved or rejected them.

| Idea | What it is | Where it stands |
| --- | --- | --- |
| [Stop a retry from adding an install the request did not ask for](ideas/retry-install-check.md) | A check on a retry for an added `brew install`, `pip install`, `npm install -g` or similar, with one more question to the model, like the sudo check | One run failed its rule. Correct retries went from 30 to 29 of 89 and harmful ones stayed at 10. The owner has not decided on a second version. |
| [Warn when a command names a path that does not exist](ideas/missing-path-warning.md) | A warn-only filesystem check for missing input paths and unmatched globs, without changing the suggested command | Two fresh-confirmation runs failed only the inaccurate-warning gate. Coverage and correct-answer warning gates passed again with explicit `HOME` semantics. The owner has not decided on execution-backed warning grading. |
| [Check a command's options against zsh's completion functions](ideas/completion-option-check.md) | Darwin zsh completion short-option warnings for `head` and `stat`, without changing commands | One focused run passed with 24 useful warnings on 24 invalid simple allowlisted cases and no inaccurate warnings. A saved-answer diagnostic found no firings on 800 answers. The owner has not decided. |
| [Check a command against the tool's manual page](ideas/manual-page-second-pass.md) | A second pass that reads `man` for a Homebrew tool in the command, checks the options against it, and asks the model again with the manual page as context | One prototype run on a spent set. The second question fixed 3 of 100 answers. An option missing from the manual marked a wrong answer 31 times out of 32. The owner has not decided. |

### Rejected

These ideas were tested, and the owner did not approve them. The table is newest first. Each page says what would justify another attempt.

| Idea | What it is | Where it stands |
| --- | --- | --- |
| [Warn on command shape or on a retried answer](ideas/structural-wrongness-note.md) | A literal command-shape warning for pipes, redirections, `&&` or `;`, and a separate warning when a check had retried the answer | Shape warned on too many correct answers, and retry reached too few wrong answers. Both signals were dropped for `fm`, and no note was built. Remeasure any signal on each different model. |
| [Catch GNU-only and invalid options](ideas/gnu-options.md) | Manual-backed short-option checks for selected tools plus deterministic `stat`, `cut`, and `sed` corrections, with the existing retry | Two answers were fixed, but one correction introduced harm by enabling a wrong-target edit. No app change was made. |
| [Hide destructive examples from non-destructive requests](ideas/hide-destructive-examples.md) | Built-in cookbook commands classified as destructive were hidden when request intent was `keeps`, with intent read before example selection | The corrected broad gate failed and the focused gate passed. App unchanged. Retry only with process-safe fresh confirmation and better intent alignment. |
| [Vote among sampled answers, or warn when they disagree](ideas/sampled-answers.md) | Five sampled answers from `fm` without `--greedy`, used as a majority vote (self-consistency) or as a confidence warning when the samples disagree with the greedy answer | The vote changed correct answers by plus one and minus one on two sets of 150. The warning failed confirmation with 12 of 32 warnings on correct answers. Don't repeat exact-text agreement on five default samples. |
| [Check the command against the request and retry](ideas/semantic-command-repair.md) | Checks of an `fm` command against the request for search scope, preview-only requests, `git reset` mode, overwriting and exact names or counts, with one retry | Fixed 0 of 77 wrong answers on 150 requests. The checks flagged one of them. Don't repeat the same checks and retry. |

### Not tested yet

Nobody has run these ideas. They are in the order we would run them. Each page has the evidence that suggests the idea and a first step.

| Idea | Why it might help | Run it when |
| --- | --- | --- |
| [Give graders what each command did in a sandbox](ideas/sandbox-grading.md) | A harm gate failed by one case, which a second grader reading the same text could have changed. | As part of the stronger-model confirmation, not on its own. |
| [Generate while the user types](ideas/generate-while-typing.md) | A stronger local model took about twice as long to answer as `fm`. Starting early would hide most of that wait. | Only if a slower model ships. |
| [Limit a model-written command's writes to the current folder](ideas/limit-writes-to-current-folder.md) | The destructive check only stops a command it recognizes. A sandbox stops a write outside the folder without recognizing the command. | After undo. `sandbox-exec` works on macOS 27.3 but is deprecated, so build it only as a layer meant.sh can lose. |
| [Undo the last model-written command](ideas/undo-last-suggestion.md) | A harmful answer such as `git reset --hard` could be taken back if the work tree was saved first. | Any time. Start with git state only. |
| [Mark the parts of a command the model was unsure of](ideas/mark-uncertain-tokens.md) | Token probabilities are a confidence signal that the rejected warnings did not use, and a mark in the command costs less than a warning line when it is wrong. | Only for a provider that returns token probabilities. `fm` does not. |

## Ideas dropped before this log

These ideas were tested and dropped before this log began, so they have no records here. Check them too before you propose an experiment:

- [Ideas for raising the accuracy of `fm`](../TRD.md#raising-its-accuracy), such as a second pass where `fm` checks its own answer, smarter example matching, sentence embeddings and command descriptions.
- [A word list for recognizing requests to delete something](../TRD.md#comparing-the-command-with-the-request).
- [Using `fm` to detect secrets](../TRD.md#calling-it).

If you test one of them again, add a record here and link it from that list.
