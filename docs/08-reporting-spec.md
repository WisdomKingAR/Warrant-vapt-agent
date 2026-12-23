
## Changes on 23 Dec 2026

1. Findings are listed worst first. Rejected findings are listed apart with the reason and counted nowhere.
2. The report lists every step with its result and, for active checks, who approved it, when and why.
3. Coverage warnings appear for steps that did not finish and for a target that stopped answering during a step.
4. A Nikto file finding is rejected when the site returns the same page for a made up address.
5. The wildcard CORS result from ZAP and Nikto is one finding with both sources. Other overlaps between tools are not merged.
