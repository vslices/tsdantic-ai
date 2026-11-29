# TSdantic execution roadmap

Normative project scope: [Agent Harness autonomous execution](https://github.com/vslices/agent-harness/blob/main/docs/development/autonomous-execution.md).

| Realization | State | Gate |
| --- | --- | --- |
| R00 | Complete (source inspection) | Evidence in realizations/R00.md |
| R01 | Implemented; verification pending | External object validation, simulated Agent, native Python regression |
| R02 | Next | TypeScript lowering, valid and invalid schemas, provider compatibility |
| R03 | Pending | Two agents with validated request and response boundaries |
| R04–R06 | Separate repository | Delegation, service and experimental evaluation |

Do not promote R01/R02/R03 to verified until corresponding runtime tests execute successfully. Local source inspection and syntax checks are not integration verification.
