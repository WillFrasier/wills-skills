# Research behind the playbooks

This file records why the playbooks look the way they do. Read it when you're unsure whether a team will help, or when you're tempted to add agents or links between them. Each entry gives the finding and then the rule it supports.

## Task shape decides whether multi-agent helps

Kim et al. (Google Research and MIT, 2025), *Towards a Science of Scaling Agent Systems*, arXiv 2512.08296, tested 180 configurations across five architectures.

- **Parallel tasks.** Centralized coordination (an orchestrator with workers) improved performance by about 81%.
- **Sequential reasoning.** Every multi-agent variant performed worse than a single agent on sequential reasoning tasks.
- **Error amplification.** Independent agents with no checker amplified errors about 17×. Centralized coordination held it to about 4×. These figures are trace-level measures; the task-level ratios are smaller.

Rules supported: **Solo** for sequential work, rule 1 (sequential work goes to one agent), and rule 4 (keep a checkpoint).

## Orchestrator-worker works for broad, valuable tasks, at a cost

Anthropic (2025), *How we built our multi-agent research system*: https://www.anthropic.com/engineering/multi-agent-research-system

- **Performance.** A lead agent with parallel subagents beat a single agent by 90% on breadth-first research.
- **Cost.** Multi-agent runs used about 15× the tokens of a chat. Token spend explained most of the performance variance.
- **Effort judgment.** Agents misjudge how much effort a task needs, so the prompts embed scaling rules.
- **Delegation.** A good delegation gives the subagent an objective, an output format, tool guidance, and clear task boundaries.

Rules supported: the **Research** playbook, rule 6 (spend to match value), the size-based headcounts, and the seat spec and task message in `protocol.md`.

## Most failures are design failures

Cemri et al. (UC Berkeley, 2025), *Why Do Multi-Agent LLM Systems Fail?* (MAST), arXiv 2503.13657.

- **Failure modes.** The paper identifies 14 failure modes across 1,600+ traces.
- **Categories.** They fall into three groups: system design and specification, inter-agent misalignment, and task verification.
- **Gains.** Teams often gain little over a single agent.

Rules supported: precise briefs with acceptance criteria, a frozen `contracts.md`, the answer ladder, and verify gates in every playbook.

## Sparse communication beats dense

- **AgentPrune** (Zhang et al., ICLR 2025), arXiv 2410.02506. Pruning redundant agent-to-agent messages cut tokens by 28–73% at equal or better quality.
- **MacNet** (Qian et al., ICLR 2025). Performance did not rise steadily as the communication graph got denser.
- **GPTSwarm and G-Designer.** Both learn sparse, task-specific topologies.

Rules supported: the hub as the default topology, peer pairs only by name and for contracts, and rule 5 (keep links sparse).

## Parallel writers make conflicting implicit decisions

Cognition (2025), *Don't Build Multi-Agents*, a practitioner essay. Subagents working in parallel without shared context make incompatible assumptions. The essay recommends sharing full context, or staying single-threaded for tightly coupled work.

Rules supported: disjoint file ownership, a contract frozen before the build, and rule 3 (parallel writers need disjoint files and a frozen contract). Read-only fan-out stays free, because only one agent ever writes.

## Diversity needs independence

Sampling several independent attempts and then selecting or voting tends to beat a single attempt (Li et al., 2024, *More Agents Is All You Need*). Debate in rounds can improve reasoning (Du et al., 2023), but it converges toward consensus.

Rules supported: the **independent** topology for Investigation, Design exploration and Audit, and capped **rounds** for Decision.

## Gaps

No study found directly compares role-based software teams (PM, UX and developers) against a single strong agent on real repositories. The Feature squad is the least evidenced playbook, so prefer Solo or Builder + critic when a task could go either way. When you see results, write the lessons back into this file.
