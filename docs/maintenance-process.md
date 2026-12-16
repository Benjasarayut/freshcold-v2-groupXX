# FreshCold-v2 Maintenance Process (ISO/IEC 14764, Steps 1–4)

| ISO/IEC 14764 Step | Activities |
|---|---|
| 1. Process Implementation | Log MR in Jira, classify & prioritize |
| 2. Problem & Modification Analysis | Impact Analysis, CCB approval |
| 3. Modification Implementation | Feature branch, PyTest, PR, Code Review, Merge |
| 4. Maintenance Review / Acceptance | Acceptance test, UAT, close MR |

```mermaid
flowchart TB
  subgraph C[Client / QA Pharmacist]
    A1([Submit MR: CR-01 / Bug Report])
    R1([Notify: Rejected / Deferred])
    U1{UAT: Accepted?}
  end
  subgraph PM[Project Manager]
    P1[Log MR in Jira, classify & prioritize]
    P2{CCB: Approve MR?}
    P3([Close MR, update CHANGELOG])
  end
  subgraph TL[Tech Lead]
    T1[Impact Analysis]
    T2[Code Review]
    T3{PR approved?}
    T4[Merge PR into develop]
  end
  subgraph DEV[Developer]
    D1[Create feature branch from develop]
    D2[Implement change + PyTest cases]
    D3[Push & open Pull Request]
  end
  subgraph QA[Tester]
    Q1[Run PyTest suite + regression]
    Q2{All tests pass?}
    Q3[Acceptance test on develop build]
  end
  A1 --> P1 --> T1 --> P2
  P2 -- No --> R1
  P2 -- Yes --> D1 --> D2 --> D3 --> Q1 --> Q2
  Q2 -- No: fix --> D2
  Q2 -- Yes --> T2 --> T3
  T3 -- No --> D2
  T3 -- Yes --> T4 --> Q3 --> U1
  U1 -- No: rework --> D2
  U1 -- Yes --> P3
```
