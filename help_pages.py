"""Help, one question per page (4 Dec 2026).

/help/ holds every short answer on one page, with a filter. AI assistants and search engines quote a page that answers one question, so
each question also has a page of its own, /help/<slug>/: the question as the H1, the whole answer first (the short answer of /help/ and
one or two paragraphs that complete it), the pages of the site the answer is about, three to five related questions, and FAQPage markup
with that one question (page() adds the BreadcrumbList from the trail).

An answer says only what the build knows: `c` is filled in build.main from FACTS, CHECK_LINE, SOURCE_LINE, the config and the day's
counts, so a figure here is the one /about/, /status/ and /pricing/ give. The copy follows the rules of the rest of the site: never "every
hour" or "within the hour" for how often jobs are read (CHECK_LINE says what was measured), no promotion of the API, and a payment answer
follows FREE (config.json "free_only"). When a feature ships, its answer goes here with a slug of its own. A slug is the page's address:
never change one, and never remove a question.
"""
import re


def groups(c):
    """[(subject, [entry])]. An entry: slug (the address, never changed), q (the question and the H1), a (the short answer: on /help/, and
    first on the question's page), more (paragraphs that complete it on its own page), links ([(path, label)]: the pages the answer is
    about; one the build did not write is left out), rel (slugs of related questions), fig (the answer holds today's figures)."""
    SITE, FREE, API = c["site"], c["free"], c["api_on"]
    n, m, mail = c["n"], c["m"], c["mail"]
    jobs_mail = mail.get("jobs") or c["contact_email"]
    abuse_mail = mail.get("abuse") or c["contact_email"]
    privacy_mail = mail.get("privacy") or c["contact_email"]
    systems = c["systems"]
    # the systems that carry the most open jobs today; "and others" only when there are more than those named
    sys_ = (": " + ", ".join(systems[:-1]) + (f", {systems[-1]} and others" if c["systems_n"] > len(systems) else f" and {systems[-1]}")) if len(systems) >= 2 else ""

    def x(slug, q, a, more=(), links=(), rel=(), fig=False):
        return dict(slug=slug, q=q, a=a, more=[p_ for p_ in more if p_], links=list(links), rel=list(rel), fig=fig)

    about = ("About " + SITE, [
        x("is-jobs-every-hour-free", f"Is {SITE} free?",
          ("Yes, for job seekers and for employers. Searching, applying, saved jobs, job alerts, the resume builder and every tool cost nothing, "
           "and posting a job is free. Nothing on this site is sold.") if FREE else
          ("Job search is free: every job and its link to apply, saved jobs, the tracker, the resume builder and the tools. "
           "A standard job listing is free for employers; the optional paid plans and their prices are on the pricing page."),
          ["There are no plans, boosts or featured listings to buy, and no card is asked for. The paid Plus plan is not offered.",
           "If anything is ever sold here, the pricing page will say what it includes and what it costs before it can be bought. It will not unlock "
           "any listing: every job stays free to see and to apply to, on the employer’s own page."] if FREE else [],
          [("pricing/", "What is free" if FREE else "Pricing"), ("jobs/", "Search jobs"), ("post-a-job/", "Post a job free" if FREE else "Post a job"), ("promise/", "Our promise")],
          ["is-anything-on-this-site-paid", "do-i-have-to-pay-to-see-or-apply-for-jobs", "is-the-resume-builder-free", "how-do-i-post-a-job", "is-jobs-every-hour-legit"]),
        x("is-jobs-every-hour-legit", f"Is {SITE} legit and safe to use?",
          f"Yes. {SITE} is a free job search engine: it reads the open jobs that {m:,} companies publish in their own hiring systems, and every "
          "listing links to the employer’s own posting, where you apply. Nobody is charged to see or apply for a job, and searching or applying needs no account.",
          [f"Each job page shows the date the employer posted the job and when we last found it on the employer’s list; {c['check_line']}. "
           "A job the employer takes down is marked closed, and its page stays at the same address.",
           "There are no tracking cookies, and what you save stays in your browser" + (" unless you open a free account" if API else "")
           + f". The About page names who runs the site, {c['founder']}, its founder, and how to reach him."],
          [("about/", f"Who runs {SITE}"), ("methodology/", "How the site works"), ("guides/how-we-check-jobs-every-hour/", "How the jobs are checked"),
           ("safety/", "Job offer safety"), ("privacy/", "Privacy")],
          ["where-do-the-jobs-come-from", "how-do-i-know-a-job-is-real", "who-runs-jobs-every-hour", "is-jobs-every-hour-free", "what-personal-data-does-jobs-every-hour-keep"],
          fig=True),
        x("where-do-the-jobs-come-from", f"Where do the jobs on {SITE} come from?",
          f"{c['source_line']}. Today that is {n:,} open jobs at {m:,} companies, and every listing links to the original posting, where you apply.",
          [f"A hiring system is the program a company uses to publish its openings and take applications{sys_}. We read the job lists those systems "
           "publish, compare them with the last reading and update ours. Nothing is typed in by hand.",
           "Employers can also post a job here themselves; such a job goes live only after its link has been checked, and it is labelled as posted "
           "by the employer." if API else ""],
          [("methodology/", "How listings are collected"), ("guides/how-we-check-jobs-every-hour/", "How the jobs are read, step by step"),
           ("companies/", "Companies hiring"), ("status/", "Today’s data status")],
          ["how-fresh-are-the-jobs", "how-many-jobs-are-on-jobs-every-hour", "how-do-i-know-a-job-is-real", "our-jobs-are-listed-here-although-we-never-posted-them",
           "is-jobs-every-hour-legit"], fig=True),
        x("how-many-jobs-are-on-jobs-every-hour", f"How many jobs are on {SITE}?",
          f"{n:,} open jobs at {m:,} companies, counted on {c['day']}. {c['posted_7d']:,} of them were posted by the employer in the last 7 days.",
          ["The count changes with every update: new postings are added as employers publish them, and a job the employer takes down is marked "
           "closed and leaves the lists." + (f" {c['closed']:,} closed jobs stay in the archive, each at its own address." if c["closed"] else ""),
           f"{c['remote']:,} of the open jobs can be done from home, and {c['anywhere']:,} of those name no country." if c["remote"] else ""],
          [("jobs/", "Search all open jobs"), ("new/", "New jobs"), ("remote/", "Remote jobs"), ("companies/", "Companies hiring"),
           ("archive/", "Closed jobs archive"), ("status/", "Today’s data status")],
          ["where-do-the-jobs-come-from", "how-fresh-are-the-jobs", "can-i-find-remote-jobs-open-to-my-country", "why-did-a-job-i-saved-disappear-from-the-lists"],
          fig=True),
        x("who-runs-jobs-every-hour", f"Who runs {SITE}?",
          f"{c['founder']}, its founder. There is no larger team behind it: the jobs are collected and checked by software, and mail to the "
          "site’s addresses reaches him.",
          [f"{SITE} is not a recruitment agency and takes no part in hiring decisions: you apply on each employer’s own page."
           + (f" Write to {c['contact_email']} about the site" + (f", or to {mail['press']} for the press" if mail.get("press") else "") + "." if c["contact_email"] else "")],
          [("about/", f"About {SITE}"), ("about/#contact", "Contact"), ("methodology/#editorial-policy", "Editorial policy"), ("press/", "Press")],
          ["is-jobs-every-hour-legit", "where-do-the-jobs-come-from", "is-jobs-every-hour-free", "our-jobs-are-listed-here-although-we-never-posted-them"])])

    seeker = ("Looking for a job", [
        x("do-i-need-an-account", "Do I need an account?",
          "No. Searching, saving jobs, the tracker, the resume builder and every tool work without one. What you save is kept in your browser.",
          ["A free account is optional. It adds job alerts by email and keeps your saved jobs, statuses and searches in step on every device. "
           "Employers need one to post a job, so that only they can change or close it." if API else "",
           "Applying never needs an account here: “Apply on company site” opens the employer’s own page, and any account you need there is the employer’s."],
          [("jobs/", "Search jobs"), ("my-jobs/", "My jobs: saved jobs and the tracker"), ("account/", "A free account"), ("privacy/", "What an account keeps")],
          ["where-is-my-data-kept-and-how-do-i-delete-it", "how-can-i-be-told-about-new-jobs", "how-do-i-apply-for-a-job", "what-personal-data-does-jobs-every-hour-keep"]),
        x("how-do-i-apply-for-a-job", "How do I apply for a job?",
          "Open the job and press “Apply on company site”. You apply on the employer’s own page; this site takes no part in it and charges nothing.",
          ["Before you go, the job page shows the date the employer posted the job, when we last found it on the employer’s list, and the address "
           "the Apply button opens. A job the employer has closed since says so at the top of its page.",
           "You can mark the job as applied in My jobs and keep notes and dates there. Nobody should ever ask you to pay to apply: if someone does, stop."],
          [("jobs/", "Search jobs"), ("tools/resume-match/", "Check your resume against the posting"), ("tools/cover-letter/", "Write a cover letter"),
           ("my-jobs/", "Track your applications"), ("safety/", "Job offer safety")],
          ["how-do-i-know-a-job-is-real", "do-i-need-an-account", "someone-asked-me-for-money-or-documents-what-now", "why-did-a-job-i-saved-disappear-from-the-lists"]),
        x("why-did-a-job-i-saved-disappear-from-the-lists", "Why did a job I saved disappear from the lists?",
          "The employer closed it. Its page stays at the same address, marked as closed, and stays in “My jobs” so your notes are not lost.",
          ["Employers take a job down when it is filled or no longer open. When the employer’s own list stops showing it, the job is marked closed "
           "at the next reading, leaves the lists of open jobs and moves to the closed jobs archive. Nothing you saved about it is deleted."],
          [("my-jobs/", "My jobs"), ("archive/", "Closed jobs archive"), ("guides/is-this-job-still-open/", "Is this job still open?"), ("new/", "New jobs")],
          ["how-fresh-are-the-jobs", "how-do-i-apply-for-a-job", "where-is-my-data-kept-and-how-do-i-delete-it", "how-many-jobs-are-on-jobs-every-hour"]),
        x("how-fresh-are-the-jobs", "How fresh are the jobs?",
          f"The employers’ careers pages are read again around the clock: {c['check_line']}. Each job shows the date the employer posted it and when we last checked it.",
          ["“Posted” is always the employer’s own date, never the day we first read the job. The job page also says when the job was last found on "
           "the employer’s list, so you can see how recent the check is before you apply.",
           "The lists and counts are rebuilt from the full record several times a day. The status page shows what the latest update did: how many "
           "jobs were re-checked, added and closed."],
          [("status/", "Today’s data status"), ("guides/how-we-check-jobs-every-hour/", "How the jobs are checked"), ("new/", "New jobs"), ("methodology/", "Methodology")],
          ["where-do-the-jobs-come-from", "why-did-a-job-i-saved-disappear-from-the-lists", "how-do-i-know-a-job-is-real", "how-many-jobs-are-on-jobs-every-hour"],
          fig=True),
        x("how-can-i-be-told-about-new-jobs", "How can I be told about new jobs?",
          "On the “For you” page answer the six questions and press “Tell me when new jobs fit”. Your browser will notify you. No email is needed.",
          ["New jobs can also come by email, free: enter your address in the “Email me” form on the search page or above a list of jobs, choose "
           "daily or weekly, and open the link we send to confirm. A letter holds at most 20 jobs, and every letter can be stopped in one click." if API else ""],
          [("for-you/", "Jobs for you: six questions"), ("jobs/", "Search jobs"), ("privacy/#alerts", "How email alerts handle your address")],
          ["do-i-need-an-account", "where-is-my-data-kept-and-how-do-i-delete-it", "how-fresh-are-the-jobs", "can-i-search-by-voice-or-by-plain-words"]),
        x("can-i-search-by-voice-or-by-plain-words", "Can I search by voice or by plain words?",
          "Yes. Type or say something like “remote design jobs paying over 100 thousand”: the search reads the place, the pay and the level out of it.",
          ["Press the microphone in the search bar and say what you want. It shows in browsers that offer speech recognition and uses the browser’s "
           "own speech service: in Chrome that service is run by Google, in Edge by Microsoft. Typing the same words gives the same search."],
          [("jobs/", "Search jobs"), ("remote/", "Remote jobs"), ("for-you/", "Jobs for you")],
          ["can-i-find-remote-jobs-open-to-my-country", "how-can-i-be-told-about-new-jobs", "how-do-i-apply-for-a-job", "do-i-need-an-account"]),
        x("where-is-my-data-kept-and-how-do-i-delete-it", "Where is my data kept, and how do I delete it?",
          ("Without an account, in this browser only. " if API else "In this browser only. ") + "“My jobs” has a button that erases everything, and another that saves a backup file.",
          ["That covers saved jobs, application statuses, notes and contact people, saved searches, your answers on “For you” and your resumes: all of it in this "
           "browser’s local storage, never sent to us."
           + (" With a free account, the saved jobs, statuses and searches you choose to keep in step, and the resumes you make in the builder while signed in, are kept with it; on the account page you can "
              "download everything the account holds and delete the account yourself." if API else "")],
          [("my-jobs/", "My jobs: back up or erase"), ("privacy/", "Privacy"), ("account/", "Your account")],
          ["what-personal-data-does-jobs-every-hour-keep", "is-my-resume-uploaded-anywhere", "do-i-need-an-account", "how-can-i-be-told-about-new-jobs"]),
        x("can-i-find-remote-jobs-open-to-my-country", "Can I find remote jobs open to my country?",
          "Yes. On the job search, the box “Remote open to” your country hides the remote jobs whose postings name only other countries, or a region "
          "yours is not in. It is ticked by itself when your country can be read from your device’s time zone, and you can choose another country.",
          [f"Most remote jobs are open in some countries only, because the employer must be able to hire you where you live. Of the {c['remote']:,} "
           f"remote jobs here today, {c['anywhere']:,} name no country at all." if c["remote"] else "",
           "The “For you” page asks for your country too and leaves out the jobs that do not hire there. Read each posting all the same: some ask "
           "for a time zone, a right to work in a country, or a company registered in your own name."],
          [("remote/", "Remote jobs"), ("remote/map/", "Remote jobs by country, on a world map"), ("work-from-anywhere/", "Remote jobs open to any country"),
           ("remote/time-zones/", "Remote jobs by time zone"),
           ("for-you/", "Jobs for you"), ("guides/remote-jobs-by-field/", "Which jobs can be done from home")],
          ["can-i-search-by-voice-or-by-plain-words", "how-many-jobs-are-on-jobs-every-hour", "how-can-i-be-told-about-new-jobs", "how-do-i-apply-for-a-job"],
          fig=True)])

    tools = ("Resume and tools", [
        x("is-the-resume-builder-free", "Is the resume builder free?",
          "Yes, including the PDF and the Word file, with no limit on downloads.",
          [(f"It has {c['rb_n']} templates, " if c["rb_n"] else "It ") + "needs no account and adds no watermark. What you type is kept in this browser, "
           "so it is still there next time, and it is never uploaded."],
          [("resume/", "Resume builder"), ("resume/examples/", "Resume examples"), ("tools/resume-review/", "Resume review"), ("tools/cover-letter/", "Cover letter writer")],
          ["is-my-resume-uploaded-anywhere", "what-does-the-resume-review-check", "do-the-tools-use-ai", "is-jobs-every-hour-free"]),
        x("is-my-resume-uploaded-anywhere", "Is my resume uploaded anywhere?",
          ("No, not without an account: the builder, the resume review and the match checker read the text inside your browser." + (" Signed in, the resumes you make in the builder are also kept in your account, so they open on your other devices; nobody else sees them." if API else "")),
          ["A resume you paste on the “For you” page or into a tool is read by a script in your browser. The builder and the tools keep what you "
           "typed in this browser so that it is there next time; each tool has its own Clear button, and “Erase everything” on My jobs removes all of it."],
          [("privacy/", "Privacy"), ("resume/", "Resume builder"), ("tools/resume-match/", "Resume match"), ("my-jobs/", "My jobs")],
          ["where-is-my-data-kept-and-how-do-i-delete-it", "is-the-resume-builder-free", "what-does-the-resume-review-check", "what-personal-data-does-jobs-every-hour-keep"]),
        x("what-does-the-resume-review-check", "What does the resume review check?",
          "Six things a recruiter notices on a first read: what the first screen holds, duties instead of results, numbers, the skills list, gaps "
          "between dates and length. The formula for the score is on the tool’s page.",
          ["Paste your resume and the review gives a score out of 10 and says what to fix first. It counts words and patterns in your browser: it "
           "uses no AI and sends your resume nowhere."],
          [("tools/resume-review/", "Resume review"), ("tools/resume-match/", "Resume match against one posting"), ("resume/", "Resume builder"),
           ("resume/examples/", "Resume examples")],
          ["is-my-resume-uploaded-anywhere", "do-the-tools-use-ai", "is-the-resume-builder-free"]),
        x("do-the-tools-use-ai", "Do the tools use AI?",
          "No. The calculators are arithmetic, the checkers count words and patterns, and the letter writers are templates." if FREE else
          "The free tools do not: calculators are arithmetic, checkers count words and patterns, letter writers are templates. AI writing is part of the paid plan, Plus.",
          ["Nothing you type into a tool is sent to an AI service, and the same text gives the same result each time. The job match on the “For you” "
           "page works the same way: it compares your six answers with what each posting states and shows the reason beside each job." if FREE else
           "The free tools read your text inside your browser."],
          [("tools/", "Every free tool"), ("for-you/", "Jobs for you"), ("tools/resume-review/", "Resume review")],
          ["what-does-the-resume-review-check", "is-my-resume-uploaded-anywhere", "is-the-resume-builder-free"])])

    pay_free = [
        x("is-anything-on-this-site-paid", "Is anything on this site paid?",
          "No. Searching, saved jobs, alerts, the resume builder and every tool are free for job seekers, and posting a job is free for employers. Nothing is sold.",
          ["If anything is ever sold here, the pricing page will say what it includes and what it costs before it can be bought. It will not unlock "
           "any listing: every job stays free to see and to apply to."],
          [("pricing/", "What is free"), ("plus/", "Plus: not offered now"), ("post-a-job/", "Post a job free")],
          ["is-jobs-every-hour-free", "do-i-have-to-pay-to-see-or-apply-for-jobs", "someone-asked-me-for-money-or-documents-what-now"])]
    pay_plus = [
        x("what-is-plus", "What is Plus?",
          "A paid plan for job seekers: an AI writer for the resume and letters, a resume reworded for each posting, interview questions for a posting, and an email when a job fits.",
          [], [("plus/", "Plus"), ("pricing/", "Pricing")], ["is-plus-a-subscription", "how-do-i-pay", "do-i-have-to-pay-to-see-or-apply-for-jobs"]),
        x("is-plus-a-subscription", "Is Plus a subscription?",
          "No. It is one payment for one, three or twelve months. When the period ends nothing is charged and there is nothing to cancel.",
          [], [("plus/", "Plus"), ("pricing/", "Pricing")], ["what-is-plus", "how-do-i-pay", "do-i-have-to-pay-to-see-or-apply-for-jobs"]),
        x("how-do-i-pay", "How do I pay?",
          "In crypto (USDT, BTC, ETH and other coins) on a checkout page. The plan switches on by itself when the network confirms the payment.",
          [], [("plus/", "Plus"), ("pricing/", "Pricing")], ["what-is-plus", "is-plus-a-subscription", "do-i-have-to-pay-to-see-or-apply-for-jobs"])]
    pay_both = x("do-i-have-to-pay-to-see-or-apply-for-jobs", "Do I have to pay to see or apply for jobs?",
                 "No, never. Every job and its link to apply are free for everyone.",
                 ["You apply on the employer’s own page, and a real employer never charges a candidate: not for applying, training, equipment, a background "
                  "check or a visa. A request for money at any stage of hiring is the clearest sign of a scam."],
                 [("jobs/", "Search jobs"), ("safety/", "Job offer safety"), ("pricing/", "What is free" if FREE else "Pricing")],
                 ["is-jobs-every-hour-free", "someone-asked-me-for-money-or-documents-what-now", "how-do-i-apply-for-a-job"])
    pay = ("Payments", pay_free + [pay_both]) if FREE else ("Plus and payments", pay_plus + [pay_both])

    employers = ("Employers", [
        x("how-do-i-post-a-job", "How do I post a job?",
          "Create an employer account with an address on your company’s domain, paste the job and the link where people apply. A standard listing is free.",
          ["We open the link to check that the job is really there. The job goes live after the check, usually within minutes; the first jobs of a "
           "new account are read by a person before they appear, usually within a day.",
           "A listing stays 30 days in the lists and in search, with its own page that Google’s job search can read. You can edit it, close it or post "
           "it again from your account at any time."] if API else
          ["Self-serve posting is being finished and is not open yet." + (f" Until it opens, write to {jobs_mail}." if jobs_mail else "")],
          [("post-a-job/", "Post a job free" if FREE else "Post a job"), ("post-a-job/#how", "How posting works"), ("job-descriptions/", "Job description templates"),
           ("widgets/", "A widget for your careers page")],
          ["why-must-i-use-a-company-email", "how-fast-does-a-posted-job-go-live" if FREE else "how-fast-does-a-paid-placement-start",
           "can-i-see-what-a-listing-brought", "our-jobs-are-listed-here-although-we-never-posted-them", "is-jobs-every-hour-free"]),
        x("why-must-i-use-a-company-email", "Why must I use a company email?",
          "So that nobody can post in your company’s name. A recruiter without such an address signs in with LinkedIn; such a job is marked “posted "
          "by a recruiter, not verified by the employer” and is read by a person before it appears. A domain can also be proved with a record in its DNS or a file on the site.",
          ["The account is then tied to your company’s domain, and you can add colleagues to your company’s team. How the domain was proved is kept "
           "with the account: an email on it, a DNS record or a file."],
          [("post-a-job/", "Post a job"), ("privacy/", "What an employer account keeps"), ("terms/", "Terms")],
          ["how-do-i-post-a-job", "how-fast-does-a-posted-job-go-live" if FREE else "how-fast-does-a-paid-placement-start", "can-i-see-what-a-listing-brought"]),
        # "within the hour" left this answer on 4 Dec 2026: the lists are rebuilt several times a day (/status/), not hourly
        x("how-fast-does-a-posted-job-go-live", "How fast does a posted job go live?",
          "After the check, usually within minutes; it shows in the lists at the site’s next update. The first jobs of a new account are read by a "
          "person before they appear, usually within a day.",
          ["The check opens the link where people apply, to make sure the job is really there. The lists of jobs are rebuilt several times a day, "
           "and a posted job stays 30 days in them and in search."],
          [("post-a-job/", "Post a job free"), ("status/", "When the lists were last rebuilt")],
          ["how-do-i-post-a-job", "why-must-i-use-a-company-email", "can-i-see-what-a-listing-brought"]) if FREE else
        x("how-fast-does-a-paid-placement-start", "How fast does a paid placement start?",
          "At once after the payment is confirmed. The job is marked Featured or Pinned automatically; there is nobody to write to.",
          [], [("post-a-job/", "Post a job"), ("pricing/", "Pricing")], ["how-do-i-post-a-job", "why-must-i-use-a-company-email", "can-i-see-what-a-listing-brought"]),
        x("our-jobs-are-listed-here-although-we-never-posted-them", "Our jobs are listed here although we never posted them. Why?",
          "They are read from the public feed of your hiring system and link to your own page. To correct or remove a listing, write to the contact "
          "on the employers page; it is done at the next update.",
          [f"{SITE} reads the public job lists that {m:,} companies publish through their hiring systems. Each listing sends applicants to your own "
           "posting, and it is marked closed when you take the job down." + (f" To have a listing corrected or removed, write to {jobs_mail}." if jobs_mail else "")],
          [("post-a-job/", "For employers"), ("terms/", "Corrections and removal"), ("methodology/", "How listings are collected")],
          ["where-do-the-jobs-come-from", "how-do-i-post-a-job", "can-i-see-what-a-listing-brought", "who-runs-jobs-every-hour"]),
        x("can-i-see-what-a-listing-brought", "Can I see what a listing brought?",
          "The employer account shows views of the job page and clicks on “Apply” for each job.",
          ["This works for jobs posted here and for companies that claim their company page. Each visitor is counted once a day, with a salted hash of "
           "the IP address that is deleted at the end of that day, and two numbers are kept per job and day: views and clicks on “Apply”."],
          [("post-a-job/", "Post a job free" if FREE else "Post a job"), ("privacy/", "What is counted")],
          ["how-do-i-post-a-job", "our-jobs-are-listed-here-although-we-never-posted-them", "why-must-i-use-a-company-email"])])

    safety = ("Safety and trust", [
        x("how-do-i-know-a-job-is-real", "How do I know a job is real?",
          "Every listing is read from the employer’s own hiring system and links to it. On the job page, “Check with the employer right now” lets your own browser confirm it.",
          [f"Each job page names where the listing came from, the date the employer posted it and when we last found it on the employer’s list; {c['check_line']}."
           + (" Posts from public Telegram job channels are marked as such, because they are not checked with an employer." if c["telegram"] else ""),
           "Then check the recruiter: a real one writes from the company’s own domain, interviews you before any offer, and never asks for money, "
           "documents or wallet access first. The safety page lists the signs of a scam."],
          [("safety/", "Job offer safety"), ("guides/is-this-job-still-open/", "Is this job still open?"), ("guides/how-we-check-jobs-every-hour/", "How the jobs are checked")],
          ["someone-asked-me-for-money-or-documents-what-now", "how-do-i-report-a-problem-with-a-listing", "is-jobs-every-hour-legit", "where-do-the-jobs-come-from"],
          fig=True),
        x("someone-asked-me-for-money-or-documents-what-now", "Someone asked me for money or documents. What now?",
          "Stop and do not pay. A real employer never charges a candidate. The safety page lists the common schemes and what to do if you already paid.",
          [f"Nobody from {SITE} will ever write to you first, offer you a job, or ask for money, documents or wallet access. If you already paid or "
           "sent data, act the same day: call your bank or card issuer to stop or dispute the payment, and change the passwords of any account you "
           "shared, starting with email.",
           "Then report it to the police or the consumer protection body where you live, and to the job site where you found the offer. Here, use "
           "“Report a problem with this listing” on the job page" + (f", or write to {abuse_mail}" if abuse_mail else "") + "."],
          [("safety/", "How to check that a job offer is real"), ("promise/", f"What {SITE} will never do")],
          ["how-do-i-know-a-job-is-real", "how-do-i-report-a-problem-with-a-listing", "do-i-have-to-pay-to-see-or-apply-for-jobs"]),
        x("how-do-i-report-a-problem-with-a-listing", "How do I report a problem with a listing?",
          "Use the link “Report a problem with this listing” on the job page.",
          ["Pick the reason and add a note if you like. A report about money, a request to install something or a move to a chat app is looked at first."
           + (f" A scam job or a fake recruiter can also be reported to {abuse_mail}." if abuse_mail else ""),
           "A report keeps its reason, your note and a salted hash of your IP address, so one address counts once."],
          [("safety/", "Job offer safety"), ("privacy/", "What a report keeps"), ("terms/", "Terms")],
          ["how-do-i-know-a-job-is-real", "someone-asked-me-for-money-or-documents-what-now", "our-jobs-are-listed-here-although-we-never-posted-them"]),
        x("where-do-the-salary-figures-come-from", "Where do the salary figures come from?",
          "Only from pay ranges that employers publish in their own postings. No surveys and no numbers sent in by users.",
          [f"Today {c['sal_pct']}% of the open jobs state their pay. The salary pages give the median of the advertised ranges and the number of "
           "postings behind it, so you can see how much a figure rests on."],
          [("salaries/", "Salaries from open postings"), ("guides/who-states-the-pay/", "Who states the pay"), ("methodology/", "How the figures are calculated")],
          ["where-do-the-jobs-come-from", "how-many-jobs-are-on-jobs-every-hour", "how-fresh-are-the-jobs"], fig=True),
        x("what-personal-data-does-jobs-every-hour-keep", f"What personal data does {SITE} keep?",
          "Searching and applying need no account and set no tracking cookies, and your saved jobs, notes and resumes stay in your browser."
          + (" If you ask for job alerts by email or open a free account, we keep your email address and what you asked for, use them for that and "
             "nothing else, and delete them when you ask." if API else ""),
          ["The web server’s own log (IP address, page, time) is kept for 14 days for security. Visits are counted on our own server, with no cookies "
           "and no IP address in the rows. Nothing is sold, and there are no advertising trackers.",
           (f"To see, correct or delete what we keep, write to {privacy_mail}" if privacy_mail else "To see, correct or delete what we keep, write to us")
           + ("; an account can be downloaded and deleted on the account page." if API else ".")],
          [("privacy/", "Privacy: what is kept and for how long"), ("my-jobs/", "My jobs: back up or erase this browser’s data"), ("account/", "Your account")],
          ["where-is-my-data-kept-and-how-do-i-delete-it", "is-my-resume-uploaded-anywhere", "do-i-need-an-account", "is-jobs-every-hour-legit"])])

    out = [about, seeker, tools, pay, employers, safety]
    slugs = [x_["slug"] for _, xs in out for x_ in xs]
    assert len(slugs) == len(set(slugs)), "a help slug is used twice"
    assert all(re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", s_) for s_ in slugs), "a help slug that is not lower case words joined by hyphens"
    return out


def related(x, by_slug, group_of):
    """Three to five related questions: the entry's own list (those that exist in this build), then others of its subject."""
    out = [s_ for s_ in x["rel"] if s_ in by_slug and s_ != x["slug"]][:5]
    for s_ in group_of[x["slug"]]:
        if len(out) >= 3: break
        if s_ != x["slug"] and s_ not in out: out.append(s_)
    return out


SENT = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9“])")


