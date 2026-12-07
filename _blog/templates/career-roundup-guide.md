# Publishing the next career roundup

Use the existing Markdown workflow and author profile. No database or extra package is needed.

1. Copy `blog/global-tech-job-opportunities-7-december-2026/` into a new article folder.
2. Update the slug, title, dates, excerpt, SEO and social metadata in `index.md`. Set `editionStart` and `editionEnd` to the edition week in quoted `YYYY-MM-DD` format. This is the roundup's date range, not a common application window. The slug must match the new folder name. Keep `layout: career-roundup` and `opportunities: opportunities.yml`.
3. Replace the introduction below the metadata. The shared renderer adds regional navigation, job cards, sharing controls, promotional sections, the closing invitation and recruitment disclaimer.
4. Update `opportunities.yml`. Keep one record per vacancy with a unique integer `id`, `company`, `title`, `region`, `level`, `sourceType`, `url` and a `details` mapping. Use the existing geographical names to retain the relevant promotional placements.
5. Preserve source distinctions: `Employer recruitment page`, `Recruitment partner` or `Third-party vacancy listing`. Use `Not disclosed` for missing employment or compensation details. Never infer salary, location restrictions or deadlines. Keep any qualifications and uncertainty supplied by the source.
6. Check each link against its actual vacancy content. An HTTP success response does not establish that applications are open. Update `checkedOn` to the date you checked. Retain a review record for the editorial team; do not describe the roundup as fully verified unless every vacancy was confirmed.
7. Remove confirmed expired roles when preparing an edition, and update the title, introduction and metadata counts to match the remaining roles. If retaining a closed role for reference, use `status: expired` or `status: closed`; the page will display it and label the link `View vacancy`.
8. Add a cover in the new article's `images/` folder and update `image` and `imageAlt`. The existing site supports PNG, JPEG, WebP and GIF.
9. Run `python tools/build_blog.py` and `python -m unittest discover -s tests -v`. The build updates the blog listing and sitemap automatically. Share the canonical URL with the trailing slash.

The article works without JavaScript. The small `career-roundup.js` file enhances mobile navigation, the active region indicator and copying the article link. No third-party analytics provider is installed.
