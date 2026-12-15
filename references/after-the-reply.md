# After the reply

A reply changes the job from volume to depth: one company, its people, its process, and the owner's preparation.

## Triage every reply

For each new reply, tell the owner: who wrote, what they ask for, the deadline, and the next step, in two or three lines. Classify it (interview, assessment, questions, rejection, auto-reply, scheduling) and record it in `outreach/status-overrides.json`. Draft any answer in the owner's voice from `voice-samples.md`, show it, and let the owner send it. Keep anything that might hurt the application out of the answer, under the same omit rule as the CV (the reference owner: "I do not want to mention anything that can hurt my chances with them").

Answer the owner's questions with facts from the thread and the company's own pages: when they applied, when the company answered, what the role pays (from the posting, or "not stated"), what the company does.

## Assessments and interviews

When an assessment or interview is booked, build a study pack for that company:

1. **What they will test.** Read the posting, the company's engineering blog and GitHub, the assessment platform's format (timed coding, take-home, AI voice screen) and public candidate reports. List the likely topics and the libraries in their stack.
2. **The owner's own material.** For each topic, the system the owner built that answers it, with the numbers from the evidence bank and how it works under the hood. Interviewers ask "walk me through the most complex system you built"; the answer comes from the owner's projects, not a textbook.
3. **In the owner's voice.** Write the answers the way the owner talks (short sentences, their phrases from `person.md`), because they have to say them out loud. The reference owner rejected a first study guide because "the way you said it are not the way I sound and speak and so my brain can't pick it up easily".
4. **Depth on request.** A typeset study guide (LaTeX to PDF) with worked code, diagrams and the trade-offs between alternatives the owner used (for an infrastructure screen: microVMs against Kubernetes, reverse proxies, TLS automation, hardening a VM, queues and backpressure), mapped to the owner's systems.

Done when the owner can read the pack once and answer each likely question with a system they built and a number they measured.

## Offers and rates

When asked for a rate or weekly hours, give a recommendation with the reasoning (market rates for the role and region, the platform's stated band, the owner's floor in `person.md`), not a survey.
