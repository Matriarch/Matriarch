# Profile setup

The README references two committed statistics SVGs. They render from this repository even when a regeneration request fails.

## Activate after review

1. Review the local `profile/terminal-dashboard` branch. The public profile changes after an approved update to the repository's default branch.
2. Enable GitHub Actions if they are disabled. This workflow needs `contents: read` in the render job and `contents: write` in the publish job. Check repository and organization policy for the pinned actions and for bot pushes to the default branch. A ruleset that prohibits these pushes will leave the checked-in assets in place.
3. Run **Update profile statistics** from the Actions tab on the default branch. Subsequent scheduled runs are queued daily at 08:23 UTC. Manual runs against other branches can produce an Actions artifact once the workflow is registered on the default branch.
4. Confirm the run shows either a refresh commit by `github-actions[bot]` or “Generated assets are current.” Open both card links from the public profile.

**Required secrets and variables** · None. GitHub supplies the repository-scoped `GITHUB_TOKEN` automatically. The first-party REST calls for public account and language metadata use the read job's token. The public calendar and rank renderer are fetched anonymously. The write job only checks out, downloads the two validated cards, and pushes a regular bot commit. A concurrent push can fail cleanly and the next run can regenerate from the new branch tip.

The workflow listens to schedule and dispatch events. Its asset commits use the GitHub Actions bot identity to avoid generating activity attributed to the profile owner. The workflow downloads the upstream rank SVG, validates its structure and width, and commits it alongside the locally generated calendar and language card. The README serves both SVGs from this repository. The first hosted run confirmed that the upstream Actions renderer needs more GraphQL access than the repository token supplies.

## Check locally

Run this from the repository root with Python 3.12 or later.

```sh
python -B -m unittest discover -s scripts
python -B scripts/profile_activity.py
git diff -- profile/activity.svg
```

The activity generator checks every expected calendar day before replacing its output. A GitHub calendar markup change, rate limit, or request failure fails the render job and keeps the previous cards. If the hosted rank renderer fails or returns unexpected SVG, the workflow keeps the previous rank card and can still publish updated calendar data.

Local REST requests are anonymous by default. An existing export of `GH_TOKEN` is optional and can help when GitHub throttles anonymous REST requests. Use a token with public repository read access.

## What the numbers mean

- **GitHub stats** uses GitHub Readme Stats with `include_all_commits=true`. The commit total comes from GitHub’s search index. The card reports authored pull requests and issues and its provider’s last-year contributed-repository count. The letter and ring come from the stats tool’s scoring model. [Rank implementation](https://github.com/anuraghazra/github-readme-stats/blob/master/src/calculateRank.js)
- **Contributions and streaks** use the calendar GitHub serves to anonymous visitors from the account creation date through the current UTC date. The grid covers the current partial week and the preceding 51 weeks. The current streak may end yesterday if today has no activity yet. Calendar activity and searchable commits have different inclusion rules. [GitHub contribution rules](https://docs.github.com/en/account-and-profile/reference/profile-contributions-reference)
- **Languages** uses GitHub’s language API for DealAssistant, the featured original project. The bar measures repository source bytes. It includes batch scripts where GitHub detects them and does not estimate time spent, proficiency, or activity in other repositories. [GitHub language endpoint](https://docs.github.com/en/rest/repos/repos#list-repository-languages)

## Private contributions

The workflow has no access to private repositories. GitHub offers a setting that can make counts for private contributions visible in anonymized form on the public calendar. When that setting is enabled, the calendar card includes the daily aggregates GitHub already shows anonymously. GitHub’s anonymous calendar combines public and anonymized private contributions into one count per day. The rendered card includes counts and dates only. The rank renderer receives the public username and has private counting turned off. [GitHub contribution visibility](https://docs.github.com/en/account-and-profile/how-tos/contribution-settings/manage-visibility-settings-for-private-contributions-and-achievements)
