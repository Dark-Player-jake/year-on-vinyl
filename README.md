# Year on Vinyl

[Deutsche Fassung](README.de.md)

**Your year in code as a story you can tap through and listen to, built by your own Claude.**
A Claude Code plugin. It reads your git history, GitHub and Claude Code stats and turns them into a private artifact.

![Five cards with invented data: cover with a vinyl record, commits as dots, the song, the project race and an award](docs/cards.png)

## What you get

- **A record of your year.** Every ray is a day, longer means more commits.
- **A song made from it.** One day is one sixteenth note at 112 BPM. Busy weeks bring in kick, clap, hi-hats, synths and a lead. It is synthesized in the browser, without samples.
- **A project race** from your first to your last commit of the year.
- **Two quizzes**, such as how often you thanked Claude.
- **Up to six awards**, given by fixed rules: project of the year, breakthrough act, evergreen, night owl, weekend project, sprinter.
- **Claude Code facts:** tokens, favourite model, prime time, your most repeated prompt.
- **A searchable list** of all your projects at the end.

Cards without data are left out. The page comes in English and German.

## Install

In Claude Code:

```text
/plugin marketplace add Dark-Player-jake/year-on-vinyl
/plugin install year-on-vinyl@year-on-vinyl
```

Then ask: **“Make my year on vinyl”**. Claude shows you the project names first and asks what should stay out.

You need git and Python 3.9 or newer. With [GitHub CLI](https://cli.github.com) signed in, repos you have not cloned, issues and pull requests count too.

### Without Claude

```bash
git clone https://github.com/Dark-Player-jake/year-on-vinyl.git
python3 year-on-vinyl/skills/year-on-vinyl/scripts/build.py ~/code --name "Robin"
```

This writes `year-on-vinyl-<year>.html`, which opens in any browser. `--help` lists all options.

## Privacy

- The script reads everything on your computer and only contacts GitHub, through your own `gh`. `--no-github` turns that off.
- The page contains totals, project names, GitHub descriptions and up to five short prompts you repeated at least five times. Commit messages, code, file paths, addresses and all other prompts stay out.
- Claude sees the script's output: project names, your commit addresses and those repeated prompts.
- The artifact is private until you share it. Before you do, use `--hide`, `--alias`, `--exclude`, `--hide-private` or `--no-messages` for anything others should not see.
- The page loads its typeface from Google Fonts.

## How it counts

- Commits under your addresses, from all branches, once each. Merges, rebased copies, commits by others and automatic sync commits are left out.
- Commits your agents made under your name count as yours.
- Addresses come from your git settings. If the script finds others with your author name, it tells you.
- Claude Code data covers only this computer and only as far back as its local stats go. If those reach into an earlier year, the token card is left out, because the totals cannot be split by year.
- Commits in repos of other owners are found only if you have cloned them.

## Development

```bash
python3 tests/test_build.py          # uses throwaway repos; the card check needs Node.js
python3 tests/demo.py en demo.html   # page with invented data
```

The page is `skills/year-on-vinyl/template.html`, the counting is `skills/year-on-vinyl/scripts/build.py`. No dependencies, no build step.

## License

[MIT](LICENSE). Not affiliated with Anthropic, GitHub or Spotify.