def desc(x):
    """The meta description: the answer's first sentence. A short one ("Yes.", "No, never.") takes the next ones until it says enough
    (70 characters); a line over 160 ends at the last whole sentence, else the last clause, that fits."""
    parts = SENT.split(" ".join([x["a"]] + x["more"]))
    d = parts[0]
    for p_ in parts[1:]:
        if len(d) >= 70: break
        d += " " + p_
    if len(d) > 160:
        # the strongest pause first, and never inside a quotation (“posted by a recruiter, not verified…” must not be cut at its comma)
        for seps, keep in (((". ", "? ", "! "), 1), (("; ",), 0), ((": ",), 0), ((", ", " and "), 0)):
            at = [i_ for k_ in seps for i_ in [m_.start() for m_ in re.finditer(re.escape(k_), d)] if 70 <= i_ < 158 and d[:i_].count("“") == d[:i_].count("”")]
            if at: return d[:max(at) + keep] if keep else d[:max(at)].rstrip(" ,;:") + "."
        d = d[:157].rsplit(" ", 1)[0].rstrip(" ,;:") + "…"
    return d


def ld(x, json):
    """FAQPage markup with this one question; the answer is the whole visible answer."""
    return ('<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": x["q"], "acceptedAnswer": {"@type": "Answer", "text": " ".join([x["a"]] + x["more"])}}]},
        ensure_ascii=False).replace("</", "<\\/") + "</script>")


