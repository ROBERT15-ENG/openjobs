"""Shared constants aligned with web/src/lib/job-categories.ts."""

PRESET_JOB_CATEGORIES = [
    "Software Development",
    "Engineering",
    "Design",
    "DevOps / Sysadmin",
    "Fintech",
    "Technology",
    "Sales",
    "Marketing",
    "Data Science",
    "Data",
    "Product",
    "General",
    "Healthcare/Nursing",
    "Aged Care",
    "Education/Academic",
    "Science/Research",
    "Hospitality",
    "Mining",
    "Trades",
    "Manufacturing/Meat processing",
    "Construction",
    "Transport/Logistics",
    "Agriculture",
    "Retail",
    "Admin/Office",
]

USER_AGENT = (
    "OpenJobsVisaScraper/1.0 (+https://openjobs.com.au; contact=scraper@openjobs.com.au)"
)

MAX_JOBS_PER_RUN = 100
MAX_JOBS_PER_INDUSTRY = 20
MIN_DAYS_UNTIL_CLOSE = 3

IMPORT_EMPLOYER_COMPANY = "OpenJobs Imports"
IMPORT_EMPLOYER_EMAIL = "imports@openjobs.com.au"

AFFILIATION_DISCLAIMER = (
    "Openjobs is not affiliated with, or endorsed by, the employer. "
    "We did not write this ad. Apply on the employer's site and confirm all details there."
)

DISCLAIMER = (
    "Disclaimer: Openjobs did not write this job ad and is not the employer. "
    "The sponsorship likelihood is our estimate based only on the wording of the employer's ad. "
    "It is not a guarantee of sponsorship, a visa or a job offer. "
    "Visa eligibility is decided by the employer and the Department of Home Affairs "
    "(or the relevant immigration authority). Always confirm details with the employer "
    "and get advice from a registered migration agent before making decisions."
)