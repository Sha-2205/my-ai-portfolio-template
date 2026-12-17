# Reflection

## What AI did well

- **Improved with clear direction:** When I gave a role, context, constraints and format in my Goa trip prompt, all four tools I compared produced noticeably better results.
- **Made plain language usable:** AI let me design features that turn everyday text, such as a buyer's request or an invoice, into structured data.
- **Saved time on writing:** It is useful for drafting property descriptions, price explanations and formal messages like my project submission email.
- **Worked well alongside code:** Letting AI handle language while pandas and Python handled calculations gave each a clear role.

## Where AI failed

- **Struggled with vague requests:** A short prompt like "Plan an itinerary to Goa" led to general answers, because the tools knew little about what I wanted.
- **Was not fully accurate:** Even after I improved the prompt, I rated the accuracy of Gemini, Claude and Copilot 4 out of 5.
- **Phrased things awkwardly:** For listings without amenities, descriptions included wording such as "without additional amenities", so I had to tighten the prompt.
- **Needed supervision:** AI can add details that are not in the data, which is why my app checks each description before showing it.
- **Did not work end to end at first:** My test log shows failures in natural-language filtering, description generation and the wrong API key test.

## What I will do differently

- I will define the role, task, context and output format before I start prompting.
- I will fix the three failed tests, re-test them and record what actually happened.
- I will re-test after every prompt change instead of assuming it worked.
- I will verify AI output against the source data before relying on it.
- I will update my documentation as I build, so the README, slides and code stay consistent.
- I will test with difficult cases early, such as missing values and empty search results.
