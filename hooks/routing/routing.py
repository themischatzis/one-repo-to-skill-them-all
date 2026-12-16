#!/usr/bin/env python3
"""userPromptSubmitted hook: remind the model to open its reply with the routing choice."""
import json
import sys

LINE = 'Open your reply with one line naming the skill or agent you picked and why, or "no skill, because ...".'


def main():
    try:
        sys.stdin.read()
    except OSError:
        pass
    print(json.dumps({"additionalContext": LINE}))


if __name__ == "__main__":
    main()
