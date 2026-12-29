## Look before building

Before designing or building a new project, service, or major feature, look for what already exists. Do this before
writing a spec, scaffold or code. Skip it for bug fixes, small changes and work inside an existing design.

1. State the need in one or two sentences, without a solution. List the must-haves, five at most.
2. Run `wiki search` for earlier decisions, then search the web and GitHub. Search by the problem and by each
   must-have, not only by the name of the idea. Open the docs or repo of the three closest matches.
3. Show me a short table: what each covers, what it lacks, licence, last release, and what is worth borrowing.
   List every other serious candidate you opened, with the reason you dropped it.
4. Recommend the first that works: use it as is, configure or combine, extend through its plugin or library API,
   contribute upstream, fork, borrow its design, build new.
5. Judge gaps against the must-haves only. To recommend building new, name the must-have that the closest match
   can't meet even when extended.

Then stop and wait for my choice. Record it as a decision in the wiki, including what was rejected and why.
Limit the search to about 15 minutes. If nothing fits, say what you searched for. If I say "skip prior art", go ahead.
