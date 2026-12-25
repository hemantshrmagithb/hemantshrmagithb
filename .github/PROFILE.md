# Profile maintenance

The README uses repository-relative images. The light versions are the default, and narrow screens get a separate composition for the hero, app illustration, timeline, recognition and toolkit. The HealthRecall illustration uses sample content. [The walkthrough](../DEMO.md) uses simulator screenshots.

## Updating the activity artwork

Run **Refresh contribution snake and city** on the default branch in Actions, or reproduce it at the repository root with Python 3 and an authenticated GitHub CLI.

```bash
set -o pipefail
gh api graphql -f query="$(python3 .github/activity.py --query)" | python3 .github/activity.py
```

The scheduled run starts at 19:17 UTC daily. GitHub must allow Actions to write repository contents. The workflow commits only the four generated SVGs when they change. A failed query or incomplete calendar leaves the previous commit in place. The city groups the calendar into four sections of up to 14 weeks. Height uses a square-root scale so quieter days remain visible. Reduced-motion settings keep both illustrations still.

## Credits and sources

- [Devicon](https://github.com/devicons/devicon/tree/32fe1d3b3f36ad11f90ab94f7db59738139c2bf6) provided the technology and GitHub marks, including the Swift mark recolored for SwiftUI. See the [MIT license](../assets/DEVICON-LICENSE.txt).
- [Hemant’s portfolio](https://github.com/hemantshrmagithb/hms-portfolio/blob/main/scripts/profile.js) provides the month labels for the 2026 timeline. Entries without confirmed months are grouped by year.
- The profile counter is served by [Komarev](https://github.com/antonkomarev/github-profile-views-counter). Counts reflect image requests and can be affected by caching.
