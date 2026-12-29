# Search recipes

Concrete ways to find companies, signals and people. Use them as starting
points in the daily run, adapt them to the ICP, and save the ones that work
in `icp.md` section 8.

## Contents
- How a good query is built
- Trigger recipes
- Intent recipes
- Finding lookalike companies
- Finding the person
- Confirming a signal before it earns points
- Working in Arabic-speaking markets
- Rotating so searches do not run dry

## How a good query is built

```
[event words]  +  [industry words]  +  [place]  +  [recent time window]
```

- Use the industry's own vocabulary, not the ICP label. A "last-mile
  delivery" company calls itself a courier, a delivery partner, a logistics
  startup; search all of them.
- Search in every language the market publishes in. Many MENA announcements
  appear only in Arabic, and many Gulf ones only in English.
- Restrict by time with the search tool's date filter when it has one; adding
  the month and year to the query is the fallback.
- Prefer news and primary sources (company blog, press page, regulator,
  job page) over aggregators.
- Run several narrow queries rather than one broad one. Each trigger, each
  sub-industry and each city is its own query.

## Trigger recipes

Replace the bracketed parts from `icp.md`. Arabic variants are examples; use
the wording a local journalist would.

| Trigger | English query patterns | Arabic query patterns | Where else to look |
|---|---|---|---|
| `funding` | `[industry] startup raises seed OR "series A" [country]` ; `[industry] "funding round" [country] [month year]` | `شركة [المجال] تحصل على تمويل` ; `جولة تمويلية [المجال] [البلد]` | Funding databases, regional startup media, investor portfolio pages |
| `expansion` | `[industry] company "opens new branch" OR "expands to" [city]` ; `"new warehouse" OR "new office" [industry] [country]` | `افتتاح فرع جديد [المجال] [المدينة]` ; `تتوسع في [البلد]` | Press pages, maps listings added recently, commercial registry news |
| `leadership_change` | `"appoints" OR "names" OR "joins as" [title] [industry] [country]` | `تعيين [المسمى] جديد [المجال]` ; `ينضم إلى ... في منصب` | Job-change filters in data tools, company announcements |
| `hiring_relevant_roles` | `[role the product serves] jobs [city]` ; `site:[company domain] careers [role]` | `وظائف [المسمى] [المدينة]` ; `مطلوب [المسمى]` | Company careers pages, regional job boards. Count openings: three or more for the same team is a signal, one is not. |
| `tech_change` | `[company] "migrating to" OR "switching from" [tool]` ; job ads naming the tool | | Technographic tools, job ad "requirements" sections, integration directories |
| `regulation_deadline` | `[regulation] deadline [country] [industry]` | `[اسم اللائحة] موعد التطبيق` | Regulator sites. One query finds the rule; the ICP filter finds who it hits. |
| `public_pain_statement` | `[company] reviews "late" OR "slow" OR [problem word]` | `[الشركة] تأخير OR شكوى` | Review sites, app-store reviews, social posts by the company's customers |
| `contract_win` | `[industry] "wins contract" OR "awarded" [country]` | `تفوز بعقد` ; `ترسية مشروع` | Tender portals, press releases |
| `event_participation` | `[trade show name] exhibitors [year]` | `العارضون في معرض [الاسم]` | Exhibitor and speaker lists |

If a trigger in `icp.md` is not in this table, write its recipe the same way:
what words would a journalist or the company itself use to announce it?

## Intent recipes

- **First-party**, when connected: visitors to pricing or demo pages in the
  last 14 days; form fills with no follow-up; email replies; closed-lost
  deals whose contract with the competitor ends within 90 days; contacts at
  customers who changed employer (a known champion at a new company is one of
  the best leads there is).
- **Competitor customers:** `"powered by [competitor]"`, the competitor's
  case-study and customer-logo pages, review sites listing who uses it, job
  ads that require experience with the competitor's tool.
