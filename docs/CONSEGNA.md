# Submission pack

Everything below is ready to paste. Nothing has been submitted. Replace the parts in `<angle brackets>`.

## One-liner

Talent Dossier turns a deep-tech job description into at most 10 people worth contacting, with evidence you can reopen.

## Description

**The problem.** A fusion or CFD startup needs someone who has already solved a very specific problem. That person rarely has a telling online profile. Their proof is in a thesis or a paper that a recruiter cannot read, let alone judge.

**What it does.** Paste a job description and confirm the requirements. Agents search papers and doctoral theses, match the works that belong to the same person, and examine the best ones. You get a dossier with at most 10 people. For each one: who they are, what they have demonstrated, what is missing, and the work to mention in your first message.

**Why you can trust it.** Every claim has an extract, a link and two dates. There are no scores. A sceptic agent challenges every candidate, and its open doubts stay in the dossier. If a source fails, the dossier says "failed", not "not found". If nobody meets the bar, the dossier is empty.

**How it is built.** LangGraph coordinates seven kinds of agents. The skills and career agents cannot see each other's results. The sceptic can object and ask for new evidence, for two rounds at most. Rules in code, not a model, decide which works belong to the same person, who enters the dossier and in what order. Spending caps are checked before every call.

**Stack.** Python, LangGraph, FastAPI, SQLite, React, Claude Sonnet 5.6 and Haiku 5.5. Sources: OpenAlex, HAL, theses.fr, arXiv.

**Reused code.** Model calls, budget register, HTTP cache, tool execution and parallel merges are adapted from our open-source project Lazarus. The README lists each piece. Everything else is new.

## Video script, 2 minutes

Record a ready-made dossier, not a live search: a full search takes tens of minutes.

| Time | On screen | Voice |
|---|---|---|
| 0:00 | Home page | "The best person for a deep-tech role often has no telling profile. The proof is in a thesis nobody on your team has time to read." |
| 0:12 | Paste a job description, open the requirements | "Paste the job description. Talent Dossier turns it into requirements, and tells you which ones public research can prove. You correct them before anything starts." |
| 0:32 | Progress page | "One agent searches papers, another theses. Rules in code decide which works belong to the same person. Then three agents examine each one: skills, career, and a sceptic." |
| 0:52 | Dossier overview, comparison | "The result: ten people at most. No scores. Demonstrated, partial, or not found." |
| 1:08 | Open a person, click an evidence mark | "Every claim opens its proof: the exact sentence, the link, when it was published and when we read it." |
| 1:25 | Sceptic's doubts, a corrected outcome | "Here the sceptic objected, and the outcome went down. Doubts that stay open are shown, not hidden." |
| 1:42 | Limits section, people left out | "It also says what it does not know, and why each person was left out." |
| 1:52 | Home page | "Talent Dossier. Ten people worth contacting, with evidence you can reopen." |

Before recording: use a dossier whose people may be shown, or the invented sample. Real names in a public video are personal data.

## Before you submit

- [ ] Decide whether the repository becomes public. It contains no real candidate.
- [ ] Put the demo online with a password: [MESSA_ONLINE.md](MESSA_ONLINE.md).
- [ ] Give judges the address and the demo password: `<address>`, `<password>`.
- [ ] Record the video and add its link: `<link>`.
- [ ] Set `CONTATTO_RIMOZIONE`, so the removal page shows a contact.
- [ ] Have someone who knows the field read the dossiers you show.
- [ ] Submit before **17 January 2027, 23:00**.
