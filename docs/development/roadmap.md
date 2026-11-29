# TSdantic execution roadmap

Normative project scope: [Agent Harness autonomous execution](https://github.com/vslices/agent-harness/blob/main/docs/development/autonomous-execution.md).

| Realization | State | Gate |
| --- | --- | --- |
| R00 | Complete (source inspection) | Evidence in realizations/R00.md |
| R01 | Implemented; verification pending | External object validation, simulated Agent, native Python regression |
| R02 | Lowering and schema validation verified; native integration pending | 22 Node + 17 JSON Schema tests passed; provider transformer and Agent tests pending |
| R03 | Implemented; verification pending | Two agents, validated request and response boundaries, retry/failure |
| R04–R06 | Separate repository | Delegation, service and experimental evaluation |

Do not promote R01/R02/R03 to verified until corresponding runtime tests execute successfully. Local source inspection and syntax checks are not integration verification.
