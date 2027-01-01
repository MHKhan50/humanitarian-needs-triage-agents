# Humanitarian Needs Triage Agents

[![CI](https://github.com/MHKhan50/humanitarian-needs-triage-agents/actions/workflows/ci.yml/badge.svg)](https://github.com/MHKhan50/humanitarian-needs-triage-agents/actions/workflows/ci.yml)

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25134621.svg)](https://doi.org/10.5281/zenodo.25134621)

Version `0.1.0`

This repository has two parts:

| Part | Folder | What it does |
|---|---|---|
| Request simulator (ReliefMesh) | repository root | Synthetic assistance requests: missing fields, duplicate flags, evidence-linked guidance, explainable urgency and stock-constrained allocation proposals |
| Yemen case study (YemenRelief) | `case-studies/yemen/` | Area- and sector-level humanitarian needs in Yemen, ranked with a transparent scoring policy |

Both parts are non-military coordination support and flag every recommendation for human review.

**Main finding (real data):** Common basic needs are found well; rarer and vaguer ones are not.

## After the inbox: quantities, stock, teams and reports

`reliefmesh_agentbench.ops` turns the triaged inbox into proposals for a person to approve; the simulator and the
case study are unchanged.

```bash
python -m reliefmesh_agentbench.ops_cli messages.csv --stock stock.csv --teams "Team A,Team B" --deliveries log.csv --retain-days 90 --lang ur
```

| Part | What it does |
|---|---|
| Quantities | household size from the message, and a week's water, food energy and covered space at the Sphere minimums (15 L, 2,100 kcal per person per day; 3.5 m² per person) |
| Missing details | the questions to ask (household size, place, main need) in English, Roman Urdu or Urdu |
| Stock | life-critical first, one matching item per request while stock lasts, shortages listed; rescue, medical and missing-person cases always go to a person |
| Teams | areas shared across teams, busiest first, with over-capacity flagged |
| Tracking | deliveries from a log, done and pending, life-critical cases still open, delay to first contact by language or area |
| Replies | acknowledgement drafts that give the 1122 emergency number |
| Care with data | phone numbers masked to the last three digits, CNICs masked, records older than a set number of days dropped |
| Outputs | donor report in English or Urdu (from messages received, not an area assessment), a needs chart, and an HXL file |

## Easy start (no terminal needed)

1. Download this repository (green **Code** button → **Download ZIP**) and unzip it, or clone it.
2. On a Mac, double-click **`start.command`** (the first time, right-click → Open, because it was downloaded).
   On Windows or Linux, run `python -m reliefmesh_agentbench.ui` after `pip install -e .`.
3. A page opens in your browser. Pick the task, choose your files, press **Run**. The result and every file it
   writes appear on the page, with download links.

The page runs only on your computer and needs the private link printed in the window; nothing is uploaded anywhere.
It is built from the command line, so it always offers exactly what the tool can do.

## Real-data study: do needs classifiers find rare, urgent requests, and do they work on direct messages?

`needs_study/needs_study.py` uses the Figure Eight multilingual disaster response messages (Haiti 2010, Chile 2010,
Pakistan 2010 floods and other events; via `community-datasets/disaster_response_messages`): 23,619 training and
2,629 test messages in English, each labelled with 35 needs categories and its source (direct message, news or
social media). One classifier per need (TF-IDF + logistic regression, class-balanced). The transfer test trains on
news and social messages only and scores on the 1,069 direct messages, the requests people send for help.

| Need | Share of test messages | Average precision | Recall | Direct messages: recall, trained on all | Trained on news + social only |
|---|---|---|---|---|---|
| water | 7.5% | 0.85 | 0.86 | 0.94 | 0.82 |
| food | 12.4% | 0.85 | 0.80 | 0.93 | 0.76 |
| shelter | 8.7% | 0.81 | 0.83 | 0.85 | 0.49 |
| medical help | 8.4% | 0.44 | 0.53 | 0.42 | 0.20 |
| medical products | 4.1% | 0.58 | 0.72 | 0.74 | 0.39 |
| search and rescue | 1.0% | 0.39 | 0.70 | 0.62 | 0.12 |
| missing people | 0.6% | 0.75 | 0.75 | 0.25 | 0.25 |
| refugees | 2.8% | 0.47 | 0.55 | 0.12 | 0.12 |
| death | 4.7% | 0.74 | 0.69 | 0.48 | 0.28 |
| money | 2.6% | 0.48 | 0.57 | 0.55 | 0.40 |
| offer | 4.5% | 0.05 | 0.00 | 0.00 | 0.00 |
| request | 19.0% | 0.82 | 0.74 | 0.84 | 0.55 |

![Needs](needs_study/results/needs.png)

Findings:

1. **Common basic needs are found well; rarer and vaguer ones are not.** Water, food and shelter reach average
   precision 0.85, 0.85 and 0.81; medical help (8% of messages) only 0.44, refugees 0.47 and search
   and rescue 0.39. "Offer" (people offering help) is never found (0.05, the same as chance).
2. **Models trained on news and social media miss direct requests for help.** On direct messages, recall of
   "request" falls from 0.84 to 0.55, shelter from 0.85 to 0.49 and medical help from 0.42 to 0.20; average precision
   drops for 17 of the 19 needs with at least 20 direct-message cases.
3. **A triage system needs training data that looks like the messages it will receive**, and its alerts for rare,
   life-critical needs (medical help, search and rescue, missing people) should go to a person, not be trusted alone.

Limits: one classical classifier; English translations of the original messages; some categories have very few
test cases (missing people 16, security 15). Kaggle CPU notebook: `notebooks/disaster_needs_cpu.ipynb`.

## Use it: relief inbox triage (English, Roman Urdu, Urdu)

```bash
python -m reliefmesh_agentbench.inbox examples/messages.csv --out queue.csv
```

For a relief desk that receives SMS or WhatsApp messages (`id,phone,time,text`). Built on the study's findings:
classifiers trained on English or on other sources miss direct requests and rare life-critical needs, so the
inbox uses transparent word lists in English, Roman Urdu and Urdu (for example *phanse, bachao, chhat pe* for
rescue; *zakhmi, haamla, saanp* for medical; *laapata* for missing people) and shows the words that matched.
Every message with a life-critical need (rescue, medical, missing person) is routed **person now**; basic needs
(water, food, shelter) are queued, higher when children or elderly people are mentioned; nothing is dropped, and
several messages from one number are grouped into one case. On the sample file, the trapped family, the woman in
labour and the missing child come first.

Limits: word lists, not a trained model, so spelling variants outside the list are missed (unrecognised
messages are kept for a person to read); the lists are a starting point to extend with a local team's real
messages.

## Request simulator

A multi-agent humanitarian response coordination research prototype. It processes synthetic assistance requests, checks missing information, flags possible duplicates, retrieves fictional guidance, ranks urgency transparently, proposes stock-constrained allocations, and audits the proposal.

## Agents
1. Intake: normalizes requests and detects missing fields.
2. Deduplication: flags similar location/category reports; never deletes them.
3. Evidence: retrieves synthetic response guidance with evidence IDs.
4. Priority: calculates an explainable urgency/vulnerability/completeness score.
5. Allocation: proposes quantities within a fictional stock ledger.
6. Equity & Safety Auditor: checks missing evidence and requires human approval.

## Safety boundary
All requests, locations, people, guidance, and inventory are synthetic. No live emergency dispatch, real aid distribution, personal data, or external agency integration. It does not provide emergency, medical, or legal advice and never approves allocations automatically. In a real emergency contact local emergency services and established relief organisations.

## macOS / VS Code setup
Clone the repository, open the `humanitarian-needs-triage-agents` folder in VS Code, then run:

```bash
/opt/homebrew/bin/python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
pytest -q
reliefmesh demo
reliefmesh benchmark --output reports/benchmark.json
```

Use `python3` if Python 3.11 is not installed at that path.

## Limitations

- **Real-data study:** One classical classifier; English translations of the original messages; some categories have very few test cases (missing people 16, security 15).
- **Use it:** Word lists, not a trained model, so spelling variants outside the list are missed (unrecognised messages are kept for a person to read); the lists are a starting point to extend with a local team's real messages.
- **Prototype:** In the prototype, all requests and stock are synthetic, so no prototype result is a field-validated claim.

## Roadmap

Open questions:

Can agent decomposition improve duplicate detection and missing-field identification? Can explainable priority ranking improve consistency? Can an allocation agent respect hard stock constraints while an independent auditor catches unsupported proposals?

Expand synthetic scenarios with noisy descriptions, duplicate reports, conflicting requests, missing data, and stock shocks. Compare single-pass, rule-based, and multi-agent baselines. Evaluate duplicate precision/recall/F1, NDCG@K, unmet-need rate, stock violations, allocation disparity, abstention, latency, and cost. Obtain humanitarian logistics expert review before making empirical claims.

Current six-case results are smoke-test diagnostics, not field validation.

## Development

```bash
make install   # dependencies
make test      # unit tests
make lint      # ruff lint and format check
make run       # reliefmesh --help
make docker    # build the image and run the CLI
```

Every push runs lint and tests on Python 3.10 and 3.12 (GitHub Actions).

## Vulnerable people first, one household, a field page

- **Vulnerable people first:** requests that mention children, elderly people, a disabled family member or a
  pregnancy (in English, Roman Urdu or Urdu) score higher, and come first among requests of equal urgency.
- **One household:** messages from different phones that give the same household id or the same address are read
  as one household, with the other numbers listed, so a family is neither served twice nor missed.
- **Requests from social media:** the tweet desk in
  [climate-disaster-response-agents](https://github.com/MHKhan50/climate-disaster-response-agents) writes useful posts
  in this inbox's format (`desk triage posts.csv --relief relief.csv`), so requests seen online join the same queue.
  Plural forms such as "roofs", "rooftops", "boats" and "stranded" now count as rescue words.
- **SMS, WhatsApp and forms together:** give several exports at once
  (`python -m reliefmesh_agentbench.inbox sms.csv whatsapp.csv form.csv`). Each message keeps its channel.
- **Voice messages:** a row with an `audio` file and no text is transcribed on the computer with faster-whisper
  (Urdu, Punjabi, Pashto, English). If that is not possible, the message goes straight to a person to listen to,
  because an unheard voice note could be a rescue call.
- **Field page:** `python -m reliefmesh_agentbench.inbox messages.csv --page relief.html` writes an offline phone
  page of the queue, with search and a Done mark kept on that phone only. A person decides every delivery.


## Use it as an MCP server

MCP (Model Context Protocol) is the open standard agents and AI apps use to find and call each other's tools.
`reliefmesh-mcp` (or `python -m reliefmesh_agentbench.mcp_server`) starts reliefmesh-agentbench as an MCP server over stdio, with no extra packages:
its commands become tools that MUAVİN, other agents, or any MCP client can call. Commands that serve, send, publish
or delete are not offered, so a person still takes those steps. A client configuration looks like:

```json
{"mcpServers": {"reliefmesh": {"command": "reliefmesh-mcp"}}}
```

## Authors

**Muzammal Hussain**

Software engineer, data scientist and AI researcher based in Glasgow, United Kingdom (ORCID: [0009-0001-2570-5686](https://orcid.org/0009-0001-2570-5686)).

## Messages in more languages

Besides English, Roman Urdu and Urdu, the inbox recognises needs in Arabic, Turkish, Persian, Pashto and Sindhi from
short keyword lists (`src/reliefmesh_agentbench/lexicon.py`, open to correction by native speakers).

## Households with no phone

Needs reported for a household without a phone (by a neighbour, a community focal person or a field visit; leave
the phone empty and give a household or address) are marked "visit in person". `--visits visits.md` lists them by
area for the teams, since an SMS reply would never reach them.

## What if: the relief plan played out

`python -m reliefmesh_agentbench.ops_cli messages.csv --stock stock.csv --teams "A,B" --simulate 14
--daily food_packs=40,water_units=60` plays the real queue out day by day under three rules (first come, most
urgent, fair by area): households served, when the last life-critical household is reached, waits, and the gap
between areas, with a chart. A planning aid; people approve every delivery.
