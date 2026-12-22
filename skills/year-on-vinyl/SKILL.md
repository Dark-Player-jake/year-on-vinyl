---
name: year-on-vinyl
description: Builds the user's personal year in code as a private artifact, a Wrapped-style story to tap through with a vinyl record of their commits, a song made from their year, a project race, quizzes and awards. Use when the user asks for a year in review, a "wrapped", a recap of their coding year, their GitHub year or their Claude Code year.
---

# Year on Vinyl

A script reads local git history, GitHub (through `gh`, if signed in) and Claude Code's local stats, and writes one self-contained HTML page. You run it, let the user check the names, and publish the page as a private artifact.

`build.py` is in `scripts/` below this skill's base directory. It needs Python 3.9+ and git. Do not rewrite the page or type numbers into it by hand: change options and run the script again.

## Steps

1. **Pick the inputs.** Folder: where the user keeps their code. If the current folder holds no repos, look for likely ones (`~/code`, `~/projects`, `~/dev`, `~/src`, `~/Documents/GitHub`) and ask only if none fits. Do not scan the whole home folder. Language: `de` if the user writes German, otherwise `en`. Name: the first name the user goes by, if you know it. Year: the default is the current one, in January the previous one.
2. **Run it** (Windows: `python` instead of `python3`). Write the page to a scratch or temporary folder, not into a repo.
   ```bash
   python3 "<base directory>/scripts/build.py" <folder> [<folder> ...] --lang en --name "Robin" --out <scratch>/year.html
   ```
3. **Check the addresses.** For every line `NOT COUNTED, same author name`, ask whether that address is theirs. If yes, run again with `--email <address>`.
4. **Check the names. Never skip this.** Show the user the project list and the repeated prompts from the output and ask, in one question, what should not appear. Point out names that look like clients, employers or people. Options, all repeatable:
   - `--hide PROJECT` counts it as "Secret project 1"
   - `--alias PROJECT=NAME` shows another name
   - `--exclude PROJECT` leaves it out completely
   - `--hide-private` hides every project that is not public on their GitHub account
   - `--no-messages` drops the card with their most repeated short prompts
5. **Publish** the final file as a **new, private artifact** with the artifact tool you have. The title is the page's `<title>`. Read the file first if your tool's rules ask for it. Do not share it or make it public; the user does that. If you have no artifact tool, give the user the path of the HTML file, which opens in any browser.
6. **Tell the user** the link and two or three surprising facts from the output, that commits by their agents count as theirs, and since when Claude data exists on this computer.

Need fewer sources? `--no-github` and `--no-claude` switch them off. Cards without data are left out by themselves.

## If something goes wrong

- `No commits by you found`: wrong folder or address. Check `git log -3 --format=%ae` in one of their repos and add `--email`.
- `GitHub: no`: `gh` is missing or signed out. The page works without it. Offer `gh auth login`, do not run it yourself.
- `Claude Code: no data`: there is no usage history on this computer. Never fill in numbers.
