# Security Policy

This repository is portal (Sales Portal), ParaLogic's ordering app for sales persons and customers. We take security
issues in it seriously, especially anything that lets a customer user see or change another customer's data.

## Reporting a vulnerability

Please don't open a public issue. Report it privately through
[GitHub's private vulnerability reporting](https://github.com/ParaLogicTech/portal/security/advisories/new)
(Security tab → "Report a vulnerability").

Include the affected branch and commit, steps to reproduce and the impact you expect. We'll acknowledge the report,
keep you updated, and credit you in the advisory if you'd like.

## Issues in Frappe, ERPNext or CRM

portal runs on ParaLogic's forks of Frappe and ERPNext and on ParaLogic CRM. Report an issue in one of those to its
repository ([ParaLogicTech/frappe](https://github.com/ParaLogicTech/frappe/security/advisories/new),
[ParaLogicTech/erpnext](https://github.com/ParaLogicTech/erpnext/security/advisories/new),
[ParaLogicTech/crm](https://github.com/ParaLogicTech/crm/security/advisories/new)). If it also exists in stock Frappe
or ERPNext, please report it to Frappe as well, following [Frappe's security policy](https://frappe.io/security).

## Supported versions

Only the `version-15` branch receives security fixes.
