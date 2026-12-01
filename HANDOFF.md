# Handoff: InvariantGym for the White Circle Halo Competition

Status as of 2 Dec 2026. Read this first, then `README.md`.

## Decision (locked)
- Project: **InvariantGym**. A small model writes Foundry invariant/property test suites for a Solidity contract. Reward = suite compiles and passes on the original, scored by the fraction of precompiled, deduplicated Gambit mutants it kills. Compile/test errors are fed back for repair (multi-turn).
- A11yLoop is dropped. A 13-model head-to-head under the real ft rubric picked InvariantGym 13/13 (confidence 72-94): A11yLoop had no code, unverified Inkling weight-sync, Chromium-in-sandbox rerun risk, and an easy `aria-hidden` reward hack.
- One `ft-*` track only (Gemma 4 26B-A4B or hf/Qwen, decided by a short bake-off). No opt-* track.

## Competition rules that bite
- Must use Halo 1.3.0 + whitehalo 1.3.0 image; `base_commit` from the `competition` branch of the private submission repo.
- Files <= 10 MB each, total change < 100 MB, no submodules, no symlinks, no secrets anywhere in history.
- Private repo stays private until the announcement. Cutoff: 10 Dec 2026 22:59 UTC.
- ft rubric: results 35, usefulness 20, data/eval 20, writeup 25.

## What exists
- Grader, Halo environment integration, CPU tests, one-GPU smoke (Qwen3-4B).
- Baseline Gemma 4 26B-A4B: suite passes 33%, first-try compile 19%, kill rate given pass 90%, mean reward 0.31.
- Procedural generator `invariantgym/gen/` (`python -m invariantgym.generate --list`): 14 families, each with a self-calibrating reference suite (no LLM).
  - Train (10): ring_queue, rate_limiter, sorted_set, min_heap, vesting_schedule, checkpoint_history, quota_ledger, bitset_flags, multiset_counter, versioned_kv.
  - Held-out (4, never train on these): escrow_fsm, tally_vote, interval_map, fixed_point.
  - Verified on unseen seeds 500:502: 28/28 kept, reference suites kill 73-100% of mutants.
- Generated targets in `targets/gen/`: `train/` 200 (10 families x seeds 0:20), `heldout/` 40 (4 families x seeds 0:10). All kept, 0 skipped.
- Teacher distillation:
  - `python -m invariantgym.eval_openai ... --save-messages` stores full multi-turn chats.
  - `python -m invariantgym.make_sft --runs 'data/teach/*.jsonl' --out data/sft --min-kill 0.8 --per-target 2` keeps passing episodes killing >= 80%, drops empty replies, and refuses any held-out family.
  - Teacher choice: `qwen/qwen3-coder` (open weights). Probe on 14 fresh targets: Qwen3-Coder 7/14 pass, Kimi K2.7 / DeepSeek V4 Pro / MiniMax M3 4/14, GLM 5.3 0/11. Reasoning models often spent all tokens thinking and returned empty answers.
  - First teacher run on the 200 train targets stopped after 65 episodes on a provider balance error (54% pass, 99% kill when passing). A full rerun (200 targets x 4 samples) was in progress when this handoff was written; its partial output is `data/teach/qwen3-coder_s4b.jsonl`.

## Next steps
1. Finish the teacher run, build `data/sft`, check family balance (the first partial run was dominated by bitset_flags).
2. Bake-off (short): SFT Gemma 4 26B-A4B vs Qwen on the same data, evaluate on `targets/gen/heldout` + the hand-curated targets. Pick the winner.
3. Short GRPO in Halo on the winner. Gate: if GRPO does not beat SFT on held-out by the gate date, submit the SFT model.
4. Usefulness upgrades (from the panel, no retraining needed):
   - Frame it as a local tool that writes tests that actually catch bugs, offline, no API.
   - Real-contract eval split: OpenZeppelin libs + mutants modeled on historical bug classes (missing access check, wrong rounding direction).
   - Report fewer repair turns vs the base model.
   - Demo (Lovable or HF Space): paste contract, get tests and a killed-mutant report.
   - White Circle policy that flags attempts to game the grader.
   - Keep general ability: ~10% general data in SFT, modest LoRA rank.
5. Fill `SUBMISSION.md` in the private submission repo, show it to the owner for a final OK before submitting.

## Compute
- No GPU credits are usable yet. Modal rejects every card on the only account ("card already on another Modal account"); credits can still be redeemed to the workspace, and support has been asked. Fallbacks: Nebius $150, Baseten $200, NVIDIA Brev $100, HF credits (pending).