def body(x, group, rel, by_slug, have, e, P, crumbs, site, day, total, contact):
    """The page of one question, in the look of the guides: the trail and the question, the answer first (its opening paragraph in the
    panel), the pages it is about, the related questions, then the way back to every answer."""
    links = [(u_, l_) for u_, l_ in x["links"] if have(u_)]
    stamp = (f'<p class="stamp">{e(group)} · answered by <a href="{P}/about/">{e(site)}</a>'
             + (f" · figures counted {e(day)}" if x["fig"] else "") + "</p>")
    return (crumbs(("Help", "help/"), (x["q"], "")) + f'<article class="guide"><h1>{e(x["q"])}</h1>{stamp}<p class="lead">{e(x["a"])}</p>'
            + "".join(f"<p>{e(p_)}</p>" for p_ in x["more"])
            + ('<div class="gnext"><b>Where to find it</b>' + "".join(f'<a href="{P}/{u_}">{e(l_)}</a>' for u_, l_ in links) + "</div>" if links else "")
            + ('<h2 id="s-related-questions">Related questions</h2><ul>' + "".join(f'<li><a class="inl" href="{P}/help/{s_}/">{e(by_slug[s_]["q"])}</a></li>' for s_ in rel) + "</ul>"
               if rel else "")
            + f'<p class="note">All {total} answers are on the <a href="{P}/help/">help page</a>.'
            + (f" Not answered there? Write to us: {contact}." if contact else "") + "</p></article>")
