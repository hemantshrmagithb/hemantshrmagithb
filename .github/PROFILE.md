# Profile maintenance

The README uses repository-relative images. The light versions are the default, and narrow screens get a separate composition for the hero, app illustration, timeline, recognition and toolkit. The HealthRecall illustration uses sample content. [The walkthrough](../DEMO.md) uses simulator screenshots.

## Updating the activity artwork

Run **Refresh contribution snake and city** on the default branch in Actions, or reproduce it at the repository root with Python 3 and an authenticated GitHub CLI.

```bash
set -o pipefail
gh api graphql -f query="$(python3 .github/activity.py --query)" | python3 .github/activity.py
```

The scheduled run starts at 19:17 UTC daily. GitHub must allow Actions to write repository contents. The workflow commits only the four generated SVGs when they change. A failed query or incomplete calendar leaves the previous commit in place. The skyline runs from the earliest week on the left to the latest week on the right. The longest streak counts consecutive active days within the displayed calendar. Height uses a square-root scale so quieter days remain visible. Reduced-motion settings keep both illustrations still.

## Credits and sources

- The [toolkit and activity reference](https://github.com/Praneelpandey/Praneelpandey) is by Praneel Pandey. The two toolkit rows use the original SVGs with a narrower viewing area on phones. Both activity graphics use Hemant’s GitHub contribution calendar.
- [Devicon](https://github.com/devicons/devicon/tree/32fe1d3b3f36ad11f90ab94f7db59738139c2bf6) provided the GitHub mark on the link buttons. See the [MIT license](../assets/DEVICON-LICENSE.txt).
- [Hemant’s portfolio](https://github.com/hemantshrmagithb/hms-portfolio/blob/main/scripts/profile.js) provides the month labels for the 2026 timeline. Entries without confirmed months are grouped by year.
- The profile counter is served by [Komarev](https://github.com/antonkomarev/github-profile-views-counter). Counts reflect image requests and can be affected by caching.
