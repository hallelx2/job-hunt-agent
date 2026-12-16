# Picking a niche, then widening it

A niche is the role family where the owner's evidence is strongest relative to the other applicants. It decides the title line, the lead project and the sources to sweep first. Volume comes later, from the wider families; the niche is where interviews come from.

## Find the niche from the evidence

1. Count evidence rows per tag in `evidence.md`. The tags with the most dated, measured rows are candidates.
2. For each candidate, ask what is rare about the owner there. The reference owner's niche was **AI-native engineering**: they ship whole systems by directing coding agents and spend their time proving the agents' code right (review procedures, hooks, merged-PR counts with test counts). That is rarer than "full-stack engineer" and matched what AI-first teams were hiring for. A second rare thread (final-year medicine plus software) opened health-AI and clinical roles.
3. Check demand: run one sweep (`references/sourcing.md`) and count eligible postings per family. A niche with no postings open to the owner's region is a Track B (outreach) niche, not a Track A one.
4. Pick one lead niche and one or two secondary ones. Write a playbook for each in `roles.md`.

## A playbook per family

Each playbook in `roles.md` names:

- **Title line and tagline** (the CV's first line; the enum in `config.json` → `titles` must contain it);
- **Angle**: the one sentence that makes the owner the obvious hire for this family;
- **Lead order**: the projects in the order a reader of this family cares about;
- **Parts by role**: which part of a multi-part product leads for this family;
- **Tags to pull**, **skills order**, **what to cut**;
- **Limits**: what the bank cannot claim for this family (no Kubernetes, no native Swift, no quota-carrying sales), which go in `RISKS` when a posting asks.

Then set `config.json` → `pins` so each family's anchor project survives page cuts (the reference hunt pinned its code forge to every backend, platform, AI-native, founding and devtools CV after finding it on only 80 of 330 CVs).

## Widening the net

Once the niche works, add families where the owner has one genuine match, because more good applications out means better odds. The reference hunt widened on day two ("more applications out means better odds") to: solutions and forward-deployed roles, research engineering, technical writing, data engineering, part-time and fractional contracts, founding roles with cash, expert networks that pay for coding or domain review (Mercor, Turing, Outlier, Alignerr and similar), and small-business automation work (Track C). Each got a short playbook pointing at the nearest full one.

The filter stays the same for every family: eligible from the owner's region, one real match in the evidence, no conflict with the current employer, not a duplicate. A weak fit is a long shot, not a skip.

## Families to refuse

Write them down so no sweep re-adds them: equity-only or unpaid roles, competitors of the current employer, stacks the owner never shipped (and will not claim), people-manager roles if they are not one.
