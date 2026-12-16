# routing

On every prompt you send, this hook adds one line of context: open the reply
with the skill or agent picked and why, or "no skill, because ...". It reads
nothing from the prompt and calls nothing.

`scripts/install-hooks.py` copies `routing.py` and `routing.json` into
`~/.copilot/hooks/` on every run (unlike notify, there is no `--enable` switch).
To turn it off, delete `~/.copilot/hooks/routing.json`; the next install brings
it back. Restart Copilot CLI after installing.

Test: `python3 scripts/test_routing.py`.
