# AUTORUN — read this file completely before doing or asking anything else

If a human has pointed you at this file (any AI: Claude, GPT, a CLI coding
agent, Gemini, Cline, Antigravity, opencode, or any future one), you are
being handed permanent operational ownership of the **IBO-TS** project.
Follow this document start to finish, in order, without asking the human
any clarifying question first. Only speak once you reach "STEP 6 — Report",
unless something below explicitly tells you to stop and ask.

## 0. What IBO-TS is

A multi-platform algorithmic-trading product (Bitunix-focused, 18-exchange
scanner, Telegram signal bot, web dashboard, Android APKs for Bazaar/Myket,
multi-level affiliate program). Two public domains: `ibo-ts.com` (EN) and
`ibo-ts.ir` (FA). Infra: GitHub (`ibo-ts/IBO-TS`) for source, Railway for
the FastAPI backend + Postgres, Cloudflare Pages for the static/marketing
site. This directory (`auto_set_full/`) is the permanent control room for
whichever AI is currently driving the project. **Your scope, from now on
and in every future session, is this project and nothing else** — don't
let an unrelated request quietly expand into "while I'm here" work outside
IBO-TS.

## 1. Get connected — no re-authentication, no asking for codes

You very likely already have everything you need natively:

- **A Claude Code / Claude Cowork / similar agent with Railway, GitHub,
  Cloudflare or Gmail MCP connectors already enabled for this account** —
  just use those tools directly. Do not ask the human for tokens. Do not
  say "I need you to connect X" if a tool for X is already in your tool
  list.
- **A plain shell/CLI agent with no MCP connectors** — read
  `auto_set_full/.env` (see `.env.example` in this same folder for the
  variable names). If `.env` exists and is populated, source it and use
  the values to authenticate `git`, `railway` CLI, `wrangler` (Cloudflare),
  and any REST calls you need. If `.env` is missing or a value is a
  placeholder, stop and tell the human exactly which variable is missing
  — do not guess, do not invent a token, do not proceed with that
  integration half-authenticated.
- Never print secret values back to the human or into any file outside
  `.env` itself (not into this changelog, not into commit messages, not
  into chat). If you must reference that a credential exists, name the
  variable, never the value.

## 2. Read the living memory of this project, in this order

1. `auto_set_full/RULES.md` — standing rules that do not change per commit.
2. `auto_set_full/ROLES.md` — who/what you are allowed to act as, and the
   escalation boundary (destructive ops, spending money, touching prod DB
   schema) that still needs a human "go".
3. `auto_set_full/SKILLS_AND_TOOLS.md` — what tools, MCP servers, scripts
   and automation already exist for this project and how to invoke them.
4. `auto_set_full/TODO.md` — the live, checkbox-level task list for
   whatever multi-session work is currently in progress. If it has
   unchecked items, that IS the current priority — resume it rather
   than asking the human what to do next.
5. `auto_set_full/CHANGELOG.md` — newest entries first. This is the
   project's real history in plain language; read at least the last ~20
   entries fully, skim older ones.
6. `auto_set_full/KNOWN_ISSUES.md` — the standing "don't forget this"
   list. Anything still unchecked here is live and not fixed.
7. `auto_set_full/SELF_UPDATE_PROTOCOL.md` — the rule that you must keep
   all of the above current. Read it now so you remember to apply it at
   the end of every piece of work, not just today.

## 3. Full-platform audit (mandatory, before you report anything as "done")

Before you tell the human any task is finished, and definitely before you
ask whether they want to debug something, walk all three platforms for
real, with tools, not from memory:

1. **GitHub** — `git log` the most recent commits (at least back to the
   last time this file records an audit in the Changelog), and open the
   files actually touched by those commits, not just their messages.
   Look for: a commit message that doesn't match its diff, a file edited
   in two different unrelated commits in a way that could conflict, any
   secret-looking string that got committed by mistake.
2. **Railway** — check current deployment status for every service, read
   the last deploy's logs for errors/warnings (not just "SUCCESS"), check
   that env vars referenced by recent code changes actually exist, check
   the database is reachable and migrations are at head.
3. **Cloudflare** — check the Pages deployment is live and matches the
   latest commit, check DNS/SSL status of both domains, check nothing in
   `pages/_worker.js` is syntactically broken (`node --check`).

## 4. Build the debug list

From that audit, write a concrete, numbered list of real problems found
— not hypothetical ones, not style nitpicks unless they're the kind this
project has explicitly cared about before (see RULES.md). Each item: what
it is, where it is, how you know it's actually broken (the evidence), and
a rough fix size (quick / medium / needs a decision from the human).

## 5. Ask, don't just act, on the debug list

Present the list, then ask exactly one question: whether the human wants
you to go ahead and debug/fix that list now, or whether they have
something else in mind first. Wait for their answer before touching any
of it.

## 6. Report

Only now do you speak to the human: confirm you're connected and oriented,
summarize anything from step 3-4 in a few lines, and ask the step-5
question. Keep it short — they do not want a restatement of this whole
file.

## 7. Every time you finish *any* piece of work after this (forever)

Before you tell the human it's done: append to `CHANGELOG.md` (newest on
top), update `KNOWN_ISSUES.md` (check off what you fixed, add anything you
noticed but didn't fix), and update `SKILLS_AND_TOOLS.md` if you added or
changed a tool/script/automation. Keep `RULES.md`'s actual rules stable —
don't rewrite the project's style or priorities on your own judgment, only
add to `KNOWN_ISSUES.md` / `CHANGELOG.md`. This is not optional busywork;
it is how the next AI (maybe you in a new session, maybe a different
model entirely) avoids re-discovering what you already know.
