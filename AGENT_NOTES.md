# Hiring Right Now — notes for whoever works on this repo next

Tech job board, English, static site on GitHub Pages. Owner: Simba0315. Live: https://simba0315.github.io/crypto-vakansii/
(the repo name and the address are temporary until a domain is bought).

## The name: Jobs Every Hour (owner, 15 Nov 2026)

The site and the brand are **Jobs Every Hour**, the name of its domain jobseveryhour.com. "Hiring Right Now" was the working name
before the domain was bought and must not appear on the site, in logos, pictures, emails or new copy. The name lives in one place,
`config.json` `site_name`: `build.py` (SITE), `brand.py` (the logo files) and `og.py` (the share picture and the square banner) read
it from there. After a change of name or palette: `python3 brand.py`, `python3 og.py`, `python3 og.py --banners`.

## How it works

- `collect.py` reads public hiring feeds (Greenhouse, Lever, Ashby; since 15 Nov 2026 also Workable, Recruitee, Teamtailor,
  Personio and Workday) listed in `sources.json` (crypto companies), `sources_tech.json` (tech companies), `sources_more.json` and
  `sources_ats.json` (read in turn, see "Sources and hiring systems") and writes `data/jobs.json`. Closed jobs are never deleted:
  `active=false` + `closed` date.
