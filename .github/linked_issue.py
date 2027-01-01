#!/usr/bin/env python3
"""Fails a pull request whose description doesn't link an issue. Run by CI; standard library only.

Every repo has the same copy, so change it in the template it came from. What differs between repos goes in the
workflow that runs it: --exempt-branch and --exempt-title.
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

API = os.environ.get("GITHUB_API_URL", "https://api.github.com")
# GitHub ignores a link inside a comment or code, so this does too.
IGNORED = re.compile(r"<!--.*?(?:-->|\Z)|^ {0,3}(```|~~~).*?(?:^ {0,3}\1|\Z)|`[^`\n]*`", re.S | re.M)
LINK = re.compile(r"\b(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?|part of):?\s+\[?"
                  r"(?:https://github\.com/(?P<url_repo>[\w.-]+/[\w.-]+)/issues/|(?P<repo>[\w.-]+/[\w.-]+)?#)"
                  r"(?P<number>\d+)\b", re.I)
INSIDERS = {"OWNER", "MEMBER", "COLLABORATOR"}
HELP = ("Add `Closes #123` to the pull request's description, or `Part of #123` if more is left to do. "
        "Then re-run this job. It needs no new commit.")


class NoAnswer(Exception):
    pass


def get(path):
    """GitHub's answer, or None if there's nothing at that path."""
    request = urllib.request.Request(f"{API}/{path}", headers={
        "Accept": "application/vnd.github+json", "Authorization": f"Bearer {os.environ.get('GITHUB_TOKEN', '')}"})
    for wait in (2, 5, None):
        try:
            with urllib.request.urlopen(request, timeout=10) as answer:
                return json.load(answer)
        except urllib.error.HTTPError as error:
            if error.code in (404, 410):
                return None
            problem = f"HTTP {error.code}"
        except (OSError, ValueError) as error:
            problem = type(error).__name__
        if wait:
            time.sleep(wait)
    raise NoAnswer(problem)


def links(text):
    """(repo or None, number) for every linked issue."""
    return [(m["url_repo"] or m["repo"], int(m["number"])) for m in LINK.finditer(IGNORED.sub(" ", text or ""))]


def exemption(pull, branches, titles):
    if pull["user"]["type"] == "Bot":
        return "opened by a bot"
    if pull["author_association"] not in INSIDERS:
        return "opened by an outside contributor"
    if pull["head"]["ref"] in branches:
        return f"branch {pull['head']['ref']} is exempt"
    if any(re.fullmatch(title, pull["title"]) for title in titles):
        return "this kind of title is exempt"
    return None


def check(repo, number, branches=(), titles=()):
    """(passes, why)"""
    # Read now, not from the event: a re-run gets the old event, from before the link was added.
    pull = get(f"repos/{repo}/pulls/{number}")
    if pull is None:
        raise NoAnswer("the pull request wasn't found")
    why = exemption(pull, branches, titles)
    if why:
        return True, f"No issue needed: {why}."
    wrong = []
    for other, issue in links(pull["body"]):
        if other and other.lower() != repo.lower():
            return True, f"Linked to {other}#{issue}."  # the job's token may not be able to read it
        found = get(f"repos/{repo}/issues/{issue}")
        if found and "pull_request" not in found:
            return True, f"Linked to #{issue}."
        wrong.append(f"#{issue} {'is a pull request' if found else 'does not exist'}.")
    return False, " ".join([*(wrong or ["This pull request links no issue."]), HELP])


def main(args=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exempt-branch", action="append", default=[], metavar="NAME")
    parser.add_argument("--exempt-title", action="append", default=[], metavar="REGEX", help="has to match all of it")
    options = parser.parse_args(args)
    with open(os.environ["GITHUB_EVENT_PATH"]) as file:
        event = json.load(file)
    if "pull_request" not in event:
        print("Not a pull request, so there's nothing to check.")
        return 0
    try:
        passes, why = check(os.environ["GITHUB_REPOSITORY"], event["pull_request"]["number"],
                            options.exempt_branch, options.exempt_title)
    except NoAnswer as error:
        print(f"::warning title=Linked issue not checked::GitHub didn't answer ({error}).")
        return 0
    print(why if passes else f"::error title=No linked issue::{why}")
    return 0 if passes else 1


if __name__ == "__main__":
    sys.exit(main())
