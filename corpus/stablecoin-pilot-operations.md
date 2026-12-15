---
title: USD Stablecoin Settlement Pilot Operating Procedure
doc_id: OPS-DA-001
classification: internal
allowed_roles: [ops_analyst, ops_approver, compliance, auditor, treasury]
owner: Digital Assets
version: 0.9
---
# Overview
The pilot lets eligible corporate clients settle USD payments in the bank's regulated stablecoin, USDL (fictional), on a permissioned ledger.

# Operating hours
The ledger settles 24 hours a day, 7 days a week. The core banking ledger posts in batches on business days, so timing breaks over weekends are expected and should clear on the next business day.

# Reversals
A transfer cannot be cancelled once final. A mistaken transfer is corrected with a new reversing transfer that references the original transaction hash. Analysts must link the reversal to the original in the workbench.

# Limits
The per-transfer limit in the pilot is USD 2,000,000. The daily limit per client is USD 10,000,000. Treasury tops up the issuance float when it falls below USD 15,000,000.