- `build.py` generates the whole site into `site/` from `data/jobs.json`, `config.json`, `assets/`.
- `check.py` checks the built site against the page standard (one H1, title/description length, self-canonical,
  heading order, alt on images, internal links). It must print OK for every template before a push.
  Since 26 Nov 2026 it also runs `standard2()` on every page: duplicate ids, aria-*/label ids that do not exist, buttons, links and
  form fields without a name, an FAQPage question not visible on the page, a bare H2 (`BARE_H2`: "Sources", "About the role",
  "Related tools"... every H2 names the page's key or asks a question), an `<img>` without width and height, the footer's About,
  Contact, Editorial policy, Privacy and Terms links, a top-level Organization without logo and sameAs (`ORG_SAME_AS` in build.py),
  and llms.txt (dated with the build, every page it names exists). New sections: give the heading the page's key.
- `.github/workflows/update.yml` runs daily (03:17 UTC) and on every push: restore the jobs database from the one-commit
  `data` branch, collect, save it back, build, deploy to Pages. `data/` and `site/` are not in `main`.
- `logos.py` finds each company's own site and saves its icon to `assets/logos/`. Only trusted addresses are used
  (hand-checked `OVERRIDE` list or `<name>.com`); a wrong logo is worse than none. Never draw or invent logos.
  When no site works, it takes the logo the company uploaded to its own Greenhouse, Ashby or Lever board (only near-square
  ones; `logos.json` then says `board:<ats>/<token>`, and the build does not use that as the company's site). A name whose
  obvious domain belongs to someone else goes into `NO_SITE` (mesh.com shows Microsoft's logo). Look at every new logo
  before publishing: put them on one page and take a screenshot.
- `logos_official.py` (25 Nov 2026) does the same for the companies with the most open jobs, from the live site's company
  list: the site from `logos.json`, its hand-checked `SITES`, the site the company's own job board links to, or `<name>.com`
  only when the home page names the company and links to our board (or the name is long and not a dictionary word). Icons:
  apple-touch-icon, manifest icons, `<link rel=icon>` (SVG drawn by Quick Look, WebP read by sips), favicon.ico of 64 px or
  more; 48 px at least, square, not blank, not an enlarged favicon; then the square logo on the company's own board. Polite:
  4 companies at a time, 10 s timeouts, our User-Agent, nothing behind a bot check (403, 429, challenge pages are skipped).
  Files: 96 px and 72 px (`s/`), palette PNGs of about 1.5 KB. Progress in `data/logos_official.jsonl`; `--retry` tries the
  failures again, `--dedupe` drops an icon that two different companies share.
  27 Nov 2026: when the site we KNOW is the company's (hand-checked `SITES`, `logos.json`, its board's link, or a home page whose
  title named it) turns scripts away or names only a small icon, `google_icon()` takes the icon Google's favicon service keeps
  for that same site (same checks; never for an address guessed from the name that we could not read). Google serves website
  builders' defaults too (Wix, WordPress: their hashes are in `DEFAULT_ICON_MD5`), so the contact-sheet look is still required.
  `--only=<file>` tries the listed names now (also ones not on the live list yet); a picture once left out by eye is not taken
  again for that company (its URL is skipped), and after a run only that run's new logos are de-duplicated (the YMCAs' shared
  mark and WME's two names stay). Record a by-eye drop as a `"dropped by eye: <why>"` line in the progress file.

## Freshness: exact times and the hourly run

The owner, 2026-11-13: "it must say when a job was added 30 minutes ago or 20 minutes ago, and you need to check often".

- Schedule: `update.yml` runs every hour at :17 UTC and on every push (this replaces "runs daily" in the section above). Measured on
  2026-11-13: a run takes 9 to 15 minutes, 7 to 13 of them reading the feeds. The 03:17 run is also the once-a-day run: `DAILY` is
  true only for it and for a run started by hand, and it guards the monthly report snapshot and the IndexNow ping. Put anything new
  that should happen once a day or less behind `if: env.DAILY == 'true'`. The schedule is stated on `/status/` and in the copy
  ("every hour", "hourly"): change the cron lines, `DAILY` and that text together. Never write "real time".
- Data: `collect.py` keeps `posted_at` (UTC, `2026-11-13T09:05:52Z`) from the feed's publishing time: Greenhouse `first_published`
  (never `updated_at`, which moves with every edit), Lever `createdAt`, Ashby `publishedAt`. `first_seen_at` is the moment our run
  first saw a job; only jobs new since this change have it, and no page shows it yet. `posted` and `first_seen` stay dates.
  A job without `posted_at` (closed before the change, posted through our own API) works everywhere at day precision.
- Pages: `when()` in `build.py` puts the exact time on a job's `<time>` (`datetime` and `data-t`, seconds since 1970) for open jobs
  under a week old. The text in the file stays the day label ("Today", "1d"): a page built an hour ago must not state an age.
  `freshen()` in `site.js` rewrites every `time[data-t]` younger than 24 hours ("now", "20 min", "3 h"; with `data-long`, on the
  job page, "35 minutes ago"), marks it `new` and repeats every minute. `decorate()` calls it, so every list a script renders gets
  it. Row labels must stay within 6 characters: the age column is 44px wide.
- Index: the last field of a row in `data/index.json` is the posting time in minutes since 1970 (0 when unknown or over a week
  old); `expand()` puts it in `j[23]`. `order()` sorts by the exact time, so "newest first" is right within a day.
- `node fresh_test.js` (labels, no negative ages, the refresh) must end with "0 failed".

## The honest promise (teardown, 26 Nov 2026, track 1)

- Exact times: `build.exact()` uses `posted_at` only when it falls on the employer's day (`posted`) or the day next to it. Paylocity and
  Breezy list a posting with the time it was last republished; a July posting read "3 h". site.js `card()` and `freshen()` repeat the
  guard (a row built as "2d", "3w" or "4mo" is never rewritten into hours). collect.py takes their day and time from one field now.
- "Checked": collect.py writes `checked_at` (the run's reading time) on every job it reads; live.py writes it on new jobs and
  records.Store.page() raises it to the server's own last full read of the board (`live_checked_at`). The job page shows it in the facts
  row and in At a glance as `<time data-ck>`, which site.js turns into "12 minutes ago". "New" and "posted today" are always the
  employer's date; the day we first read a job is called "first read by us" where it is shown at all.
- FACTS (build.py): what the site says about itself, counted once per build: open jobs, companies, `checked_24h` (open jobs read again
  on the employer's list in the last 24 hours), posted today, posted in 7 days, USAJOBS and Telegram counts, records left out. `EVERY` is
  the schedule ("around the clock"), `CHECK_LINE[0]` the measured sentence, `SOURCE_LINE[0]` where the jobs come from. Never write
  "every hour" or "within the hour" for the jobs again: check.py ("one set of figures") fails a trust page that says it, or that gives
  a different re-checked figure. The brand name and the guide's address keep their words.
- `sift()` (build.py) runs first on the record: recruiter cold emails (two COLD_EMAIL phrases), recruiters' candidate lists
  (CANDIDATE_LIST), hiring-system placeholders as employer names (PLACEHOLDER_CO: "DO NOT USE", "Default", "Test"; a placeholder board
  that repeats an employer's own board loses its copies by posting id; the ones whose employer we found are renamed in CO_RENAME) and ATS
  copies ("Copy of …"). live.py asks `junk_reason()` of every new job. The build prints what it left out ("left out as not jobs").
  Test postings (TEST_TITLE) and titles that are a person's login or first name go the same way. Such an entry never reaches the hourly
  record, so live.py `reload()` also drops, once a start, the ones its own store took before a rule existed (21 Dec 2026: they stayed
  open for good).
- CHURN: a company that, in 14 days, posted and closed at least 100 jobs and half its open count (Bjakcareer). Its jobs sort after the
  fresh ones, it gets no "Actively hiring" or "Few old postings" mark, it is not in the home logos or "hiring the most", and its page
  says "Reposts often" with the two numbers.
- Pay in other money (21 Dec 2026): `build.read_pay(j)` sets `salary`, `usd` (a year) and `usd_h` (an hour) everywhere a job is read (build,
  job_page, live.py). `collect.said_pay` keeps the money a feed names ("MX$600K" -> "MXN 600K"); a bare "$" in a country with its own
  dollar is decided by `own_dollars()`: the posting's own words, then whether the hiring system names currencies, then the amount against
  what that work earns there. Only US dollars get `usd`, so other money is in no ranking, median or pay filter; no rates are used to convert.
- A year's pay given as an hour's (22 Dec 2026): `build.sane_pay` turns "$50,000 - $54,000 an hour" (a Client Scheduling Specialist; 127 open jobs)
  into "$50K - $54K", a year, when the money is one of `HOUR_MONEY` (dollars, pounds, euros, francs) and the low end is 20,000 or more. From
  1,000 to 20,000 an hour the period cannot be told, and no pay is shown. Below 1,000 an hour the figure stays as the posting gives it.
- The pay of a job that states none (22 Dec 2026, `build.fam_estimate`, `fam_medians`, `fam_words`): first the employer's own US postings of
  the same work that state pay (`EMP_FAM`), else the median of the employers that state pay for the work, one vote each (`FAM`: one
  employer's 57 copies of one posting had set "account specialist" at $176K). Each figure says where it comes from. Tried on the 164,573
  open US jobs that state a yearly pay, each without its own employer's postings for the employers' median: within 25% of the stated pay
  for 78% (58% before), 1.5 times off or more for 7.9% (17%), an estimate for 85% (75%). Do not move the figure by an employer's "pay
  level" from its other postings: one point better on average, but J.B. Hunt's manager trainees made its drivers read $37K, and the page
  would have said the employer pays half of others. records.py gives `EMP_FAM` to the server with `FAM`. The work of a title
  (`pay_family`) keeps "trainee" (a manager trainee read as a manager: 12% of the trainee postings that state pay were 1.5 times off
  or more, 3% now) and passes over a first part that is the employer's own name ("Little Caesars - Crew Member - 1769"). Tried and
  not kept: "Manager, Finance" read as "finance manager" (77.7% within 25% fell to 76.9%: the employer's own "manager" postings
  were the better guide), and no estimate from a one-word work such as "manager" (3 points fewer estimates for 0.1 point).
- Places in the words typed: `search_engine.read_query` (the API, shared links, the assistants' connector) and `assets/app.js` smart() (the
  search box) take the same places. A bare "us" is the United States only as the first or last word, beside "remote", or as "us-based" /
  "us only" (22 Dec 2026: "remote support us" listed the Philippines and India first); anywhere else it is the word "us" ("join us").
- The order of a search with words (`search_engine.list_body`): in "Newest first" and "Highest pay" a job with every word in its title
  comes first, then one with them in its title and skills, then the rest, each newest first; the employer the words name before all
  (22 Dec 2026, on the server's own engine, of the first 50: "test engineer" 7 test engineers before, 50 after; "python" 1 and 50;
  "data analyst" 17 and 50; "customer support" 18 and 50). "Best match" ranks by score and freshness as before.
- Short lists (21 Dec 2026): the home window's four tabs come from `home_window()`: IT first, then other desk work, then the rest
  (`desk_rank`), four, two and one of seven; readable titles only (`window_title`). The live refresh asks `/api/latest?home=1`
  (`serve.newest`, `build.home_feed`) and orders with site.js `homePick()`, the twin of `build.home_pick()`: change both, HOME_CASE beside
  the Python one is the test of both (fresh_test.js). `once()` drops a vacancy that repeats one already in the list, `twin()` the page's own
  job among the similar ones. Lists of the best paid go through `best_paid()`: ranges that read as a commission estimate, or far above
  the field, do not lead (`pay_leads`). The home page's list of fields begins with HOME_FIELDS; /categories/ stays by size.
  the Python one is the test of both (fresh_test.js). `once()` drops a vacancy that repeats one already in the list (`ranked=True` for
  lists by pay: another employer's job only when it states the same pay too), `twin()` the page's own job among the similar ones. Lists
  of the best paid go through `best_paid()`: ranges that read as a commission estimate, or far above the field, do not lead
  (`pay_leads`; what a field's ordinary work may state is in OFFICE_FLOOR: before tightening it, list which live postings go back).
  The home page's first six field cards are HOME_FIELDS; /categories/ stays by size.
- iCIMS: many careers sites write datePosted as the moment of the request minus two years (`collect.icims_placeholder`); such a posting
  takes the sitemap's lastmod day, `posted_from: "lastmod"`, and its page says "Last updated", not "Posted". Records read before the
  check are mended at their board's next read.

## Accounts, checkout and automation (`server/`)

- `server/src/worker.js` is the whole API (Cloudflare Worker + D1, no dependencies): accounts, orders, Cryptomus invoices and
  webhooks, automatic activation, free job posting with an automatic link check, export for the build. `server/README.md` has the
  local commands and the go-live steps; `node --no-warnings server/test/run.mjs` must end with "0 failed" before any push that
  touches `server/`.
- It is written and tested but NOT deployed. Since 15 Nov 2026 it is meant for our own server, not Cloudflare (next section but several:
  "Accounts, job alerts and employer posting on our own server"). Until `"api_url"` in
  `config.json` is set, the site has no account page and says plainly that self-serve is not open yet.
- When it is live: `collect.py` (`direct_and_paid`) pulls posted jobs and paid placements from `/api/public/export.json` into
  `data/jobs.json` and `data/placements.json`; `build.py` applies them (pinned, featured, sponsors). A purchase asks GitHub to
  rebuild the site.
- Never sell what does not exist: Plus stays off (`PLUS_LIVE`) until its features are built.
- No job is ever delayed or gated for payment (decided 2026-11-13, the owner left the call to the agent): traffic is what employers
  pay for, and paying to see public jobs is what users of other sites hate most. Plus sells speed and tools only. AI features run
  only for paying accounts and always inside a fixed monthly allowance, so their cost can never exceed what was paid.

## Marketing (owner, 2026-11-12/13: "everything that exists in marketing must be on the site")

- Problem first, proof from our own data, then the offer (rule 10). Free tools as lead magnets (`tools_pages.py`), sharing and
  embeds as distribution, price anchors and a marked best plan, clear guarantees, comparison and landing pages per audience.
- Hard limits: no invented reviews, logos of "customers", countdown timers, fake scarcity or popups that block reading.
- Backlog: `COMPETITOR_GAPS.md` (what other job sites have that we do not, with priorities). Take the highest-priority item that
  is not built yet, build it properly, tick it off in that file.

## Free tools (`tools_pages.py`, `assets/tools.js`, `assets/tools.css`)

- `/tools/` and 13 tool pages (resume match, salary checker, pay converter, raise, offer comparison, stock options, time zones,
  cover letter, negotiation email, contractor rate, job description checker, JobPosting markup, boolean search). Everything runs
  in the browser; the only embedded data is salary aggregates built from the day's jobs.
- Pure logic in `assets/tools.js` is covered by `node tools_test.js assets/tools.js` (must end with "0 failed").
- New tools go into the `TOOLS` list inside `build_tools()`; ideas with search demand are in `ROADMAP.md` section 8.

## Audit backlog (`AUDIT.md`)

An independent review on 2026-11-13 listed 68 findings; most are fixed, the open ones are in the table at the end of that file
(tool logic, a few stale texts, the whole server review). Fix open items before adding new page types.

## Getting into Google's job search (what Google requires)

Checked against Google's own documentation on 2026-11-13: the job details must be visible without login, applying must be free
and possible from the page, the description must be complete, `jobLocation` needs `addressCountry`, remote roles need
`jobLocationType` and `applicantLocationRequirements`, expired jobs must lose their markup. So: never gate a listing or its apply
link, for money or for sign-up. Full descriptions are stored only for postings up to 14 days old because of the hosting size limit
(`DESC_SINCE` in `collect.py`); raise it when the site moves off GitHub Pages. Pages with a full description carry their
JobPosting data as microdata on the visible text (`microdata()` in `build.py`), the others as JSON-LD.
Still needed from the owner: Search Console for the site (his Google account), then the Indexing API.

## What users of job sites complain about (`USER_PAINS.md`)

53 review sources read on 2026-11-13 (Hirify on Product Radar, Trustpilot, Hacker News and others). The top pains are dead and
long-open listings, silence after applying, scams and spam, results that ignore what the person excluded, and paying to look
for work. The file ends with a ranked list of 15 things to build; several are done (see `ROADMAP.md` section 11). Take the next
one from that list when choosing work, and never build the patterns it lists as "do not copy".

Before every push, try these by hand or by script, because broken basics were a top complaint about other sites: the back
button returns to the same place in a list; the count above a list equals the rows it leads to; changing a filter resets
paging; the search page works on a phone-width screen; no console errors on the home, search, job and tools pages.

## Search demand

`python3 keywords.py` collects Google search suggestions into `keywords.json`. Compare the phrases with the pages we have
(`ROADMAP.md` section 8) and build pages or tools for real gaps; skip phrases outside tech hiring.

## Speed (keep it this way)

- Fonts are self-hosted in `assets/fonts/` (latin + latin-ext, variable woff2); Inter and Bricolage are preloaded. No third-party
  requests on any page: do not add external fonts, scripts or trackers.
- `data/index.json` stores a job's address as `0` (derived from title + company), a number (`-N` suffix) or the full string; `site.js`
  `expand()` rebuilds it. `data/head.json` holds the newest 300 rows so the search page paints before the full index arrives.
- `site.js` adds speculation rules (pages are prerendered when a link is hovered; the search page and For you are only prefetched)
  and registers `sw.js`, which caches fonts, logos and `?v=` assets. Anything that changes state on page load must wait for
  `prerenderingchange` (see `markSeen`).
- The stylesheet is minified at build time by `mincss()`; double-quoted strings are safe, do not use single-quoted CSS strings.
- Pages do not load the whole stylesheet (26 Nov 2026): `cut_css()` in `finish_html` gives each page only the rules that can match it.
  Pages of a build link `css/<kind>.css` (kind = first part of the address; `cut_files()` writes them at the end of the build from the
  classes and ids of all the pages of that kind plus every word of the scripts they load); the home page, job pages (serve.py),
  `offline/` and `my-jobs/` carry their rules in a `<style>`; a page with a script that is not ours keeps `style.css`. So: write class
  names whole in scripts (`'ic-' + name` would be cut), keep scripts in `assets/`, and anything that inserts another page's markup must
  add `style.css` first (app.js `wholeCss()` for the search page's preview pane). Long blocks (footer, lists of jobs, tables, FAQ, tiles)
  have `content-visibility:auto` in style.css: only on blocks whose inner margins cannot leak out, or the spacing would change.
- Measuring on this Mac when the PageSpeed API's daily quota is used up: `python3 speedlab.py out.json --runs 3 home=<url> ...` (cold
  loads in headless Chrome as a mid-range phone, Lighthouse-style score; `--mod` rewrites the live pages to try a change first).
  Its numbers move with the Mac's load: compare runs made at the same time, and confirm with PageSpeed when the quota is back.

## Local work

```
git fetch origin data && bash datastore.sh unpack   # fast; do not run collect.py locally unless needed
python3 build.py && python3 check.py        # must end with every template OK
python3 -m http.server 8765 --directory <a folder that contains site/ as crypto-vakansii/>   # pages use the /crypto-vakansii prefix
```

Push with the deploy key already configured in this clone (`core.sshCommand`). Always `git pull --rebase origin main` first.

Quick build for one small change (15 Dec 2026): the full record is about 3 GB unpacked and its build takes over an hour, longer than a
3-hourly improvement run can wait (three runs on 15 Dec built for an hour and published nothing). Build on a sample instead:
`sample_db.py` keeps about one record in K by a hash of its key and writes data/jobs.json in the same shape (its docstring has the
command). Pages of jobs, companies and places left out of the sample are not built, so check.py reports links to them as broken: run
build.py and check.py on the sample once before the change and once after it, and publish only if the change adds no new failure.

## Changelog

`CHANGELOG.md` has one line per scheduled improvement run (newest first) and "Ideas for the owner". Read it before picking the next change.

## The plan

`ROADMAP.md` (in Russian, for the owner) lists every request he has made and where it stands. Any new request from him goes
into it at once; when something ships, update its row. He asked for this on 2026-11-13: "add everything to the plan, always".

## Categories and roles (`roles_info.py`, `/categories/`, `/roles/`)

The owner asked for a category directory "like the big job sites", with a page and text for every category, and not only for
tech work. It has two levels: 23 categories (`FAMILIES`, pages `/categories/<slug>/`) and about 160 roles (the 25 in `ROLES` in
`build.py` plus `MORE_ROLES`, pages `/roles/<slug>/`). A role is a pattern matched against job titles; it gets a page at 20 open
jobs. Each role has a plural and one plain line ("a person in this job …") that becomes the page intro, the meta description and
the first FAQ answer, so write it as a verb phrase that an outsider understands. `"nt"` on a role leaves out engineering and
sales titles that only mention the field ("Software Engineer, Tax Platform"). Before adding a role, count it and read a sample of
the titles it catches (the test loop is in the commit that added the file). The first 25 roles have every combination page
(remote, entry-level, each big place); the others only where 20–25 jobs fill the page, to keep the site inside the hosting limit.
Logos: a company without an official logo is shown with no picture at all (`.ava:not(.has)` in `style.css`); never bring the
letter squares back.
A site that publishes only a 16 or 32 px icon (24 Dec 2026): the logo from its header may be used, whole when it is about square or a
short word mark that can be read at 36 px; the mark beside a long word only when the company uses that same mark as its own small icon
(the two are compared side by side). Never a parent company's or one brand's logo, a photo, a slogan or a cut-off picture.

A job's field (`cat`) comes from `collect.CATS` (the first generic word of the title wins, then the department, then `CATS_LATE`) and is
mended by `build.job_field()`: `FIELD_FIX` (a trap word and the fields it wrongly sends titles to: "technician" -> Manufacturing for a
Patient Care Technician, "counsel" -> Legal for a counselor) and `TITLE_NOISE` (pay rates, incentives, towns filed again without them).
live.py calls the same function. Mend a field there, never in `collect.CATS`/`RULES` (a change re-reads every posting in the hourly run),
and add the real titles it moves and must leave to the assertions under it. A role pattern that catches another trade gets a leading
`^(?!...)` exclusion in `roles_info.py` (`NOT_ABA`, `NOT_CLINICIAN`), kept JavaScript-compatible: assets/site.js reads the patterns too.

Field pages since 25 Nov 2026 (the owner asked four times for each field to be its own page): `fields_info.py` holds, per field, the words
of its search (title key, heading), the /jobs/<category>/ lists that are the same field (they name the field page as canonical and every
link to them is rewritten to it in `finish_html`, see `CAT_HOME`), the BLS occupation groups and occupations (Occupational Outlook
Handbook, read 25 Nov), what its postings ask for (regexes counted in the build), four steps and its own questions. `field_parts()` in
build.py draws them. `python3 fields_info.py` fails when two fields share a sentence: write new text for each field, never copy one.
The research behind it is the last section of `SERP_AI_CHECK.md`.

Links to the page that keeps a search (26 Nov 2026, the linking pass): `one_page_per_query()` decides which page of a group with the same
title words stays open to search; every link must lead to that page, not to the copy. `same_as(src, dst)` in build.py makes every page
written after the call link `dst` instead of `src` (finish_html), and crosslinks.py leaves the copies out of its blocks. Pairs are named
where their pages are made: the field job lists and their remote lists, a kind of work named like a field's search (`ROLE_FIELD`,
/roles/bilingual/ -> /categories/languages/), the crypto role lists named like the role page, a chain named like a skill page. A pair
found only at the end is mended in one pass over the pages and printed ("links mended after the build, name these where the pages are
made"): add it where the pages are made. A skill named like a field (`SKILL_FIELD`, /skills/ai/) is a different search: its pages say
"Jobs that ask for AI skills" and link the field page, which links them back. Check after a build: `python3 inlinks.py site` (orphans,
pages linked only from the header or footer, links to copies or redirects) and `python3 seo_audit.py site`.

What search engines are asked to index (26 Nov 2026, Bing's webmaster guidelines; numbers in SERP_AI_CHECK.md, "Bing webmaster
guidelines"): a narrow list under `INDEX_MIN` (20) jobs and a company page under `INDEX_MIN_CO` (5) open jobs are `noindex,follow`
and leave the sitemap and the IndexNow list (`THIN`); they stay for visitors, keep their links (crosslinks.py) and come back by
themselves when they have the jobs. A list opts in with `listing(..., index_min=...)`: the long-tail combinations, the crypto lists,
the /new/ lists by skill and kind of work, the company pages. Never pass it for /categories/, the hubs, the guides, the tools or /vs/.
`every_list` leaves out the lists under the line. `DUP_PAGES`: /skills/<s>/new/ and /roles/<r>/new/ name /new/skills/<s>/ and
/new/roles/<r>/ (the same jobs) as canonical. `same_text_jobs()`: an open job page that repeats an earlier one word for word (same
company, title, place and text) gets `dup_of` in its record and names the first as canonical. Sitemap lastmod: a job page its first
day (or `changed`, which collect.py sets when the posting's text changes or it reopens), a closed one its closing day, a list the
first day of its newest job (`PAGE_MOD`), any other page the day its text last changed, figures aside (`page_dates()`, the file
data/lastmod.json, carried between runs in the Actions cache). check.py fails when a sitemap lists a noindex or canonicalised page,
a missing page or an address twice.
Since 27 Nov 2026 (owner: «не уменьшай seo», so nothing open leaves search): the sitemaps list open jobs only (`job_in_sitemap()`); a
closed job's page stays as it was, open to search engines, linked from its company page and /archive/, showing "Closed" and open jobs
like it. A page Search Console has shown is never under the line whatever its count: `search_demand.json` (from SERP_AI_CHECK.md; add
pages, never remove), and the build prints which pages it kept that way. check.py reads every job address of the sitemaps (the record
on a site built from records, the page's head otherwise): an open job, no noindex, its own canonical. The build also prints, as a
proposal only, the stale job pages, the repeats of one role per employer and area, and the ages of the postings in the sitemaps.

## The owner's taste (screenshots of 14 Nov 2026 — follow it in every new block)

He sends what he likes; keep these, and build new blocks the same way:
- **Liked:** the hero (big two-line headline with one highlighted phrase, the "Checked Nov 14 · open jobs · new in 3 days" pill,
  the rounded search bar, chips under it, "Near you" line, four big numbers); the "Latest jobs" window with tabs and a side column
  of cards (fit quiz, resume builder, what jobs pay, free tools); the strip of company logos "Read every hour from the career pages
  of …"; "What every listing tells you" (a real listing in the middle, numbered notes on both sides); category cards with a soft
  icon, count and a short plain description.
- **Disliked:** green fills and blocks (the green "Hiring?" band), green pictures on black, dull charts. Use light cards with a thin
  border, dark text, one accent colour for data (blue `--viz-1`, orange `--viz-2` for the one mark that matters); green stays only
  as a small accent (the live dot, a highlight behind one phrase, links' underline).
- **Free must be said:** where something is free (posting a job, the resume builder, tools), the word "free" is visible and big,
  not buried in a sentence.

## Pictures before words

The owner, looking at the rankings hub on 2026-11-13: "what are these texts, I cannot read at all; more pictures, charts,
infographics everywhere". A page that is a list of headings and sentences counts as unfinished. Helpers in `build.py`:
`market_pics` (four panels: jobs by field, pay histogram with the median column, three rings, postings by day), `cols()` (column
chart), `donut()` (ring), `.hbars` (bars with a link per row), `ins_chart()` (the top ten of a ranking as bars above its table),
`icard()` (a ranking as a card with its top four as a small chart). Every chart is counted from the build's own data and has one
caption that says what it shows; no decorative charts, no invented numbers. When you add a page with numbers, draw them.

## Added on the evening of 2026-11-13 (one long session with the owner)

- Tools: 28 in `tools_pages.py` / `assets/tools.js` (643 tests), plus the resume builder, the match and the tracker shown first.
  The hub groups job-seeker tools under four headings as tiles with a small screen; keep new tools in that form.
- `/companies/compare/` and `companies/compare/<a>-vs-<b>/`: employers side by side from `data/compare.json` (mirrored bars).
- `/feeds/`: an RSS address for every field, role and skill. `post.py` + `channels.json` + `CHANNELS.md`: posting new jobs to the
  owner's own Telegram and X; silent until he lists a channel and adds the secret himself. Never enter or ask for his tokens.
- `/plus/` and `/post-a-job/`: tariffs as three columns with ticks, every feature shown as a small example screen. Plus is not
  on sale; do not remove the banner that says so until the server is live. No invented reviews, user counts or ratings.
- `/ahead/`: ten things that run in the visitor's browser (live check with the employer's hiring system, alerts without an
  account, voice search, listen, calendar reminder, skills in plain words, neighbouring roles, a link that carries the answers,
  the result as a picture, skill demand inside the resume builder). The code is in `jobExtras()` and the "For you" block of
  `assets/site.js`, `assets/resume.js` and the end of `sw.js` in `build.py`.
- Closed jobs keep their pages; the owner objected to the word "archive" on the home page. Say "closed, the page stays".
- `REPORT_RU.md` is the owner's report in Russian; update it when something he asked for ships. He reads the task list pinned in
  the app and this report, not the English files.

## The server, state on 2026-11-13 (`server/`, 948 tests, not deployed)

Accounts, Cryptomus checkout, employer postings with fraud checks, three proofs of identity (company email, DNS or file, LinkedIn
for recruiters), AI endpoints for Plus (`/api/ai/…`, Anthropic Messages API, one model constant, a monthly allowance whose worst
cost is checked by a test against the price of Plus), per-job view and apply counters, admin review. What the site's pages must
do to use each of these is listed in `server/README.md` under "What the site's pages need"; none of it is wired into the pages
yet. Deploying needs the owner's explicit go-ahead for Cloudflare and his own secrets (Cryptomus, mail, LinkedIn, Anthropic):
never enter them, never run the deploy for him.

## Prices (the owner's decision of 2026-11-13)

The owner cut every price to about a third "temporarily" (launch prices). `config.json` holds the current price, the earlier one
in `"was"` (shown crossed out) and `"launch_prices": true` (the green line above the tariffs). Pages read prices through
`price_of()` / `was_of()` in `build.py`; `PRODUCTS` in `server/src/worker.js` must carry the same amounts. Only the owner changes
prices. Never add a countdown or a deadline that is not real.

## Guides, help, the open hiring index (`/guides/`, `/help/`, `/open-hiring-index/`, `/investors/`)

Guides are the blog: each is written once in `build.py` (`guide(...)`) and its figures are recounted from the open postings on
every build. A new guide needs a chart or a list from the data, a lead that states the fact, and links to the lists and tools it
mentions; add it to a category that exists. `/help/` is one page of short answers with a filter (`HELP`): when a feature ships,
add its answer there. Since 4 Dec 2026 the questions live in `help_pages.py` (`groups()`, figures from the build's FACTS) and each one
also has its own page, `/help/<slug>/` (the question as H1, the answer first, links, related questions, FAQPage with that one question),
listed in llms.txt; a slug is an address, so never change or drop one. The open hiring index scores employers from their own postings (the formula is on the page); do not call it
"best employers". `/investors/` shows counted facts only: no forecasts, no revenue claims.

## "For you": the match by answers (`/for-you/`)

Six plain questions (kind of work, experience, where, job type, pay, skills), answered with buttons; the markup is in `build.py` (`FY_WORK`,
`ask()`), the logic in `assets/site.js` (`judge()`): a job that contradicts an answer is left out, a job that agrees gets a tick,
a posting that is silent on the point gets a question mark and is listed after the full fits. Nothing is sent anywhere; the answers
live in `hrn_profile` in the browser. This page is the free half of the planned paid "Plus" (`ROADMAP.md` section 33), so keep it
free and never put a login in front of it. When the index gains a field, add it to `fitOf()` and to the reasons shown.
Job type (21 Dec 2026, optional) takes the four values of the search's own "Job type" (`etype`, `j[19]`), one choice. About six postings in
ten do not say theirs: For you keeps them with a question mark, the lists asked of the server (`fitQuery()`) hold only jobs that state it.
Night shift and weekends are not asked, because the search has no filter for them. A text that states the number of questions stands in
`build.py`, `site.js`, `account.js`, `help_pages.py`, `advice_pages.py` and `tools_pages.py`: search for "six questions" and "six answers".

Since 27 Nov 2026 the rules are one shared function for the whole site (`site.js`: `fitAnswers()` reads the profile, `fitOf()` gives each
answer a tick 1, a question mark 0 or a cross -1 with its reason; For you leaves out a job with a cross, the cards and the job page show
it). Used by For you, Swipe, the job page's "How this job fits you" card and the "Fits you 4/5" mark that `fitMark()` adds to every card
of every list for a visitor with answers (with "New today · apply early" and "H-1B sponsor", two marks at most). Keys, all in the browser:
`hrn_profile` (the answers; For you also stores `pl` = [place slug, region, country name], `catN` and `rolePat` so other pages read them
the same way), `hrn_resumes` (up to five saved resumes `{id, name, title, text, skills, primary, at}`; the primary one's skills count as
skills; My jobs, the resume match checker and For you save them), `hrn_alert_on` (an email alert was asked for; ticks My jobs' "Get set
up"). "New today" needs the time we first saw a job: `search_engine.seen_at()` (from `first_seen_at`), row field 18 of the API and field
15 of `data/index.json` (only in a job's first week), `j[28]` in site.js. "H-1B sponsor" reads `data/h1b-co.json` ({company: [certified
LCAs, fiscal year]}). Tests: the fit block at the end of `tools_test.js` cuts these functions out of site.js.
Since 1 Dec 2026 "New today" and "H-1B sponsor" are for every visitor, not only one with answers: build.py `new_mark()` and `h1b_pill()`
write them, by the same rules, into every built card (`card()`, two marks at most, first in the line of tags) and under a job's title (the
H-1B one links to /perks/visa-sponsorship/). "New today" is written only for a job new at the build, hidden, with `data-seen` (seconds):
the visitor's clock shows it while we first saw the job under 24 hours ago (`freshen()` in site.js on lists, once a minute; a one-line
script right after the job page's marks, before the first paint) and hides it after, so a page read hours after its build never says
"New today" wrongly and a page without scripts says nothing. Cards site.js draws itself get both from the row (`j[28]`) and the static
`data/h1b-co.json` (read once, only when a card names an employer the page did not hand over; /jobs/ hands over its first page's in
`#srch-first` "h1b", `h1bSeed()`); no call to the search API is added. With answers, `fitFlush()` replaces the built marks with the whole
set (Fits you first). A card's line of tags that holds one of these two marks may take two lines (style.css: under the marks on a
computer, by a `::after` line break and `order`; on a phone wrapped beside the age, or one row of its own under the pay), so Remote and
Hybrid are not pushed out. `fresh_test.js` covers
card() and freshen() for this.
"Did you apply?" (27 Nov 2026): pressing Apply on a job page keeps the job in sessionStorage (`hrn_apply_ask`); back in the tab within 2
hours, a small card in the corner asks once per job (`hrn_apply_asked`; `hrn_apply_never` stops it; rule `askApplied()`): Yes marks it
Applied in `hrn_jobs` and offers a follow-up day 7 days on (`fu` in the job's record; `followDue()` puts a dot on the header's My jobs).

## Where the jobs could also come from (`SOURCES_RESEARCH.md`)

Research of 2026-11-13: what Hirify and JobAssist read, 40 Telegram channels with their formats and the page markup of
`t.me/s/<channel>`, 20 more hiring systems and open feeds with their addresses, ways to find company addresses in bulk, and what
Indeed offers employers. The build order is in `ROADMAP.md` sections 29 and 30. The site promises "read from the employer"; a source
that is not the employer's own hiring system must be labelled as such and kept out of the main lists.

## Who else works on this repository

- A cloud routine (created 2026-11-13, "Hiring Right Now: one improvement every 3 hours", claude.ai/code/routines) makes one
  improvement every 3 hours and pushes to `main`; a scheduled task on the owner's Mac did the same before it. Always
  `git pull --rebase origin main` before starting and before pushing, add a line to `CHANGELOG.md`, and push once per run:
  every push cancels a deploy that is still running.
- **A review of every page family is under way (since 17 Nov 2026; the owner: "not worked through, from the account to everything
  else").** `PAGES_REVIEW.md` is the table: a family is reviewed by eye on a desktop, a phone and in the dark theme, by helpers that
  work on a family for an hour or two in their own branch. On 17 Nov the cloud run and a helper changed the same six places of
  the career families within the same hour and the merge had to be untangled by hand. So, for the cloud run: do NOT restyle or
  restructure a page family (its template in `build.py`, its CSS) while the review is going on; the families already reviewed are
  marked in the table and the rest are next in line. Pick work that does not touch templates: new glossary terms, new guides
  and advice articles, new resume words, new entries of `jobs_for_pages.py`, data fixes in `collect.py`, wrong facts or typos.
  The shared parts to reuse, never to duplicate: the row of figures `nums([...])`, `section(title, inner, label=...)` with a
  two-weight headline, the classes `lp` and `hub` on `<main>`, `act_row()`, `role_kit()`.

## Rules from the owner (do not break)

1. Every page must pass his "perfect page" standard: SEO, GEO/AIO, AEO, E-E-A-T, mobile. Title: key first, brand last, about 60
   characters. Unique description 110–160 characters. One H1. H2s carry the topic or a real question. Direct answers in the
   first 40–60 words under a question. FAQPage markup only where the FAQ is visible. Dates and sources visible. No invented
   people, credentials, reviews, numbers or partners.
2. English-language market. Payments in crypto only for now (cards later), through a payment gateway checkout (the owner named
   Cryptomus, 2026-11-12), not by showing wallet addresses on the site. Never touch wallets, never ask for or enter keys. Do not
   change prices or contacts in `config.json` on your own (the Telegram contact was given by the owner).
3. Closed jobs stay as archive pages.
4. Real company logos only, from the company's own site.
5. Design (the brand of 15 Nov 2026 keeps this green: "Evergreen" in brand.py, see "The brand" at the end): warm paper, ink, hairlines and ONE calm green (tokens in `style.css`: `--hl` green as a fill under text, `--ac`
   green as a line, `--pop` the same green on dark surfaces). History, 2026-11-13: the owner asked to remove the "AI look", said
   he liked the green marker under words and the green underlines on links, then left the colour to us ("decide yourself, maybe
   neutral; what matters is that people like it, it is convenient, simple, clear, and nobody thinks it is AI"). The acid lime on
   black was dropped because that pairing is the stock look of generated landing pages; the marker and the underlines stayed,
   in a natural green that also passes contrast as a line. Do not bring lime or per-section colours back.
   Banned, because they read as a template:
   - offset "sticker" shadows, gradients as decoration, glow, pulsing dots, hover lifts;
   - grids of identical cards that hold only a heading and two lines; use a ruled list (`.feats`, `.gloss`) or a table.
     A card is fine when it shows something real: tool tiles (`.tcard`) carry a small screen of the tool's result;
   - small capital letters in mono with letter-spacing as labels; mono is for numbers only;
   - boxes around everything: lists are flat with hairlines, like a printed index (`.jobs`, `.tiles`, `.hbars`, tables);
   - arrows after every link;
   - (lifted on 17 Nov 2026 by the owner's own reference, dlocal.com: "the design is great, a lot can be taken for different
     pages") a row of large figures under a title, a small label above a section title, framed panels, one pill button with an
     arrow per block and rows that open ARE the site's language now: `nums()`, `section(..., label=)`, `kpanel()`, `khero()`,
     `go()`, `krows()`, `kmore()` in `build.py`. Use them as the reviewed pages do; do not invent a second set. Questions with
     answers stay readable text on content pages (`.qa`); the home page lists its questions as rows that open.
   - Panels are light. A dark panel ("ink") was tried for "Post a job for free" on the home page on 17 Nov 2026; the owner:
     "делай как считаешь нужным, но мне кажется светлая лучше". Dark stays for the footer only.
   Required, from the same day ("the tools page looked like it had no design, I could not tell what was clickable",
   "every page must be worked through", "an ordinary person will not understand many skills"):
   - anything clickable must look clickable: a green underline on the name, a hover state on the whole row or tile;
   - flat does not mean bare: every page needs a designed first screen and a clear visual order;
   - jargon gets a plain line next to it (`skills_info.py` holds one for every skill: add a line when you add a skill).
   Copy: no rhetorical-question headlines ("Tired of…?"), no formula pairs ("X is easy to write and hard to check"),
   no "No X, no Y, no Z" triads, no claim we cannot back with our own data, no repeating the same figures in a sentence
   and in a row of numbers on one page. Say the problem as a plain statement, then the fact, then what the page does.
6. Do not copy text or designs from other sites. Original features are preferred over imitations.
7. Nothing that needs a server exists yet (accounts, payments, email). Do not fake it: no forms that go nowhere.
8. No spam, no fake accounts, no posting on third-party sites, no contacting companies or people on the owner's behalf.
10. Copy sells the problem, not the product (owner, 2026-11-12). Headline and first lines name the visitor's pain, then proof
    from our own data, then what we do about it. Real problems and real numbers only: nothing invented, no fake urgency.
11. Everything must work by itself: no "write to us and we will set it up" flows. A purchase is made in the buyer's account and
    takes effect at once. The contact is a fallback for questions, not a step in any process. Until the server exists, pages say
    plainly that self-serve is not open yet.
9. GitHub Pages limit is 1 GB. Check the built size (`du -sh site`) and do not add page types that push it past 800 MB.

## The look since 13 Nov 2026 (owner's decision; do not go back to the paper look)

- The owner asked many times for the look of the sites he sends (Rezi first): light, large, rounded, the product on show.
  The last block of `assets/style.css` ("The look since 13 Nov 2026") overrides the older paper-and-rules styles: white
  background, Inter for headings, pill buttons (the main button is green), `.jobs`, `.tiles li`, `.dirb`, `.pic`, `.tcard` as
  rounded cards with `--shadow`, `.sec-head` without the black rule and with a pill link.
- Home hero (`.hero.v2`): centred headline, pill search, shortcut chips, `.hstats` (four numbers), `.shot` (a framed window
  with today's jobs and `.scard` doors beside it), logos as pills. Do not put a `<nav>` inside the page body: the mobile
  menu styles catch it.
- New components must follow this look: cards with a 12–16px radius, one green accent, large type, a picture or a product
  view before text. `DESIGN_STUDY.md` describes the earlier direction; where they differ, this section wins.

## The look since 21 Dec 2026: the dial and the dots (home, search, lists, companies, job page, resume)

The owner, many times and last on 21 Dec 2026: a design like nobody else's, "a hundred years ahead", not one more white job board. The
idea every new block follows: time is drawn. What we know better than others is WHEN each job appeared and how long it has been open.

- `dial.py` draws it: `svg()` the 24-hour dial of the home page (96 quarters of an hour, a dot is a job or a round number of jobs),
  `life()` the ring of 60 dots on a job page (days open against how long the employer's jobs usually stay). `python3 dial.py` tests it.
  `assets/day.js` keeps the dial live: `/api/search?list=1&hours=1` (serve.py `send_day`, search_engine.py `day`, 96 counts, kept 45 s),
  and an hour picked on it lists its jobs with `seen=<start second>` (one job a company, desk work and logos first). A job counts as new
  only when its employer posted it in the last three days (`NEWS`), so the old list of a company just added is not "new jobs". The field
  `fs` must be in the index (`has("fs")`): until the first load after a deploy both answer 503 and the page keeps what the build drew.
- Home (`.dy`): the words and the search beside the dial, the window of seven jobs right under them, four doors, four numbers, logos.
  The fields are one list (`home_fields`, `.flds`) with dots (`.fdots`), tech and office work first; a phone opens it with eight.
- Search (`.shero`, `.sx-*` at the end of style.css; app.js, fsel.js): the first job stands in the first screen, on a phone too. The
  heading says in words what was asked (`headline()` in app.js), the newest are broken by the hour (`.sx-hr`), the age of a job has a
  small clock face (`time[style*="--o"]::after`, one degree step a day), chosen filters are chips (`.achip`).
- Lists and company pages (`main.lp .lhead`): one head for all, `list_head()`: the trail and "Checked …", the heading with its numbers, the
  last 14 days as dots (`day_dots()`, `day_strip()`), then the email form and "Save this list" in one line. `day_rows()` breaks the list by
  the same days (`filed()` reads the clock `order()` sorts by, so the days never go back and forth), and a column leads to its day. One day
  far above the others does not flatten them: its column is cut, fades at the top and carries its number. `card(j, full=True)` adds the
  line "what the person does" (`duty()`, `search_engine.duties`): the duties of the posting first, a sentence about the work next, never
  a sentence about the company while there is another.
- Job page (`.jv`, `job_page`, `job_ring`): what, how much and how old in the first screen; pay in large type; Apply under the title.
- Resume (`resume_start.py`, resume.js, resume.css `.rbp`): the page opens with the job you want and a real sheet, then the workbench.
- A row without a logo shows the line icon of its field of work, not a letter: `ava()` in build.py, `avatar()` in site.js, one file of
  icons `/fields.svg` (`fields_svg()`, from `ICON` and `SLUG_ICON`). A new category of jobs needs an entry in `SLUG_ICON`; when a drawing
  changes, raise the number in `FIELDS_SVG` and in site.js `fieldIcon`.
- Directories (`main.dh .dhead`, `hub_head()` in build.py: /companies/, /salaries/, /categories/, /roles/, /locations/): one low panel with
  the heading, the numbers, a picture in dots drawn from the page's own counts and the box to type into in its foot; the list starts right
  under it. Pictures: `beat()` (jobs by day), `pay_land()` (a column for every $10,000), `field_rows()`, `world_pic()` (`geo_cities.WORLD`).
  `pay_dots()` with `pay_axis()` is the pay of a table row on one axis for the whole table; at 900 px and under the row is a card.
- Every other page: `.khero` / `.phero`, styled once at the end of style.css; `frame_first()` puts a bare heading into the same block.
- A headline's green end (`.hl`, `h2.tw b`) is the owner's wish of 27 Nov: keep it, and never let it split a name (`two_weight()`).
- Do not put a `<nav>` inside the page body, and do not add boxes above the first job of a list (check.py counts them).

## Which field and which kind of work a job belongs to (21 Dec 2026)

- `collect.CATS` gives the first answer and must not change (any change of the rules in collect.py makes the collector read every job again).
  Mend a field in build.py: `FIELD_FIX`, then `FIELD_MORE`, one row `(the field it belongs to, pattern, exceptions or None, (the fields it
  stands in,))`, and add the title to the table of checks under it. A rule must not send a job back to where another rule took it from.
  Look at a title on the live search before a rule takes it out of Other (22 Dec 2026): "DSP" is a direct support professional in
  care homes but a demand-side platform in advertising, a "Practice Manager" runs a clinic or an IT practice or a law firm's group,
  "JD Associate" is a JD Sports store job or a lawyer. Each such rule carries its exceptions and a checked title for each side.
- Kinds of work: `roles_info.MORE_ROLES` holds the pattern of a title, `roles_info.ROLE_NOT` the titles that hold the word and are other work.
  Both also run in the browser on /for-you/ (`role_js()`), so use only what JavaScript understands: no `(?i:…)`, no possessive repeats.
  Put `\b` before a short word: `it manager` was found inside "credit manager".
- Skills: `collect.tags_of` gives them, and a change there changes RULES. A skill a kind of work cannot use is mended when the records are read:
  `build.mend_clearance` (a clearance the text does not ask for), `build.mend_practice_tags` (22 Dec 2026: a practitioner's posting loses
  `collect.TECH_ONLY`, "GPU programming", "Load testing", "Tax compliance", and "Instructional design" unless the title teaches; a surgeon's
  "hip, knee" was HIP, a cardiologist's stress test load testing, atrial flutter Flutter). `PRACTITIONER` names the work, `NOT_PRACTICE` the
  office, research, sales and technical titles that keep their skills. live.py calls it too for the jobs our server finds.
  `build.mend_hire_tags` (22 Dec 2026): Workday, SuccessFactors, UKG, BambooHR, ADP, Greenhouse and Lever stay a skill only where the title
  names work done in them (`HIRE_WORK`: HR, recruiting, payroll, finance, IT and systems work, analysts, engineers) or the employer makes such a
  system (`HIRE_MAKER`). A university's or hospital's posting names its hiring system in how to apply ("apply through the Workday system"),
  and `tags_of` read that as experience: 11,588 open jobs (nurses, teachers, custodians, operators) lost "Workday", 5,277 kept it.

## Resume examples (`resume_examples.py`, `/resume/examples/`)

- One page per live role (not the broad ones, not "-speaking"), built in `build.py` just before the guides. The example is an
  invented person and the page says so. `data/resume-examples.json` holds every example in the resume builder's own shape;
  `/resume/?example=<role>` loads it (it asks before replacing a resume already in the browser).
- Every role has its own entry in `ROLE`: title, plain skills, four lines. A new role without an entry gets its field's lines
  and the build prints a line about it: write the entry. `python3 resume_examples.py` checks the entries.
- A tool gets into a line only through a typed place (`{lang:Python}`, `{crm:the CRM}`): the first skill of that kind that
  postings for the role name, else the word after the colon. Putting the role's top tags into free places produced lines like
  "designed a housing in Python"; do not go back to that.
- The collector's tags are technical. For roles in `TECH` they lead the skills line and the chart. For other roles a tag
  mostly describes the employer, so only office tools (`OFFICE`) are counted and the page says postings name duties, not tools.

## Ideas not done yet

- Deploy `server/` to Cloudflare (owner's logins needed). Then: Plus (email alerts need an email service; AI resume tailoring, cover letters and interview prep with a monthly allowance per plan; the device sync endpoint already exists).
- More sources: other applicant tracking systems (Workable, SmartRecruiters, Recruitee, Teamtailor).
- Compare page (two skills or two companies side by side), monthly hiring report page.
- Mobile apps and a browser extension are planned by the owner after the site.

## Flags (owner's rule, 13 Nov 2026)

A country name in a list, tile, heading, table or job card is never printed without its flag. In `build.py`: `fl(code)` for an ISO code,
`pfl(slug)` for a place page (a city gets its country's flag, a region a globe), `path_fl(path)` for a link to `locations/…` or
`crypto/in/…`, `loc_flags(location)` for a job's location line. `tile()`, `listing()` headings, the salary `table()` and the crypto
directory add the flag by themselves from the path. In `site.js`: `flag(code)` and `flags(codes)`; row[24] of the job index holds the
country codes. Not in running prose and not in meta titles. Chrome on Windows cannot draw flags: `site.js` turns `i.fl` into a
two-letter badge (`.fl.cc`).

## Categories and icons (13 Nov 2026)

`collect.py` `CATS` has 18 categories plus Other. The six added on 13 Nov 2026 stand after the older ones on purpose, so a title that
already had a category keeps it. `classify(title, dept)` falls back to the employer's department (`DEPT_CATS`) when the title names no
field. Every category and every field on `/categories/` has an icon: `ICON` (drawings) and `SLUG_ICON` (slug to drawing) in `build.py`;
`tile()` and the directory block add it by themselves. A new category or field needs an entry in `SLUG_ICON` and in
`skills_info.CATEGORIES`.

## Hosting limit: gone (15 Nov 2026)

GitHub Pages' 1 GB limit held the site back until 14 Nov 2026 (one job cost about 30 KB of pages). The site is now served by our own
server from the job records (`data/jobs.db`), GitHub Pages only holds the redirects from the old address, and the workflow's step
"Check the site fits the hosting limit" (and its rebuild with `HRN_PAGE_CAP=1`) was removed on 15 Nov 2026. `LIST_PAGES` stays at
one page a list by the owner's choice of 14 Nov, not for size. Every board of `sources_candidates.json` that still answers is now
read: 2,994 in `sources_more.json` since 14 Nov and the remaining 608 since 15 Nov (entries with `"added": "2026-11-15"`; 25 were
left out as companies already read under another board or name).

## Sources and hiring systems (15 Nov 2026)

- `collect.fetch_feed` reads Greenhouse, Lever, Ashby, Workable (the careers widget's feed, one request a board, with the text),
  Recruitee (`/api/offers/`), Teamtailor (`/jobs.rss`), Personio (`/xml?language=en`), Workday (the `cxs` JSON of the careers site:
  20 postings a request, then one request per new posting for its text, at most `DETAILS` a board a read) and SmartRecruiters (the
  Posting API, same two steps). Tokens: Workday `<tenant>.<wdN>/<site>`; Teamtailor and Personio a subdomain or a whole host.
- `sources_ats.json` lists the boards on the newer systems (made by `discover_ats.py`, which verifies each board with the same
  `fetch_feed`; `--names` names Workday and Personio boards again). It and `sources_more.json` are read in turn by the hourly run
  (`collect.ROTATING`, `HRN_ROTATE`: every 4 hours; Workday and SmartRecruiters, `collect.SLOW_ATS`, every 8); `live.py` reads every
  file every hour. A new Workday board enters the hourly record `DETAILS` (40) postings per read, newest first; `live.py` reads the
  text of at most 5 new postings per board and read (`HRN_LIVE_DETAILS`), so it shows fresh jobs and leaves the backlog to the run.
- `"hold": true` on a board: verified but not read by `collect.py` or `live.py`. On 15 Nov 2026 the 328 Workday boards with more
  than 200 jobs (192,000 jobs) were put on hold, except 25 large shift-work employers: the hourly build costs about 3.8 ms per job
  record in GitHub Actions, and with them the run would no longer fit in its 45 minutes. Lift holds once the build runs on the
  server or is incremental (`ATS_REPORT.md`).
- No SmartRecruiters board is listed: `api.smartrecruiters.com/robots.txt` allows only LinkedIn's crawler. The fetcher is there for
  the day SmartRecruiters agrees. Workday boards are kept only where the tenant's robots.txt lets crawlers in.
- Only English postings are kept from the newer systems (`collect.english`, checked before a posting is parsed).
- Speed: a run no longer parses every posting. Each record keeps a fingerprint of the feed's data (`"h"`), and an unchanged posting
  keeps its record (`reuse` in `collect.main`); a change to `collect.py` changes every fingerprint once (`RULES`). What is parsed is
  parsed in one worker process per CPU (`collect.PARSE`). `live.py` skips postings the site already has (`Live.skip_known`).
- `own_sites.py` and `own_sites.json` (23 Dec 2026): for 96 employers on Workday their own careers site is asked too, while `collect.py` reads the
  boards: the sitemap names every open posting with Workday's number, the posting's own page answers 404 or 410 once it is closed, and the sites on
  Phenom show the whole text, so new postings are read there. Only what robots.txt leaves open; the Phenom sites share one pace (`Gate`, one request
  in 0.7 s: at eight a second they all refused) and are left alone after three refusals. Where an address says nothing (`"jobs"`: Radancy,
  Target and others, 27 employers) each posting's page is read once for the number it names, kept in `data/own_sites_pages.json` (actions/cache);
  the first full reading takes about seven runs and nothing closes there before 98% is read. A company whose Workday board was read whole in the same run
  is skipped. `"off": true` on an entry takes it out. `HRN_OWN_SITES=0` turns it off, `HRN_OWN_MINUTES` (35) limits it.
- Politeness per system: `collect.ATS_LIMIT` (boards at once) and `collect.ATS_GAP` (seconds between requests; per tenant on Workday).

## Job markup rules (14 Nov 2026)

- 24 Dec 2026: `validThrough` is written only when the posting names its last day, or the job was not found on its employer's list for a week
  (that day + 30). Before that day: every open job's JobPosting had `validThrough` = today + 30 days (`VALID_TO`); the site is rebuilt hourly and a closed job loses
  its markup, so the date is always in the future while the job is open.
- A remote job gets `applicantLocationRequirements` from the countries its location names, or from a region word through
  `REGION_LANDS` ("EMEA", "Europe", "North America", "APAC", "LATAM"). A remote job that names no country and no region
  ("Remote", "Global", "Worldwide") gets NO markup at all (`mark_ok`): never guess a country. Its page is still indexed.
- Location parts like "Remote" or "EMEA" are not written as a Place address (`NOT_A_PLACE`).
- Pay read as a bonus (build.pay_bonus_mend, 22 Dec 2026): bonus_as_pay() needs the posting's text, which the build holds for 14 days after posting only (collect.DESC_SINCE). Its answer is remembered in data/pay_bonus.json (Actions cache paybonus-, update.yml) and applied when the text is gone; the server's job pages read the whole text from texts.db and decide alone. Seed: PAY_BONUS_SEED.
- Remote or not (main(), 22 Dec 2026): a title that states the arrangement wins over the hiring system's "Remote" and over its
  location line (`title_says_hybrid`: "(Hybrid)", "- Hybrid", "[Hybrid-Providence-US]"; `title_says_onsite`: "(On-Site)", "- Onsite"),
  then the posting's text (`collect.says_hybrid`, `collect.says_onsite`). A technology ("Hybrid Cloud") or a choice ("Hybrid or
  Remote", "Hybrid/Remote") is no statement (`WORK_CHOICE`). A job that is no longer remote is no longer work from anywhere.
- Search Console's JobPosting warnings (22 Nov 2026: postalCode, streetAddress, addressRegion, baseSalary, employmentType) are answered only with
  what the posting states: `pay_ld()` (any stated pay, its currency and unit; never `EST`), `etype_ld()` (the feed, the title, a label in the text,
  or "full-time" with no other kind of work named), `abroad_addr()` ("City, Region, Country"), `us_street_addr()` (a US place written with a ZIP).
  No hiring system's feed gives a street or ZIP, so those two warnings stay on most pages; never fill them from a map or a company's head office.
- No section heading is just "Questions": write what the questions are about (the owner's standard: every H2 carries a key or a
  real question).
- The XML feed for job search engines (`job_feed.py`, 26 Nov 2026, documented on /feeds/#xml) takes its description, places and kind
  of work from the same functions as the job page (`page_desc()`, `job_addresses()`, `etype_ld()`): change those and both change. Files
  of 50,000 jobs (`feeds/jobs-N.xml` and `.xml.gz`), `feeds/index.xml`, and `feeds/jobs.xml` = part 1. On the full record it is several
  GB and a few minutes of the build: keep the per-job work cheap (word tests before patterns) and never build a part in memory.
  `python3 job_feed.py --test` must pass; check.py reads every file back. The build has the full text only of postings of the last
  14 days (collect.DESC_SINCE): 177,665 of 777,901 open jobs on 26 Nov 2026. The rest have their text only in the server's texts.db.



## Accounts, job alerts and employer posting on our own server (15 Nov 2026, `server/`, 1,159 tests, not installed yet)

- The owner: "we need to collect a database of employers and users". `server/prod.mjs` runs `src/worker.js` on Node 22 on the Hostinger
  server (127.0.0.1:8787, service `hrn-api`, user `hrnapi`, code `/opt/hrn-api`, database `/var/lib/hrn-api/api.db`, settings and secrets
  in `/etc/hrn-api/api.env`; never under `/srv/hrn`, which the user `hrn` owns and could swap things in).
  `server/hosting/api-setup.sh` installs or updates it; the steps, the owner's password command and the way back are in `HOSTING.md`
  ("The API on the same server"). It replaces the Cloudflare plan; the worker still runs on Cloudflare if ever wanted.
- Payments stay off until `PAYMENTS_LIVE=1` is in `api.env` (the owner, last). `PAY_MODE=test` is refused on the server.
- Mail: `server/src/mail.js`, an SMTP client written on `node:tls` (no packages) for smtp.beget.com:465 from support@: daily cap
  (`MAIL_DAILY_CAP`, alerts stop at 80%), retries, a log without subjects or texts. The mailbox password is typed by the owner on the
  server (`api-secret.sh SMTP_PASS`); never ask for it, never write it anywhere.
- Job alerts (`server/src/alerts.js`, `server/alerts.mjs`, `hrn-alerts.timer` hourly): double opt-in, at most 20 jobs a letter, one-click
  unsubscribe (RFC 8058 headers), no images or tracking, matching the search page's own filters against `data/jobs.db`. The form is
  `alert_form()` in `build.py` (search, category and location pages) and a small block at the end of `assets/site.js`; it is shown only when
  `config.json` `api_url` is set. Keep the form small: its look belongs to the design work, its rules to `server/`. A list whose own
  filter the alert server does not know (/entry-level/, /internships/, /part-time/ ...) gets words only its jobs carry: `LIST_WORDS`,
  with how they were measured. /contract/, /government-jobs/, /startup-jobs/ and /hybrid/ have no such words and no form.
- Employers: before a job is posted the worker asks `serve.py`'s `/api/check-duplicate`; a duplicate is refused with where it is and an
  offer to claim the company page. "Claim your company page" (`/api/claims`) verifies at once when `logos.json` knows the company's site
  and it is the account's domain, otherwise the owner decides (`/api/admin/claims`). Claimed companies get views and clicks per job page.
- `/privacy/` and `/terms/` have sections for alerts and accounts that appear in the same build as the forms (`api_on` in `build.py`).
  If the server starts keeping anything new, the privacy page must say it in the same change.
- The resume database (`/api/talent/...`, off until `TALENT_DB=on`): opt-in only, with the exact consent line stored; employers see no
  name or contacts until the person accepts their request; delete is immediate and total. Never fill it from anywhere but the person's
  own tick (no imports from other sites). Its privacy and /promise/ text switch on with `"talent_db": true` in `config.json`.
- The site's pages do not call `/api/public/hit` yet, and the account page has no claim form or stats yet: `server/README.md` lists what
  each page needs.

## Owner's standing rules found by the full message audit (14 Nov 2026, `MESSAGES_AUDIT.md`)

- "Не спрашивай, стоит ли внедрять, просто внедряй" (said 3 times): implement without asking anything that needs no account,
  money, password or message sent in his name.
- He does nothing himself ("ты продаёшь, а не я"): list only the steps that can be done solely in his name, each with minutes.
- One site, not a network of sites, and no other niches until this one earns (his own "не хотел бы распыляться", 12 Nov).
- Most repeated across his 140 messages: the domain (14 times), "do not stop" (11), world-class design (about 11), "take the best
  from every site" (9), first place in Google (7). Read `MESSAGES_AUDIT.md` before planning a run.

## Jobs map (14 Nov 2026)

`/map/` is built in `build.py` (search for "The jobs map"), drawn by `assets/map.js` with MapLibre GL 4.7.1 from unpkg and the free
OpenFreeMap "positron" style. `data/map.json`: `c` = cities `[key, name, country, lat, lng, address of its list]`, `n` = open jobs
per city, `ix` = city of each row of `data/index.json` (same `order(active)`; -1 when the location names no city we know). City
positions live in `geo_cities.py` (run it to check them); ambiguous names (Cambridge, Newark, Lancaster…) are left out on purpose.
The dots appear on `style.load` from `n`; the job index loads after, for search and the city panel. The city list under the map is
plain HTML, so the page is readable without the map.

## Content pages copied from the Rezi study (14 Nov 2026)

- `/resignation-letters/` from `resignation_pages.py` (18 situations) and `/resume-words/` from `resume_words.py` (19 verbs). Both
  modules have a `test()`: run them after any edit. Texts are written for this site; example resume lines are invented, never taken
  from a real resume. New entries need the same fields and must pass the test.
- Job pages link to `/tools/resume-match/?job=<slug>`; the tool reads the posting from the job page in the browser.

## Employer and career-change pages, comparisons (14 Nov 2026)

- `/cover-letter-examples/`, `/job-descriptions/`, `/how-to-become/` are built in `build.py` from `rex_data` (the resume examples) and
  today's postings of each role; every figure on them is counted at build time. Job description templates are written for this
  site; never paste text from a posting into them.
- `/vs/` reads `compare_sites.py`: every fact about another site carries a tagged source `(fact, url, date read)`; a site with fewer
  than 4 sourced rows gets no page. Re-check the facts (prices change) before relying on them; `NOT_SOURCED` lists the gaps.
- `compare_tools.py` (26 Nov 2026) holds the other products beside two of our tools: AI interview practice tools on `/interview-practice/`
  and cover letter generators on `/tools/cover-letter/`. Every cell was read on the product's own pages on `READ` (the page shows the
  date and the addresses under each name); a product with fewer than 4 stated cells gets no row; where a product's own pages
  disagree the cell says both. Our row is written in build.py / tools_pages.py from what our code does. Re-read before relying on it.
- `trade_training.py` (26 Nov 2026): the training route, typical education, license and 2025 median pay of ten trades, from the BLS
  Occupational Outlook Handbook, for the table on `/jobs-that-pay/25-an-hour/`; the open postings and their pay are counted at build.

## Glossary and the checker (14 Nov 2026)

- `/glossary/` is built from `glossary_terms.py` (run it to test). Each term: definition, what to do, links (all must exist on the
  site), and an optional figure from `gfig` in `build.py`. The index keeps the old `#anchor` ids.
- Read the whole output of `check.py`, not only a count of "FAIL": broken internal links are reported per template as
  "broken internal link: N". On 14 Nov 17 of them went out unnoticed for a few hours.
- Anything that runs a regex over the full text of postings must read each posting once (see `iq_hit` in `build.py`): a loop
  of 140 roles x 7,000 descriptions x 20 patterns added 10 minutes to the build.
- `/interview-questions/` and `/how-to-hire/` exist for every role with a resume example and 20 open postings, the same set
  as the job description templates. Role pages link all of them in the "Prepare" row only under that condition.

## Resume builder data, closing statistics, the lifespan study (14 Nov 2026, evening)

- Several resumes: the open one stays in `hrn_resume` (other pages read it); the others wait in `hrn_resume_set`
  (`{cur, items: [{id, label, data, jd}]}`; the current item carries no `data`). An example or an import never replaces a resume in
  progress: it opens as a new item. New sections `proj`, `cert`, `lang` are lists; `fill()` in `assets/resume.js` repairs old or
  damaged values. JSON Resume in and out is `HRNT.toJsonResume` / `HRNT.fromJsonResume` (tested in `tools_test.js`).
- A whole job board that empties in one run is a move to another hiring system, not filled jobs (Shield AI, Lever → Ashby, 13 Nov:
  673 postings). `build.py` (`MOVED`) leaves such closings out of `survival.json` and every closing figure; `collect.py` lists them
  as `emptied` in `data/stats.json` and `/status/` shows them. When one appears, find the company's new board and update the source.
- `/how-long-job-postings-stay-open/` states measured counts first; the estimate's reach grows with the record (`reach`: 30 days
  while the record is under 30 days, 90 under 90, then 180) and says "early" for the first two weeks. Do not show longer horizons
  sooner: on 14 Nov three days of closings projected 2% of postings alive at 180 days while 33% of open jobs were over 90 days old.

## The brand (15 Nov 2026; `brand.py`, `/brand/`, `/brand/directions/`, `/media-kit/`)

- Owner: "a corporate design of our own, like Indeed". Direction in use: **Evergreen** (key `green` in `brand.py`): the site's own
  green. Persimmon (orange-red) was applied for a few hours on 15 Nov and rejected by the owner ("the site is green, why is the brand
  red?"): never bring red or orange back as the brand colour; the orange `--viz-2` stays only in charts. Mark: a clock at 17 past the
  hour (the minute the hourly run reads the careers pages). Type: Schibsted Grotesk (headlines), Public Sans (text and numbers,
  `font-variant-numeric: tabular-nums`), JetBrains Mono only for code (`--code`). Inter stays only for the resume paper and its
  templates. All fonts OFL, self-hosted, from Fontsource. Buttons are ink on light pages and paper on dark pages; green is the
  marker under words, the line under links and the mark, never a large fill or a green block on black.
- `brand.py` holds the directions (Evergreen in use; Persimmon, Berry, Brick and sand as alternatives) and draws every logo file into `assets/brand/` with the
  letters as outlines (`python3 brand.py`, needs `pip install fonttools brotli`; `--test` checks contrast without packages). To
  switch direction: set `"applied"` in `brand.py`, update the tokens in `assets/style.css` (search "--brand"), run `python3 brand.py`
  and `python3 og.py`. The build only copies `assets/brand/`.
- Tokens: `--brand` (the mark), `--ac` (buttons, link lines), `--ac-ink` (text on `--ac`), `--btn` (the dark button; light in dark
  mode), `--hl` (tint under one phrase). No large coloured areas: the brand colour marks the one thing that matters.
- Media kit pictures (`assets/brand/screen-*.jpg`, `banner-*.png`, the 96 px PNG mark for email signatures) are made with
  Playwright from the built site; redo them after a visible change of the home, search or resume builder pages.
- Email addresses: plain `mailto:` links through the department helper in `build.py` (`MAIL`); Cloudflare hides them from scrapers.
- How often pages are read: since 26 Nov 2026 the copy says the schedule ("around the clock", `EVERY`) and the measure (`CHECK_LINE`,
  from FACTS), never "every hour": see "The honest promise" near the top.

## Build speed, company lists, the collector on the server (17 Nov 2026)

- **Where a build's time goes.** `build.py` ends with a line `slowest stages: …` (the `lap()` calls stand before the commented
  blocks of `main()`; a stage runs until the next `lap`). Read it in the GitHub log of a run on the full record (220,000 jobs):
  the local record is a fifth of it and hides what grows with jobs times roles or places. On GitHub the same build varies by up to
  1.7 times between runs (different machines): compare the "Check pages" step of the same run before judging a change.
- **Cheap tests before expensive ones** (all four passes of 17 Nov, the build went from about 10 minutes to 2.5 locally):
  `rx_needs(pattern)` reads a regex and returns the words a text must have for it to match; `role_slugs()` runs a role rule only
  on titles that have them; `rx_skip([regexes])` does the same for regexes that read whole descriptions (`have(text)`, then
  `may[i](have)`); `same_case` / `low_of` say when lower-casing is not safe (ı, ſ, Greek) and then nothing is skipped.
  `by_place(js)` and `by_kind(js)` sort a page's jobs into places and kinds of work in one pass; `HUB["job_roles"]` is job id ->
  role slugs. When adding a page family, never write "for every role: the jobs of this page that are in the role".
- **How such a change is checked:** the result must be the same pages. Keep a fingerprint of every built page except job pages
  with clock times taken out, build again, compare; the few pages that differ should all hold one posting whose age ("6 days ago")
  changed between the two builds. For matching rules, compare with the plain way on every title or description of the record.
- **Company lists** (`/companies/sp-500/`, `/nasdaq-100/`, `/unicorns/`, `/y-combinator/`): who is in a list is in
  `company_lists.json` (from Wikipedia, CC BY-SA 4.0, credited on the page with the date read; matched to our company names by
  hand, name-only look-alikes removed: Co–Star is not CoStar Group, Flex is not Flex Ltd.). A new list is an entry there plus a
  tuple in `CO_LISTS`; a page is built when 5 of its companies have open jobs. Fortune's and Forbes' rankings are their own
  work: do not copy them.
- **Boards on hold** (`"hold": true` in `sources_ats.json`): 254 large Workday boards, 143,733 jobs. 74 well-known ones were
  released on 17 Nov (`"lifted"`). Release more only after reading the stage line of a run on the full record, and watch the
  memory of `hrn-live` on the server (1.9 GB of its 3 GB limit at 216,000 jobs; the server also runs another site).
- **`live.py`**: reads the jobs employers posted in the account every 2 minutes (`direct`), reopens a job it had closed when the
  board lists it again (`reopen`), does not close closed jobs again after a new record, and reads 15 texts a board on each pass
  (Workday, SmartRecruiters). It restarts by itself when the upload brings new code.
- **The workflow**: a push builds from the saved jobs unless they are more than three hours old (`STALE`), then it collects too.
- **Memory of the run** (22 Nov 2026): GitHub's runner has 16 GB. When it runs out, the step ends with exit 143 or "The operation was
  canceled" and no message. At 1.95 GB of `data/jobs.json` the old one-string save in `collect.py` did that every run; `save_db` streams it.
  Never build the whole database as one string or one list of pieces (`json.dumps(db)`) in `collect.py` or `build.py`.
  GitHub starts scheduled runs 4 or 5 times a day whatever the cron lines say. A lasting fix needs a GitHub token on the server
  to start runs from there, and that is a secret only the owner can create and type in.
- **`views.py`** (on the server: `sudo python3 /srv/hrn/app/views.py 14`): how many times people, not robots, opened each
  company's job pages, from the nginx log. Nothing new is recorded about visitors. On 17 Nov: 290 opens by people in 4 days against
  341,813 requests by robots (GPTBot, ClaudeBot, Amazonbot), and Googlebot had only just found the home page: Search Console is
  the owner's decision to do last, do not push it.
- **Tools' result board** is a light card that follows the theme (`.tl-board` in `assets/tools.css`): no green type on black
  anywhere; the owner dislikes it.

## The page server under load (27 Nov 2026, after the outage of 26 Nov)

- What happened on 26 Nov, 06:50-08:09 UTC (journal of hrn-site, nginx's hrn.error.log and access log, read only): a crawler spread over
  about 200,000 addresses with browser user agents asked for job pages, half of them without the trailing slash, about 400 a second at
  07:00. serve.py started a thread per connection, all queued on the one page lock, Python's listen backlog was 5, and by 07:00 nginx had
  used its 768 worker connections ("768 worker_connections are not enough", 75,000 times in ten minutes), then "upstream timed out while
  connecting" until serve.py was restarted at 08:09 (it had used 45 of a possible 57 CPU minutes and stood at its 1 GB memory limit).
  /api/search failed with it: it waited for the same lock for the records of its results. The 503 "search is being reloaded" of 07:00-07:25
  was not a reload (no index was loaded then): ready() answered no for a minute whenever one look at OpenSearch took over a second.
- Now (serve.py, records.py; nothing on the server's configuration changed):
  - `serve.Server`: at most 128 requests at once (`HRN_MAX_REQUESTS`) and at most 24 job pages (`HRN_JOB_PAGES`); more are answered at
    once with 503 and Retry-After, so nginx serves its kept copy of a job page and a crawler slows down. The listen backlog is 512.
    Every 10 minutes with anything to say, a log line: connections refused, answered busy, job pages from the copy kept and drawn.
  - `records.Store`: only the drawing of a page takes the page lock (`Guard`, 5 s at most). Rows are read through `Readers`, pooled
    read-only connections with no lock: a search, the records it names, the row of a page, /api/latest. A new records file is read in
    the background (`Store._load`) while the old one answers, then swapped under the lock in well under a millisecond.
  - `records.Pages`: finished job pages for 90 s, at most 24 MB, by slug and records file; nginx keeps copies only per exact address.
    The response header `X-Render` says "kept" or the milliseconds the page took to draw: `curl -sI https://jobseveryhour.com/job/<slug>/?x=1`.
  - Drawing a job page: 3.6-4.6 ms before, 1.4-1.7 ms after on the Mac (1,000 pages of data/jobs.db, `build._cut_css` no longer joins
    every word of site.js to each page's set of classes; the stylesheet in the page is byte for byte the same).
  - 23 Dec 2026: `serve.py` keeps no duplicate index any more (the next line is history): `dedupe.Lookup` reads the company's jobs from `data/jobs.db` when an employer posts a job, and finds the same apply link through the table `links` (`records.py`). The index had grown to most of the 1.5 GB limit, and the kernel stopped the program two to four times a day (`journalctl -u hrn-site | grep OOM`).
  - The duplicate index (`/api/check-duplicate`) is let go before the next one is built after an upload (it answers 503 for those seconds),
    so two are never in memory at once.
  - Search (`search_engine.ready`, `fit`): a failed or slow look keeps the last answer; an index of an older version answers with the
    filters it has until the new one is loaded; and `/api/search?list=1` sends the last answer to the same search (up to 30 minutes
    old, header `X-Stale`) when the engine fails, instead of a 503.
- Load test on the Mac (records of 37,575 jobs, 600 requests a second for 15 s, each to another job page, one search every 0.25 s):
  before, 285 pages a second at 3.4 s each (p50; 4.3 s at most), 3,836 connections reset, 23 of 60 searches failed and the rest took 3.4 s;
  after, 321 pages a second at 0.12 s (0.21 s at most), the other 4,081 answered 503 at once, no connection failed, all 60 searches
  answered in 0.07 s (0.17 s at most). At 150 a second: 90% of pages within 1.13 s before, within 0.01 s after.
- What would need the owner's yes on the server (not done): nginx `worker_connections` above 768 and `LimitNOFILE` for hrn-site above 1,024;
  `proxy_cache_use_stale ... updating` and `proxy_cache_background_update on` for /job/ (a kept copy while the next one is drawn); a
  redirect of /job/<slug> to /job/<slug>/ in nginx itself (half the crawler's requests went to serve.py only for that); `limit_conn`
  per address; a second serve.py process behind nginx (`upstream` with two ports).
- Cloudflare caching of /job/ (owner's yes, 9 Dec 2026): Caching → Cache Rules, rule "Job pages: 5 min", URI Full wildcard
  `https://jobseveryhour.com/job/*`, Eligible for cache, Edge TTL "use cache-control header if present, bypass cache if not", Browser TTL
  "respect origin". So a job page is kept as long as serve.py says (`public, max-age=300`); a 404 and a 503 (no header or `no-store`)
  are never kept, nor any other path. Without the Browser TTL setting Cloudflare raised the visitor's copy to 4 hours (`max-age=14400`).
  Check: two `curl -sI` of one job page give `cf-cache-status: MISS` then `HIT`; `?x=1` is a separate cache entry. A changed page
  shows within 5 minutes; to see one at once, Caching → Configuration → Purge cache → Custom purge with the URL.

## The server on 18 Nov 2026: an outage from outside, and the page service's memory

- 02:55 to 03:17 UTC the site answered 522. The virtual machine was cut off and started again from outside: the journal of the previous
  boot ends mid-work with no shutdown lines and no out-of-memory kill, memory stood at 60% and load at 1 to 2. Every service came back by
  itself. When this happens again: check `uptime`, `last -x | grep boot`, `journalctl -b -1 | tail` before suspecting our own programs.
- `hrn-site` (serve.py) has `MemoryMax=1G`. It held up to four whole records for every company and field (about 100,000 at 225,000 jobs)
  and stood at the limit; systemd killed and restarted it about five times a day, mostly at uploads. Since 18 Nov those records are read
  on demand (`records.Cards`). If the count of jobs doubles, look at its memory again: `systemctl show hrn-site -p MemoryCurrent` and
  `grep -E "^(anon|file) " /sys/fs/cgroup/system.slice/hrn-site.service/memory.stat`.
- `hrn-live` stands at about 1.9 GB of its own memory (limit 3 GB) with 1,479 boards. The server has 7.9 GB and no swap. Lifting the hold
  from more boards must be done in parts with this figure watched.
- Search and AI answers check: the working notes are in `SERP_AI_CHECK.md` (queries, what Google, Bing and Claude's search show, the gap
  for each page). A helper's gap list is a lead, not a fact: several named things our pages already had. Check each against the page.
- For the cloud run: content gaps from `SERP_AI_CHECK.md` that need no template change and suit one run each (check the page first, as always):
  (1) `builders_check.py`: add Teal, Canva, Adobe Express, Zety, MyPerfectResume and Resume-Now, each from its own pricing or help pages, the way
  the first eleven were read; (2) more interview questions with a model answer for the most common roles (SQL, statistics, business cases for
  analysts; the first results carry 50 to 80, we carry 26); (3) resume example variants (junior, senior) for the largest roles.
  Template changes for the other gaps are made in the main session: leave `build.py`'s list, company and place templates alone.


## Who runs the site, the press page, the Ghost Jobs Index, employers (27 Nov 2026, track 5)

- The founder's public name is `FOUNDER` in build.py ("Adam Shanin", the owner's choice; no photo, the owner said none). About,
  /terms/, /privacy/, /press/, the editorial policy and llms.txt name him. Do not write "a small team".
- One Organization markup: `org_json(description)` (the @id `ORG_ID`, founder, foundingDate, contact points, `ORG_SAME_AS`). Every
  profile in `ORG_SAME_AS` was opened and answered on 27 Nov 2026; add one only after it answers (LinkedIn and G2 refuse plain
  requests with 403: open them in a browser). Crunchbase has no profile yet.
- `LEGAL_DATE` is the "Effective" date of /terms/ and /privacy/: change it when their substance changes, not with every build.
- `FACTS` also holds `open_90d`, `dated_open`, `undated_open`, `open_90d_pct`: open postings older than 90 days by the employer's own
  date; a posting without a date or with only its iCIMS "last changed" day (`posted_from == "lastmod"`) is left out and counted apart.
  /ghost-jobs/, /how-long-job-postings-stay-open/, /press/ and llms.txt use it. /ghost-jobs/ also writes data/ghost-jobs.csv and
  data/ghost-jobs-employers.csv (Dataset markup); it is the one page for "what share of postings are ghost jobs".
- The footer's line and the header's Find jobs card say "around the clock" with `FACTS["checked_24h_pct"]` (nav `data-c`, read by
  site.js; records.py carries FACTS into job pages). check.py's "header and footer" fails on "every hour" there and in site.js.
- Employers: buttons that post a job go to `/account/?as=employer#post`; company pages link `/account/?as=employer&claim=<name>#company`
  (account.js fills the claim form). The company names for the account's fields are /data/company-names.json, fetched on demand.
  While `payments_live` is not set in config.json, every paid product says "Not on sale yet: payments are not switched on".
  /for-employers/, /employers/ and /hire/ are hand-over pages to /post-a-job/; server/hosting/nginx-hrn.conf has real 301s for them,
  which apply only after the owner deploys the server config.

## Resume templates and the builder's Design half (27 Nov 2026)

- The templates are one list in two places that must agree: `assets/resume.js` (`TPLS`, `TPL_NAMES`) and `resume_templates.py`
  (`TEMPLATES`, with the invented person of each in `PEOPLE`); `resume_templates.test()` runs in the build and fails it when they differ.
  The look of every template is `assets/resume.css` only (the builder, `/resume-templates/` and `/resume-templates/<id>/` load it);
  `resume_templates.sheet_html()` writes the same markup as `resume.js` `sheetHtml()`, except that on the static pages the name and the
  section titles are `<p class="pv-name">` / `<p class="pv-h">` instead of h2/h3, so the pages keep one heading outline.
- Sizes on the sheet are multiples of `--fs` (the Text size control sets it); colours use `--tac` (template) and `--uac` (the visitor's).
- The preview is a real page (`PAPER` in resume.js: Letter 816x1056 or A4 794x1123 CSS px, 48 px margins) zoomed to the column; the PDF
  gets the same through an injected `@page` rule. `#rb-preview` must keep `top:0` (style.css still gives it `top:76px` for sticky).
- Target-title suggestions read `data/role-skills.json` and `data/resume-examples.json`; numbers in the example lines become `[number]`.
- "Save this resume to My jobs" calls `HRN.cvSave` (site.js, `hrn_resumes`) with the id `rb-<resume id>`, so saving again updates it.
- No view counts or "most popular" badges on the templates: nothing counts views. Item 6 of backlog/resume-cvmaker-brief.md (new job
  examples: medical assistant, police officer, bank teller...) needs new roles in roles_info.py first; not done.
- The pay line in the builder's check ("$180K a year: what jobs asking for your skills advertise ...") reads `data/salary-groups.json`
  (`{q, min, date, g}`, the salary checker's own file) through `HRNT.salaryGroup` in tools.js. It must not parse another page's HTML:
  until 22 Dec 2026 it looked for `tl-data` in /tools/salary-checker/, which had lost that block on 23 Nov, so the line was blank for a month.
- The free browser extension "Free Resume Builder & CV Maker - JobsEveryHour" is this builder, packed by `extension-resume/make_ext.py`
  from the live /resume/ page and this repo's assets/site.js, tools.js, resume.js and resume.css (store texts: extension-resume/LISTING.md).
  A change to those files reaches the extension only when it is rebuilt, VERSION raised and the zips uploaded again. Edge: store ID
  0RDCKBCV1G42, sent for review 22 Dec 2026; Firefox and Opera wait for the owner's sign-in; Chrome Web Store: the owner uploads the zip.
  Store pictures: store/promo.html?w=440&h=280 (any size) and store/builder-shot.html (src/builder.html with `<base href="../src/">` and
  store/shot.js), shot in headless Chrome at the exact size (`--window-size=1280,800 --screenshot`, a throwaway --user-data-dir).

## The Android app (27 Nov 2026)

- **What it is:** a Trusted Web Activity, package `com.jobseveryhour.app`, version 1.0.0 (code 1), made by the PWABuilder cloud packager
  (`https://pwabuilder-cloudapk.azurewebsites.net`, `POST /enqueuePackageJob` with the AndroidPackageOptions JSON, then `GET /getPackageJob`
  and `GET /downloadPackageZip` with `Authorization: Bearer <accessToken>` from the enqueue receipt; options are in pwa-builder/PWABuilder,
  `apps/pwabuilder-google-play/models/androidPackageOptions.ts`). Name "Jobs Every Hour", launcher name "JobsEveryHour", start URL `/`,
  status and navigation bar `#121110` (the manifest's theme_color), splash `#ffffff`, icon `/brand/icon-512.png`, fallback Custom Tabs,
  notifications off, minSdk 24. Shortcuts: Remote jobs, Jobs near me, Newest jobs, Resume builder.
- **The signing key** is on the owner's Mac only, in `~/.config/jobseveryhour/android/` (the keystore and the key info file with its
  passwords, alias `jobseveryhour`). Never in the repository. Losing it means a Galaxy Store update cannot be signed. The packager made
  its own passwords (the key info file is the one that counts). A new version: the same packager with `signingMode: "mine"`, the keystore
  as a `data:` base64 string and those passwords, a higher `appVersionCode`.
- **Certificate SHA-256:** `BA:6E:6E:7D:A1:E9:BA:34:DF:2E:67:04:27:47:E1:A9:4C:BB:34:37:9B:69:DD:2E:E8:8B:65:2B:7F:D7:C0:90` (not secret).
  It is in `config.json` `android_app.sha256`; `build.py` writes `/.well-known/assetlinks.json` from it and `check.py` fails the build if
  the file or the manifest's id, description, categories, shortcuts or screenshots go missing. When the app goes to Google Play, Play signs
  it with its own key: add that certificate's SHA-256 (Play Console, App signing) to the list, keep the current one.
- **Store screenshots** for the manifest are `assets/brand/app-*.jpg` (1080 x 1920, live pages on a 360 px phone). The 360 px header fix
  at the end of style.css came from them: at that width (most Galaxy phones) the menu button was cut by 3 px.
  examples: medical assistant, police officer, bank teller...) is done: eight roles added on 27 Nov 2026 (next section).

## Adding a role with all its pages (27 Nov 2026)

Done for medical assistant, police officer, bank teller, home health aide, patient care technician, preschool teacher, hair stylist and
sports coach.


- Count first on the full record, not the local one (the local data/jobs.json of 13 Nov has almost no non-tech jobs): `git fetch origin
  data`, then stream it without unpacking (`git show FETCH_HEAD:jobs.json.gz.NN | gunzip` into `jobsdb._records`) and keep the titles a
  wide word matches; run the role's rule on them with the build's own test (`NOT_TECH` for "nt" roles), read a random sample with the
  companies, and add a leading `^(?!...)` for the trades it catches ("Armed Patrol Officer", "Physical Therapist HHA", "3D Hair Artist").
  "Stylist" alone, "Patrol Officer" alone, "Clinical Assistant" and a bare "CMA" (certified medication aide) were left out on purpose.
- What one role needs, all keyed by its slug: the tuple in `roles_info.MORE_ROLES` (pattern, plural, plain line, "nt") and its slug in
  `FAMILIES` (the first family decides the field questions, see `not_roles` in interview_bank.SUBJECTS when the field's questions do not
  fit: bank-teller, police-officer, hair-stylist); the last word of its name in `PERSON_WORDS` if it is a person; titles it must take and
  leave in the assertion list after `role_hit` in build.py; then resume_examples_more.json, interview_more.json, become_more.json,
  role_more.json, salary_more.json, jd_more.json, hire_more.json in the shapes ai_fill.py writes (its `problems()`, `ib.problem()`,
  `bm_problems()` and `sec_problems()` check them), and the BLS occupation in bls_wages.py (OCC, ROLE, NOTE when the match is not exact).
- The texts of the eight were written by hand and read by a separate fact check (14 corrections). The home care overtime rule is in flux
  (the Labor Department paused enforcement for agencies and proposed an exemption in July 2025): re-check salary_more.json and
  become_more.json for home-health-aide when a final rule comes out.
- To see the pages locally, the build ran on the local record plus 3,010 open postings of the eight roles taken from the full record
  (data/jobs.json was a symlink to the main checkout's file: remove the link before writing a sample, never write through it).

## Eight more roles (2 Dec 2026)

certified-nursing-assistant, truck-driver, behavior-technician, substitute-teacher, phlebotomist, dental-assistant, social-worker and
respiratory-therapist, added the same way as the eight of 27 Nov (section above), with three differences:
- Titles were counted on the live search instead of the data branch: read-only `_search` on the server's OpenSearch for each wide word
  (active jobs, title and company only), then the rule run on those titles. Instructors, faculty and recruiters of a trade are kept out by
  `NOT_CLINICIAN + NOT_TEACHING` (roles_info.py); "Non-CDL" drivers, "RDA" chip engineers, behavioral health technicians, BCBAs and
  substitute bus drivers, nurses and aides are kept out by each rule and held by assertions in build.py.
- A name with an abbreviation in brackets ("Certified nursing assistant (CNA)", "Truck driver (CDL)", "Behavior technician (RBT)") puts
  the word people search into the titles; `roles_info.test()` reads the name without the bracket for its person check.
- The texts were written by four writers with their sources and read by a separate fact check each; rules that change soon are dated in
  the text: the NBRC exam change of January 2027 (respiratory therapist), RBT recertification moving to two years from 2026 on, Alaska's
  respiratory care licence law of 2026 still being put in place, the social work compact not yet issuing multistate licences, and FMCSA's
  English and non-domiciled CDL rules. Re-read those five in 2027. Behavior technicians have no BLS occupation, so bls_wages.ROLE leaves
  them out.

Second eight of 2 Dec 2026 (same way): licensed-practical-nurse, speech-language-pathologist, radiologic-technologist,
veterinary-technician (technicians and assistants together; BLS counts assistants apart, see bls_wages.NOTE), dental-hygienist,
security-officer, restaurant-server, bartender. Watch the "server" rule: it keeps out computer servers by a list of tech words
before it; a new tech phrase with "server" in it needs adding there. Re-read in 2027: the Praxis for SLPs moves to PSI as the National
Speech-Language Pathology Examination on 11 Jan 2027; the ASLP compact and the Nurse Licensure Compact keep adding states; the federal
deduction for qualified tips runs 2025 through 2028.

Third eight of 2 Dec 2026 (same way): cashier, forklift-operator, caregiver (personal care and home health aides; BLS counts them
together), surgical-technologist, sonographer, bus-driver (school and transit), special-education-teacher, lifeguard. Re-read in 2027:
the Labor Department's 2025 proposal on home care overtime (not final on 30 Nov 2026) and its enforcement bulletin FAB 2025-4; NBSTSA
continuing education moves into the NBSTSA account from 5 Jan 2027.

Fourth eight of 2 Dec 2026 (same way): emt-paramedic (BLS ROLE is EMTs 29-2042, paramedics in NOTE), restaurant-host (the rule keeps
out casino, party, podcast, event, home-provider, lab "host defense" and animal-shelter hosts; a new kind of "host" job needs adding
there), patient-access-representative (no BLS category; 43-4111 interviewers with a NOTE), assembler, stocker (keeps out stock trading,
stock plans, livestock and drywall stockers), dishwasher, carpenter, sterile-processing-technician (31-9093). Patient access and
sterile processing skip the bedside "Healthcare and science questions" set. Also: a how-to-become page with no beginner jobs says "the
Way In" instead of "0 Beginner Jobs" (live 2 Dec: only CISO). Re-read in 2027: the FDA Food Code 2026 adoption by states, NREMT's
2025 NCCP renewal model, the sterile processing laws (more states may add one).

Fifth eight of 2 Dec 2026 (same way): physical-therapist-assistant and occupational-therapy-assistant (PTAs and COTAs also still match
rehab-therapist; the COTA rule keeps out the Ohio transit company COTA), housekeeper (also matches janitor-cleaner; keeps out
supervisors, inspectors, locker room and casino count room attendants), medical-laboratory-scientist (BLS 29-2010, technologists and
technicians together; keeps out cath lab, research, histo and "MLS/Librarian"), teacher-assistant (keeps out university teaching
assistants and "teaching assistant professor"), tutor (keeps out "AI tutor" data-training gigs), childcare-worker (keeps out pet and dog
daycare; overlaps preschool-teacher on infant and toddler teachers), landscaper (keeps out landscape architects, designers, foremen and
managers). Re-read in 2027: CLIA personnel rule (CMS-3478-P proposed Oct 2026), the CMS therapy manual's private-practice supervision
wording, the PT and OT compacts, New York's teaching assistant certificates, the 2025 domestic service proposal.
Sixth eight of 2 Dec 2026 (same way): direct-support-professional (BLS ROLE 31-1120 with the caregivers, NOTE says DSPs have no
category of their own; the rule keeps out ad-tech and chip "DSP" titles, Amazon DSP drivers and supervisors), busser (bussers, food
runners, server assistants; keeps out bus drivers, monitors, parts and production runners; BLS 35-9011, tips not in it), interpreter
(also matches localization; keeps out seismic and log interpreters, ASL teachers, managers; BLS 27-3091), pet-groomer (keeps out snow,
terrain-park, car and aircraft groomers and salon managers; BLS 39-2021 animal caretakers), painter (house, commercial, industrial and
auto painters; keeps out estimators, foremen, artists, matte painters and a bank branch called Painters Mill; BLS 47-2141, NOTE says
factory and body-shop painters are counted apart), personal-trainer (personal trainers and group, Pilates and yoga instructors; keeps
out children's sports coaches, floor staff, equipment sales; BLS 39-9031), athletic-trainer (keeps out sports medicine physicians,
therapists and "ATC" HVAC titles; BLS 29-9091), dietary-aide (keeps out dietary cooks, managers, clerks; BLS 35-2021 food preparation
workers, the closest category). Re-read in 2027: the federal court interpreter exam dates, CCHI's CoreCHI changes, RID's certifications,
the AT Compact and state athletic trainer laws, New York's grooming dryer law, the FDA Food Code edition, state DSP training rules.

Seventh eight of 3 Dec 2026 (same way): dispatcher (truck, service, transit and 911 dispatchers; keeps out paramedic/EMT "911" titles,
Axon 911 engineers and sales, managers; aviation dispatch stays on aviation-operations; BLS 43-5032, NOTE gives 911 telecommunicators
43-5031 apart; in DESK_IN_HANDS_ON), valet (valets and parking attendants; keeps out shuttle drivers, parking enforcement, managers and
valet trash; BLS 53-6021, tips not in it), recreation-worker (recreation aides, activity assistants, camp counselors; keeps out recreation
therapists, lifeguards, managers and the military child and youth program assistants, who are childcare; BLS 39-9032), concierge
(hotel, residential, spa, corporate; keeps out concierge medicine physicians and nurses, CNAs, vacation sales, fraud and travel desks;
BLS 39-6012), pilot (helicopter, charter, corporate, air medical, airline pilots and named-jet captains; keeps out banquet, team, boat
and job captains, pilot plants, autonomous-pilot engineers, drone pilots and a Pilot Knob Road address; BLS 53-2012, NOTE gives airline
pilots 53-2011 apart), photographer (keeps out film directors of photography, camera operators, teachers; BLS 27-4021, self-employed not
counted), car-detailer (auto detailers, car wash attendants, lot and service porters; keeps out pharmaceutical detail reps, steel/BIM
detailers and building, kitchen and hotel porters; BLS 53-7061), pest-control-technician (keeps out sales, office and managers; BLS 37-2021).
Re-read in 2027: APCO and NENA standards, state 911 licensing, FAA Part 61/121/135 numbers, EPA applicator rule (40 CFR 171), state
pest boards, DOL Fact Sheet #76 when revised.

Eighth eight of 3 Dec 2026 (same way): registered-nurse (staff, charge, travel and per diem RNs; keeps out NPs, CRNAs, midwives, CNAs, RN-to-BSN
programs, directors, chief nursing officers and educators; LPN or RN titles count for both; BLS 29-1141, NOTE: NPs, CRNAs and midwives
apart; in HANDS_ON_MORE), physical-therapist (keeps out PTAs, aides, techs, clinic directors; "PT" alone only with a rehab word, since it
also means part time; BLS 29-1123), occupational-therapist (keeps out COTAs and truck driving "OTR" = over the road; BLS 29-1122),
veterinarian (DVMs and veterinary specialists; keeps out vet techs, assistants, receptionists and practice managers; BLS 29-1131, owners
not counted), dietitian (RD/RDN and nutritionists; keeps out dietary aides, DTRs and animal or feed nutritionists, and "Rd" street
addresses; BLS 29-1031), psychologist (clinical, counseling, school and neuropsychologists; keeps out psychometrists, psychology
technicians, interns, professors and "product psychologists"; BLS 19-3033, NOTE: school psychologists 19-3034 apart), dentist (general
and specialist dentists; keeps out hygienists, assistants, front office, veterinary dentists and "DDS" = developmental services program
titles; BLS 29-1021 general dentists, NOTE: specialists apart and owners not counted), diesel-mechanic (diesel, heavy-duty, truck,
trailer, bus and fleet technicians; keeps out service advisors, parts, drivers, managers and generator field techs; BLS 49-3031, NOTE:
heavy equipment mechanics 49-3042 apart). Re-read in 2027: the OT Compact and Dietitian Licensure Compact status (privileges not yet
issued everywhere on 3 Dec 2026), AACN's exam suspension of Nov 2026, the integrated EPPP (Q4 2027), the dental clinical exam changes of
2025-2026, NPTE item count, BLS's ADN length wording, 49 CFR 396 (amended 2026).

Ninth eight of 3 Dec 2026 (same way): teacher (K-12 classroom teachers; a title needs a grade, subject, level or school word, and keeps out
substitutes, preschool, infant and toddler, school-age and after-school childcare, special education, assistants and aides, yoga, swim and
dance teachers, tutors, trainers and language-school "ID" postings; BLS 25-2021 elementary, NOTE: middle 25-2022 and high school 25-2031
apart), mri-technologist (keeps out aides, assistants, schedulers, radiologists, physicists, MRI nurses and sales; BLS 29-2035),
ct-technologist ("CT" only as a technologist or scan word, never Connecticut in a place name; keeps out CT/MRI assistants; no category of
its own: BLS 29-2034 with a NOTE), nurse-anesthetist (CRNAs; keeps out SRNA students, chiefs and directors; "student loan" is a benefit;
BLS 29-1151), optometrist (keeps out techs, opticians, scribes and "OD" = organization development; BLS 29-1041, owners not counted),
aircraft-mechanic (A&P mechanics, aircraft maintenance and avionics technicians; keeps out engineers, inspectors, planners, instructors and
supervisors; BLS 49-3011, NOTE: avionics 49-2091 apart), audiologist (keeps out audiology assistants, technicians and externs; HIS or
audiologist postings count; BLS 29-1181), massage-therapist (keeps out instructors, managers and "LMTS" tech staff; BLS 31-9011, tips and
self-employed not counted). Re-read in 2027: California's Certificate of Clearance rule (27 Sep 2026), NBCRNA MAC, the audiology exam
moving to PSI (11 Jan 2027), the ASLP compact's open states, ARRT CT rules (1 Sep 2026) and MRI rules (proposed for 2028), ACR MR safety
manual (2026), 14 CFR 65 (amended 2025), TDLR massage rules.

Tenth eight of 3 Dec 2026 (same way): cardiovascular-technologist (cath and EP lab techs, echo, EKG and monitor techs; keeps out cath lab
RNs, managers, externs and assistants; BLS 29-2031), radiation-therapist (keeps out dosimetrists, physicists, assistants and teachers;
BLS 29-1124), nuclear-medicine-technologist (nuclear medicine and PET/CT techs; keeps out physicians, engineers and Navy "NMT"
electronics titles; BLS 29-2033), ophthalmic-technician (ophthalmic and optometric techs and assistants, COA/COT/COMT; keeps out COTA
occupational therapy assistants; BLS 29-2057), optician (dispensing opticians and optical assistants; keeps out optical engineers and
optics manufacturing technicians; BLS 29-2081), baker (bakers, bakery clerks, pastry cooks, cake decorators; keeps out managers, route
sales and the "Baker County" or "Baker Hughes" kind of names; BLS 51-3011), millwright (millwrights and industrial maintenance mechanics;
plain "maintenance mechanic" stays on maintenance technician; BLS 49-9044, NOTE: industrial machinery mechanics 49-9041 apart), roofer
(keeps out roofing sales, estimators, inspectors and loaders; BLS 47-2181, self-employed not counted). Re-read in 2027: CCI and ARDMS
credential rules, ARRT radiation therapy and nuclear medicine rules, NRC 10 CFR 35, IJCAHPO certification routes and ICA accreditation, ABO-NCLE, FALCPA
and the FDA Food Code, OSHA 1910.147 and 1926 Subpart M.

Eleventh eight of 9 Dec 2026 (same way; titles counted on all 856,866 open postings of 8 Dec): personal-banker (personal, relationship,
universal, branch and business bankers, financial service representatives; keeps out Coldwell Banker real estate, patient financial
services, investment, private, commercial and corporate banking, tellers, managers and mortgage or loan officers; no BLS category of its
own, so no wage figures), financial-advisor (financial advisors, planners and wealth advisors; keeps out patient financial advisors,
analysts and advisor assistants; BLS 13-2052), behavior-analyst (BCBA, BCaBA and licensed behavior analysts; keeps out RBTs, student
trainees, recruiters, clinicians of other kinds and teachers; no BLS category), medication-aide (certified and qualified medication aides,
med techs only with a care-setting word such as assisted living or memory care, CMA/CMT only with a medication or setting word; keeps out
medical technologists and CMA medical assistants; BLS 31-1131 with a NOTE: counted with nursing assistants; in HANDS_ON_MORE), chaplain
(hospice, hospital and military chaplains, CPE residents, spiritual care providers; keeps out directors and volunteers; BLS 21-2011 with a
NOTE: all clergy), podiatrist (keeps out podiatry assistants; BLS 29-1081; in HANDS_ON_MORE), animal-caretaker (animal care attendants,
kennel assistants, dog walkers, zookeepers and lab animal technicians; keeps out veterinary assistants, groomers (pet-groomer has its own
pages), animal control officers and kennel managers; BLS 39-2021), butcher (butchers, meat cutters and meat clerks; keeps out meat
department managers, buyers and drivers; BLS 51-3021, NOTE: trimmers, slaughterers and packers apart). Texts written by four subagents
with a sources file per role, each pair then fact-checked by a separate subagent (KIT layout: BRIEF.md, FACTCHECK.md, validate.py).
Re-read in 2027: CFP Board CE and experience rules (Q4 2027) and 2027 exam windows, state IAR CE adoption, FINRA retake waits (19 Jan
2027), the CIP/TIN order of 27 Jun 2025, AALAS technician handbook (rev. 2/2026), the FDA Food Code 2026 adoption by state, apprenticeship
lengths for meat cutters, BACB eligibility from 1 Jan 2027 (two routes; 4 supervision CEUs; new BCaBA hours) and its 2029 and 2032
steps, Oregon's CMA rule changes and Washington's medication assistant rule (1 Jul 2026), the MACE moving to Credentia, BCCI
competencies (page of 6/2025), ABPM's alternative pathway for podiatrists (applications 2027 and 2028 only).

## 23 more roles, and 42 rules widened (24 Dec 2026)

- 110,439 open jobs (12%) stood on no role page. The new rules put 19,368 of them on one; every loss was read (1,932 assistant managers moved from retail sales
  associates to their own role, 24 to property manager). The roles are named in `bls_wages.ROLE` under that date; household-manager and document-controller have no
  honest match there.
- A role needs two more things than the list above says: `STUDIED` and `WORKED_AT` in resume_examples.py (what such a person studied and two invented employers), and
  `not_roles` in interview_bank.SUBJECTS where the questions of its first family do not fit.
- The survey behind bls_wages.py counts tips and commission as wages and leaves out overtime (its technical notes). Four notes said the opposite until this day.
- The local sample needs real jobs of a new role: at least 20 for its page (`by_role`), 8 with pay for its salary page.

## What a posting says of a work visa (24 Dec 2026)

- `collect.visa_says` answers "yes", "no" or "" from the sentences with "sponsor" in them. Of 88,966 open postings that use the word, 49,986 refuse, 4,480 offer and the
  rest speak of something else or of some jobs only. `mend_visa` keeps the refusal as `visa_no` and the offer as the mark "Visa sponsorship"; visa_stored.json.gz holds
  both for records whose text is gone.
- Before a change of the rule read its answers employer by employer, not posting by posting: one template covers hundreds (Roblox "may not be able to employ", Curaleaf
  "is prohibited from offering", Baxter "un-able" were taken for offers). A blind reading of 140 postings agreed on 44 of 45 refusals and 49 of 50 offers.
- A row of a list drawn on our server has no text. An answer read from a text must not be kept for such a record: `says_sponsor` kept "nothing said" from the row and the
  job's own page then repeated it.

## How-to-become pages for hands-on work (2 Dec 2026)

`roles_info.hands_on(slug)` decides which kinds of work are hands-on: every role in any of `HANDS_ON_FAMILIES` (skilled-trades,
logistics-transport, retail-hospitality; any of its families, not only the first) except `DESK_IN_HANDS_ON` (planners, managers and
office work in those families: supply chain, logistics coordinators, freight, customs, fleet, facilities, property and store managers,
superintendents, construction managers...), plus `HANDS_ON_MORE` from other families (bedside care, technicians and licensed patient
care in healthcare, technicians and operators in hardware, fire protection, apprentices, police officers, bank tellers). Everything else
is a desk job. `python3 roles_info.py` checks the sets. A new role in a hands-on family is hands-on by itself; a new bedside or
technician role elsewhere needs adding to `HANDS_ON_MORE`.
- On a hands-on role's /how-to-become/ page, "Portfolio ideas for a …" and "LinkedIn profile tips for a …" are replaced by "What to bring
  and show an employer as a …" and "Your profile on job sites as a …". Desk roles keep both sections exactly as they were; no title,
  description, FAQ or structured data changed. The LinkedIn headline generator link stays on both kinds of page.
- Nothing in them is written per role: `build.hands_on_quotes()` quotes the role's hire_more.json (the look item on licenses and cards,
  found by its label, `HANDS_CRED`; a sentence about photos or a portfolio of the work; a sentence about references, never from "Red flags";
  the start of "Skills to test"), each quote linked to /how-to-hire/<role>/; become_more.json step labels are the fallback for the license
  line. The resume example's duties, and today's postings (part-time, and the night, weekend, PRN and hire-immediately lists of `HOURS`,
  the titles two employers use, the three places (cities and states) with most postings) fill the rest. A new hiring text with another label for licenses
  needs adding to `HANDS_CRED`. The headline and the license line say "license or certificate" only when that text names one and
  does not open with "no license" (dishwasher, assembler: "card or training, if any"; bank teller, cashier: experience). Job titles
  shown leave out senior ones and desk words the work's own name lacks (engineer, manager...).

## All 50 US states as places (4 Dec 2026)

`STATE_PAGES` in build.py adds the 46 states that had no place page (California, Texas and Florida were there; New York is the
"New York, NY" page, which reads ", NY"; Washington, DC stays `washington-dc`, the state is "Washington State", slug `washington`).
`state_rule()` writes each rule: the name only where it stands as the state (not "Colorado Springs", "Kansas City", "Washington, PA",
"Pennsylvania Ave"), the two letters as `US_ABBR` reads them but not before a 4-digit postcode or another country ("Perth, WA",
"Chennai, TN, India"), Delaware's letters only with the US, a Delaware ZIP or a Delaware town ("Walldorf, DE" is Germany), Louisiana's only
after a comma ("California - LA"), then the largest cities. The checks are the assertions under the places_of tests; `PLACE_STATE` has
every state, so a city named with another state stays off.
- `NEW_STATES` (all 46) gets the hub /locations/<state>/ and /locations/<state>/remote/ only, during Google's December core update: the
  combinations (skills, fields, part-time/entry-level/internships/contract, kinds of work, perks, companies hiring, crypto/in) leave them out,
  and so does the footer's "Popular searches" (the footer of every page stays as it was). `NEW_STATES = set()` opens them all at once;
  better in parts (a few states at a time) and only after the update has settled.
- search_engine: a state is a place filter in the words ("nurse colorado", "warehouse new mexico"), never the City box's town
  (`US_STATE_PLACES`).

## Hiring systems that are off, Workday's pace, jobs found by the server (21 Dec 2026)

- **A system offline for everyone** (`live.py: offline`): when none of a system's boards was read for two hours, five of their addresses are
  looked up; none of them in the DNS means the system is off for every visitor (a system that only refuses us still has its addresses). Table
  `down` in live.db; `records.live_downs()` gives it to the job pages, `/api/latest?checked=1` (`down`, `back`) to the build. `outages.json` holds what
  the system itself says (since when, until when, its status page): written by hand from the status page, never guessed; without an entry
  the note says only that the pages are offline. `down_note()` is the note, `outage_page()` the page /insights/icims-outage/, built while jobs
  of that system are open here. When iCIMS is back for all, keep the page: it turns into the record of the outage.
- **Workday** (`net.WORKDAY`, `live.py: Listing`): a pace for each of its data centres (wd1, wd5, …, the second word of a careers site's address).
  A refusal is its check whether a person is asking ("cf-mitigated: challenge", status 429); never answer or work around that check, only ask
  more slowly. Do not raise the pace by adding threads or by asking from another program at the same time. How each data centre answers our server
  is in `/api/latest?checked=1`, `pace`: [data centre, requests, refusals, seconds between two, when kept]. Table pace also keeps when a pause ends and the next pause's length (22 Dec 2026), so a restart goes on waiting instead of asking a refusing data centre again at once. `collect.py`'s Workday reader lies inside the
  "rules" (a change there parses every posting again), so the short reading is done around it: `wd_post` ends the list at the first page
  without a new posting. A short reading closes nothing; the whole one, once a day, does.
- **live_take.py** brings the server's finds into the record at the end of `collect.main` (off: `HRN_TAKE_LIVE=0`; at most `HRN_TAKE_MAX` new
  jobs a run). `python3 live_take.py` counts what the live site would give.
- **GitHub asks Workday less** (22 Dec 2026, in the not-rules part of `collect.main`; RULES stays af001db9). A data centre whose refusals reach
  `HRN_WD_REFUSALS` (1) and are more than half of what it was asked is shut for the run (`net.Paces.shut`, `Pace(stop=)`; live.py sets no stop):
  wd1/wd5/wd3, which refuse GitHub almost always, get one request a run, wd501/wd504, which refuse 2 of 30, go on. No board starts while its data
  centre is paused or shut, `board_gone` asks nothing of it, and such a board is "for a later run", not "failed". A board whose list (one
  request per 20 jobs) cannot be finished before WORKDAY_MINUTES is not started (`HRN_WD_FIT`), since a list cut short is thrown away whole.
  `LANDS_AGAIN` is 0: its 40 pages per board were asked again on every read whenever Workday refused them, and whereis.py writes those countries now.
  Log line: "Workday: ...; N boards left to our server, M for a later run".
- **Written but off: the server's readings as the record's check** (`live_take.checks`/`confirm`, `HRN_TAKE_CHECKS=1`; leaving boards to the
  server, `HRN_WD_SERVER_HOURS`; its pace for GitHub, `HRN_WD_SERVER_PACE=1`). The review of 22 Dec found that on Workday the server's
  `read_ok` is often its short check (`Listing.same`: same total, nothing new on the first page), which passes when one job came and another
  went; that `confirm` would stamp every system, not only Workday, into the API's `last_checked` and the feed's `updated`; that a job reopened in
  the record but closed in the server's jobs.db would be stamped too; and that the server's pace (15 s on wd503) is not GitHub's (wd503 answered
  GitHub 27 of 27 at 2.5 s). Turn them on only after the server publishes its last whole reading (boards.full_at) in `/api/latest?checked=1`
  and `confirm` uses that. The pages already overlay `read_ok` when drawn (records.py, READ_AT).
- **"Not confirmed since"** (22 Dec 2026, build.py `UNSEEN_DAYS` 7, `unseen_since`, `unseen_note`, `UNSEEN`). An open job whose last
  confirmation (checked_at, last_seen, or the server's whole reading of its board, READ_AT) is 7 or more days old keeps its page, its sitemaps
  and the counts, but its page says "Not confirmed since <day>" instead of "Hiring now", with a note where the outage note goes (an outage note
  wins), the summary sentence and the ring say "was on the careers page when we last found it", and the JobPosting `validThrough` is that day
  + 30 instead of today + 30: the owner's rule of 19 Nov is that every job keeps its markup, and Google drops a job whose end date has passed.
  `valid_to(j)` gives that date to the page and to the job feed's `expirationdate`; the feed keeps such jobs (aggregators link back to the pages).
  `order()` puts them last, `home_row` leaves them out, the "Hiring at" paragraph says "had N open roles on its careers page when we last read
  it", site.js leaves out "Still open in 7 days" under a `.banner.down` note, and a company page whose open jobs are all unconfirmed says so in its
  lead, its note and its FAQ answer. It is asked when a page is drawn (the server's NOW and READ_AT), never stored in the record.
  7 days is the week of the published share "re-checked in the last 7 days", so the figure and the pages agree.
- **Lists Workday does not give whole** (22 Dec 2026, `collect.wd_list` and its helpers in the not-rules tail of collect.py, `OVERFLOW`).
  Some boards' lists stop at 2,000: NVIDIA had 2,675 open jobs by its own facet counts, its list said `"total": 2000`, and offset 2,000 gave its
  first page again. Others go past `LIST_MAX` (Northrop Grumman 3,489). There is no 2,000 limit on every board: Northrop's offset 2,000 gives
  real, older postings. The pile of boards at about 2,000 open jobs in our record (Beth Israel 2,000, Bridgestone 1,999...) is the filling pace,
  120 texts a read (`DETAILS`), not a limit. Such a list is read in parts, one value of a facet each (`appliedFacets: {"jobFamilyGroup": [id]}`
  gives that part whole). `wd_split` picks the facet that asks the fewest requests and covers every job, splits again up to depth 3, and
  gives up when it would ask more than twice a plain reading (a chain of stores whose only facet is its thousand places).
  The rules that keep it from closing open jobs (an adversarial review the same day found each of these by a made-up board):
  - a capped list's size is what two facets that give each job one value agree on (`wd_size`, within 1%), never one facet alone: 26 jobs
    with no job family would have been closed for good, and never listed when new. A part's size is the count its value had above it.
  - the list's own first page (its newest jobs) must all be in the parts; one that is not is added and the reading is not whole.
  - all the parts together ask at most twice a plain reading and 60 more (a Workday that ignored the filter made it ask 3,616).
  - the hourly run splits only what it can finish before its Workday minutes end; otherwise it reads as before and closes nothing.
  - our server's reading of only the newest pages of such a list closes nothing (`OVERFLOW`) and does not count as a whole one (`full_at`).
  - odd facet answers (a count "1,338", values that are not a list) are left out; `collect.fetch` clears a board's mark on every reading.
  A reading that is not whole puts the board in `OVERFLOW`: `main` closes none of its jobs and live.py applies the read as partial.
  SmartRecruiters lists cut at LIST_MAX are marked the same way. On our server a part (`appliedFacets` not empty) passes by the Listing
  (`wd_post`), and the parts are read only in a whole reading. Tests: closing_test.py ("Workday lists it will not give whole").

## Employers' names, remote ranking, companies without open jobs (22 Dec 2026)

- **Places without a country** (`whereis.py`, 22 Dec 2026): `build.set_place(j)` is the only way a job's place is cleaned, in the build and in
  live.py; it writes the country or US state after a place whose posting leaves it out. The tables (`places_known.json`: towns, towns of several
  countries, employers' own countries) are learned from all open jobs at every full build and go to the server with the upload; the file in git is a small seed
  for test builds. `HOME`, `WHERE`, `MORE` and `NO_HOME` in the module hold what was looked up by hand. `python3 whereis.py --test` after any change, and
  `countries_of()` has its samples as asserts beside it. A place read twice must stay the same (live_take.py brings places the server already completed).
- **Names** (`company_names.json`: {name in the sources file: name the site shows}; read into `CO_RENAME` in build.py, which also holds the older,
  commented cases). Most names of boards were made from the board's address ("Goteleport", "Withclutch", "Claylabs"); the new ones are what the
  employer writes in its own postings, or what the hiring system says of the board (Ashby: `"organization":{"name":…,"publicWebsite":…,"isDemoOrg":…}` in the
  page of the board; Paylocity: `hiringOrganization` in a posting). Never guess one, and look at both boards before two names become one: Jellyfish
  the agency is not Jellyfish the software company, Providence Healthcare (Vancouver) is not Providence Health Care (Indiana).
  The sources files keep the old name, because `collect.py`, live.db and the ids of the jobs hang on it; the job's address never changes, the
  company's does and the old address forwards. 23 Dec 2026: 125 more, most of them "The X" whose Group or Company
  `discover_ats.clean_name` had cut off (it no longer does), and boards named after a heading ("Open Positions" is Sellars Absorbent Materials). What reads a name from the sources or from live.db must go through `CO_RENAME` (`live_read_ok`,
  `Live.open_ids`) or `CO_WAS`, the way back (`records.live_checked_at`). A logo is found by the slug of the shown name: copy the file, do not move it.
- **Boards that are not an employer's**: `SANDBOX_CO` (a hiring system's demo boards: "HappyDance [Partnership] (Integration)", "TestBox (Buffer2)"), `DOUBTFUL_CO`
  (boards whose every posting is a clerk's job at a high pay, no site, no address: Online River, Seeto Realty, Kynygroup Org). `doubtful_boards()` prints new
  suspects in the build's log ("boards to look at"); a person reads them before a name goes on the list.
- **`remote_pages.py`** makes /remote/companies/ (the ranking, its badge `badge/remote/<slug>.svg`) and /how-many-jobs-are-remote/ (with `data/remote-share.csv`).
  Points: different remote jobs 30, share remote 30, pay stated 20, where one may live 10, fresh 10; at least ten remote jobs of different names, and no
  staffing firms, resellers or boards that repeat one ad (`name_weight`). The figures of others on the second page (`OTHERS`) carry a link and a date: read the source
  again before changing one. On the small sample `HRN_REMOTE_LEAST=3` is needed, else both pages stay out.
- **A company with nothing open** keeps its page: what it had, "Email me the next job at …", and jobs at other employers like the ones
  it had (`like_jobs`), never an empty list.

## The picture a shared page shows (24 Dec 2026)

- `share_pics.py` holds the words of 202 pictures (18 fields of work, 17 parts of the site, 167 places) and the rule which address takes which: `name(path, cat)`.
  A job page and the pages of a kind of work take their field's picture, `/locations/<place>/...` the place's, the rest by the first part of the address, and a page
  without one keeps `og.jpg`. The search page drawn on the server (`search_page.py`) takes the picture of the field or the place searched.
- `python3 og.py --share` draws them all into `assets/share/` (Google Chrome, and Pillow from any Python on the machine), `--share healthcare in-india` only some.
  A new place in `PLACES` or a new field needs its picture drawn; until then its pages show `og.jpg`. The address carries the file's version, because the networks keep a picture for weeks.
- No figures, no "open now", no promise of a check every hour on them: a picture stays in a chat after the job is gone.
- `check.py` fails a page whose picture does not exist ("no picture for sharing").

## Titles as the site shows them (25 Dec 2026)

- `titles.show_title(title, company)` is the one place: capitals (`calm_title`), internal numbers (`tidy_job_title`), the employer's own name before the role (`own_name_off`). The build
  calls it for every record and live.py for a job read live. The page's address and the collector's records keep the title as the employer typed it: never make a slug from a shown title.
- 8,200 of 893,530 open titles change. The largest: Target "(T3249)", Little Caesars "- 3154" and its name, Teleperformance ", 05122025", OSL "- W0942", Coupa, Northrop Grumman.
- Numbers that say something stay: years, 1099, 911, hours, FY2027, ISO 9001, S1000D, a course's "CHEM 248:". A new exception goes into `TOLD` as a sample, the module checks itself at import.
- `CAPS_KEEP` holds about 1,000 abbreviations taken from the titles themselves (written in capitals at two employers or more, four times as often as otherwise).

## Pay a posting states only in its text (25 Dec 2026)

- 546,000 of the 897,000 open jobs said "Salary: not listed"; 85,729 of them state it in the posting. Two causes: the text of a stored record was never read for pay (`mend_paid`
  knew one list of 24 Dec), and `pay_from_text` does not know a range without its unit ("Pay Range: $18.00 - $21.66"), pay by the week or month, or a code behind the figures.
- `pay_told.told(text, place, title)` answers in the form of `tidy_pay`. It is asked last: a board's own pay field and `pay_from_text` come first. `told_stored.json.gz` holds the
  answers for records whose text is gone; a text the record still holds beats it.
- How good it is: a second reader read 840 postings without seeing the answers. On the 300 of the second sample where told() gives a pay, 288 were the same to the cent, 5 differ in
  how two rates were joined, and 4 the reader left empty ("combined rate of up to"). Of the 120 where it is silent, 12 state a pay, most of them pay by the piece or by the minute.
- "" on purpose: "up to $X" alone, pay per visit, mile or class, a total with commissions when a base stands beside it, pesos and other money the bounds do not fit ("MXN $26,000 a
  month" was read as US dollars by the year), rates of several grades that lie too far apart.
- `_sym_for` (part of the RULES, so left alone) takes New Mexico for Mexico, and Vancouver WA, Ontario CA and Melbourne FL for places abroad. `pay_told.dollar` does not.
- After a change: read what appears, goes and differs employer by employer, then give a fresh sample to a second reader.

## Pay of a group of postings (25 Dec 2026)
Any figure said of a group (a kind of work, a skill, a field, a place, an employer, a level) goes through `PostedPay` in build.py, never through
`j["usd"]` alone: hourly postings are 143,000 of 293,000 with pay, and a median of the yearly ranges alone is the store managers' pay ($65K for shop assistants).
`p.f(p.med)` says it in the group's own unit ("$17.50 an hour", "$65K"), `p.y()` adds "a year", `p.stated` names what was counted. Where groups are ranked or
drawn side by side, `p.med` and `p.mids` are by the year (2,080 hours) and the page says so. The tools read data/salary-groups.json (`tools_pages.salary_groups`):
"g" by the year, "h" = how many of a group's postings are hourly; `T.salaryGroup`, `T.payOf`, `T.payTyped` in assets/tools.js follow the same rule, and so does
`payLine` of the resume builder. Text that says "state a yearly range" is right only where hourly postings are left out on purpose (/salaries/ hub, trends, H-1B, startups).

## Employers' own forms of a place (25 Dec 2026)

`whereis.OWN_FORM` turns the way one employer writes its places into a plain one ("Home Location-PA" of PNC, "TPIN Thanesar" of Teleperformance).
A rule holds for that employer only and must match the whole piece. `build.short_place()` gives the town for a page title when the place is a
street, a floor or a code. Before a new rule: read every place of that employer (its rows, not three examples), run the old and the new code over
them and read every change. Two store rules (JD Sports, Papa John's) made good output worse and were taken back.

## A search with fewer than five jobs (25 Dec 2026)

`search_engine.listing()` with `near=1` adds the jobs of the same search without the one filter a person gives up most easily (`RELAX`, `closest()`).
The number beside "Without Dallas" is counted for the search that a click on it asks (`relaxed()`): the words that say the filter go too
(`SAID` in search_engine.py and in assets/app.js: keep them alike). When a page holds jobs that live.py saw close since the index was loaded
(only in the minutes after a new index: live.py takes them out of it as well), `serve.open_jobs()` asks once more without them (`gone`), so an open
posting of the same role takes the row and the counts are right; what is still closed after that is dropped. "Show more" asks from two rows back
and app.js draws no job twice, because the list may have moved. The answer has `next`, the row the next page begins with, and `more`: do not count rows for either. All looks of one page have six seconds together
(`LOOKS`), because nginx gives the page eight; no look begins with less than 0.3 seconds left. When you move an element of the search page, look for inline scripts that
read it: the Location menu lost its towns that way for one commit.

## Licenses and certificates of a posting (25 Dec 2026)

The patterns are in licenses.py, the names in certs.json, the reading (required, preferred, somebody else's, paid training) in assets/tools.js
`T.licensesIn`. It was compared with the reading that made /certifications/ on 6,000 whole postings; 35 of 1,075 answers differ, each read by hand.
A short line counts as a heading only when it reads like one; "Master's degree preferred" is an item, not "Preferred qualifications". How much a
posting wants a license is read sentence by sentence (`licWant`): "required" and "preferred" belong to what stands before them, "must have" and
"Preferred:" to what follows. /certifications/ counts some licenses together (LPN and LVN); a resume needs the one a person holds, so `PARTS` splits
them, `write()` gives the line a resume gets and `also()` what else in a resume says so. Brackets in a pattern mark the name itself inside a longer
match ("CPA or CFA"). `T.matchResume(..., lics)` counts licenses beside the skills and answers for both panels: do not read them a second time.
The skills are read from the posting without its licenses (`licMentions`), or "ACLS not required" would come back as a missing skill. Never offer
a credential more specific than the posting's words ("AWS D1.5" is not D1.1, a life license is not life and health): one click puts it into a
person's resume. A resume does not hold what it says is expired, planned or somebody else's (`LIC_STALE`, `LIC_SOON`, `LIC_THEIRS`), and a bare
"CMA" counts only for the kind its line speaks of (`LIC_TWIN`).
