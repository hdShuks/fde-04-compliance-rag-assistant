---
title: AML Transaction Monitoring Procedure
doc_id: POL-AML-004
classification: internal
allowed_roles: [ops_analyst, ops_approver, compliance, auditor]
owner: Financial Crime Compliance
version: 3.2
---
# Purpose
This procedure explains how Payment Operations handles alerts raised by the transaction monitoring system for cross-border and stablecoin payments at Larkspur Bank (fictional).

# Alert triage
Analysts must open every alert within 4 business hours. An alert is triaged as false positive, needs investigation or escalate. A false positive must record the reason code and the evidence reviewed.

# Escalation thresholds
Escalate to Financial Crime Compliance when the payment value is USD 50,000 or more and the counterparty is new, when three or more payments to the same beneficiary are each just below USD 10,000 within 7 days, or when the beneficiary wallet has been linked to a mixing service by the blockchain analytics tool.

# Stablecoin specifics
For transfers on the USD stablecoin rail, analysts must check the wallet risk score. A risk score above 70 requires escalation before the transfer is released. Analysts must not contact the client about the reason for an escalation.

# Record keeping
All alert decisions are retained for 5 years in the case management system.