- **People asking the question:** community and forum posts asking for a
  recommendation in the category. A post is a signal for the person who wrote
  it, at the company they work for.

## Finding lookalike companies

- Data tools: "similar companies" or lookalike functions seeded with the best
  three to five clients.
- Lists that already did the filtering: industry association member
  directories, trade-show exhibitor lists, "top [industry] companies in
  [country]" rankings, award shortlists, accelerator and investor portfolios,
  franchise and distributor lists of large brands.
- Maps and directory data for local and SME businesses: search the category
  in each target city.
- Customers of complementary products (not competitors): their case-study
  pages name companies with the same need.
- Each client's direct competitors: a company that sells to an FMCG
  distributor in Cairo can usually sell to the other nine.

## Finding the person

1. Contact-search tools with the DMU titles from `icp.md`, restricted to the
   company's domain. Use the title list, not a single title.
2. The company's own pages: team, leadership, about, press contacts, authors
   of blog posts and press releases (the quoted executive is often the buyer).
3. Web search for the role: `"[company]" COO OR "head of operations" OR
   "operations manager"`. Read only what the search results and public pages
   show; do not log in to or scrape professional networks.
4. Conference speaker lists and podcast guests for the industry.

Then check three things before paying to reveal contact details: the title
matches a DMU role, it is not on the title exclusion list, and the source is
recent enough that the person is likely still there.

## Confirming a signal before it earns points

Open the source and confirm all four before recording the signal:

1. **It is the right company.** Names collide ("Delta", "Al Noor",
   "National"). Match the domain, the city or the executives named.
2. **It says what the headline implies.** "Plans to raise" is not "raised".
   "Hiring" in a generic careers footer is not three open roles.
3. **The date is the event's date**, not the date the page was indexed or
   republished. Record that date.
4. **The link is the page you read.** Not a search results page, not an
   aggregator that will change tomorrow.

When the page cannot be opened and all you have is a search or news tool's
result (headline, link, publication date), the signal may still be recorded
if the headline itself states the event about this company: check 1 against
the tool's company field or domain, take check 2 from the headline's own
words, use the publication date for check 3 and say "reported on" rather
than "happened on", and use the tool's link for check 4. The table under
"Setting `signals`" in `daily-run.md` is the rule; this section is how to
apply it.

A rumour, a post with no link, or something a tool "summarised" without a
source can go in the note for the rep. It does not go in `signals`.

## Working in Arabic-speaking markets

- Companies appear under an Arabic name, an English name and a
  transliteration that varies (Al / El, -ah / -a, ou / u). Search each, and
  rely on the domain to recognise duplicates.
- Titles vary: General Manager, Managing Director, CEO and المدير العام may
  be the same seat. Chairman or رئيس مجلس الإدارة is often the real decision
  maker in family groups.
- Country domains (`.com.eg`, `.sa`, `.com.sa`, `.ae`) are a quick geography
  check; a company with only a social page and no domain is usually below a
  B2B ICP's size floor.
- Data-tool coverage of local mobile numbers and Arabic-name companies is
  uneven. Test coverage on known clients (see `tool-stack.md`) and lean on
  news, directories and exhibitor lists where it is thin.
- Working week is usually Sunday to Thursday; announcements cluster around
  major exhibitions and after Ramadan and Eid, which are also the periods to
  put in `locale.holidays`.

## Rotating so searches do not run dry

Running the same query every morning returns the same companies. Keep a
simple rotation in `icp.md` section 8:

```
Day 1: trigger A × segment 1 × country X
Day 2: trigger B × segment 1 × country Y
Day 3: trigger A × segment 2 × country X
Day 4: lookalikes of client group 1 + competitor customers
Day 5: first-party intent sweep + backlog re-check
```

Record for each recipe the date it was last run and how many qualified leads
it produced. Drop recipes that returned nothing qualified three runs in a
row, and tell the user when the productive ones are thinning: that is the
sign to open a new segment or geography.
