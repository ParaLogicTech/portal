<div align="center">
	<img src="portal/public/images/sales-portal-logo-rounded.svg" height="80" alt="Sales Portal logo">
	<h1>Sales Portal</h1>
	<h3>Ordering for sales persons and customers, built on ParaLogic's ERPNext</h3>
</div>

<div align="center">
	<a target="_blank" href="#license" title="License: GPL v3"><img src="https://img.shields.io/badge/License-GPLv3-success.svg"></a>
	<a target="_blank" href="https://www.python.org/downloads/" title="Python version"><img src="https://img.shields.io/badge/python-%3E=_3.11-success.svg"></a>
	<a href="https://github.com/ParaLogicTech/portal/actions/workflows/server-tests.yml"><img src="https://github.com/ParaLogicTech/portal/actions/workflows/server-tests.yml/badge.svg?branch=version-15"></a>
	<a href="https://codecov.io/gh/ParaLogicTech/portal"><img src="https://codecov.io/gh/ParaLogicTech/portal/branch/version-15/graph/badge.svg"></a>
	<a href="https://github.com/ParaLogicTech/portal/actions/workflows/linters.yml"><img src="https://github.com/ParaLogicTech/portal/actions/workflows/linters.yml/badge.svg"></a>
	<a href="https://github.com/ParaLogicTech/portal/actions/workflows/codeql.yml"><img src="https://github.com/ParaLogicTech/portal/actions/workflows/codeql.yml/badge.svg?branch=version-15"></a>
</div>

Sales Portal (app name `portal`) is an ordering app for phones, tablets and desktops. Sales persons use it to take
orders for their customers, and customers log in to order for themselves. Each order arrives in ERPNext as a draft
Sales Order for staff to review.

It runs on [ParaLogic's ERPNext fork](https://github.com/ParaLogicTech/erpnext) and
[ParaLogic CRM](https://github.com/ParaLogicTech/crm), and is served at `/sales-portal` on the site.

## Features

- **Catalogue**: browse Items, Item Groups and Brands in a grid or list view, with fuzzy search and filters. Item
  Groups and Brands follow the order set in Price List Settings. Items show their image, price, stock availability,
  a "New" ribbon and their mix-and-match pricing rules; new and featured items are listed first.
- **Cart and orders**: each customer has one open Cart, kept in sync across open tabs. Placing the order submits the
  Cart and creates a draft Sales Order linked to it, with the Cart's sales person in its sales team. The order list
  shows each order's status; an order can be opened, emailed with an Email Template, or reordered into the Cart.
- **Sales persons**: a desk user picks a customer and orders for them. If the user is linked to a Sales Person, the
  Cart and the Sales Order are credited to them.
- **Customer access**: customers log in as Website Users and land on the portal. They see only their own customer,
  orders, carts, contacts, addresses and sales persons, and only the items they're allowed to order.
- **Prices and stock**: prices can be shown to everyone, only when a customer is selected, or to no one, and hidden
  for individual customers. Stock availability can be shown with or without quantities, from actual or projected
  stock, or hidden.
- **Images**: item, item group and brand images are optimised for the portal when saved, and thumbnails are made for
  them.

## Setup

**Sales Portal Settings** holds the default company, stock and price display, the default list view (for staff and
for customers) and the Sales Order email template.

**Items** appear in the portal when they are enabled sales items with *Show in Sales Portal* ticked. *Hide from
Customer Portal* keeps an item for sales persons only. In the Item's Sales Portal section, *Highlight as New in Sales
Portal* shows the "New" ribbon until the *Highlight as New Until* date (a daily job clears it), and *Featured in Sales
Portal* lists an item ahead of the others.

**Customer access:**

1. Create a Website User for the customer's contact, with the *Customer* role profile (the app keeps this role profile
   in place on every migrate).
2. On the Customer's Portal tab, add the user to *Portal Users*, with their contact.
3. Optionally, on the same tab, restrict the customer to some Item Groups or hide prices from them.

A user can be a portal user of several customers. System users can't have the Customer role.

## Installation

Sales Portal needs ParaLogic's forks of Frappe and ERPNext. Create a bench and install ERPNext as described in
[ParaLogic's ERPNext README](https://github.com/ParaLogicTech/erpnext), then:

```bash
bench get-app https://github.com/ParaLogicTech/portal --branch version-15
bench --site <site> install-app portal
```

`get-app` builds the frontend. After pulling changes to `frontend/`, rebuild it with `bench build --app portal`.

Python 3.11+. `version-15` is the only maintained branch.

## Development

The frontend is a Vue 3 app using [frappe-ui](https://github.com/frappe/frappe-ui) and Tailwind CSS, in `frontend/`.
`yarn build` (which `bench build --app portal` runs) builds it into `portal/public/sales-portal` and copies the page to
`portal/www/sales-portal.html`. Both are build output and not committed. The server side is in
`portal/sales_portal/api/` (the portal's endpoints) and `portal/permissions.py` (what customers can see).

UI tests of the portal's pages are in `playwright/`. To run them on a new test site, with bench running:

```bash
bench --site <test-site> execute portal.tests.ui_test_records.make_ui_test_records
bench --site <test-site> run-ui-tests portal --headless
```

## Reporting issues

- **Bugs**: open an issue on [ParaLogicTech/portal](https://github.com/ParaLogicTech/portal/issues).
- **Security issues**: don't open a public issue. Report them privately through
  [GitHub's private vulnerability reporting](https://github.com/ParaLogicTech/portal/security/advisories/new).
  See [SECURITY.md](SECURITY.md).

## Contributing

1. Branch from `version-15` and open a pull request against `version-15` on this repository.
2. Add or update tests, and run them on a test site: `bench --site <test-site> run-tests --app portal`. Check frontend
   changes in the portal, both as a sales person and as a customer user.
3. Commit messages follow [Conventional Commits](https://www.conventionalcommits.org) (`fix: …`, `feat: …`).
   So do pull request titles: they decide the next version.
4. Fill in the "Release notes" section of the pull request template for changes users will notice, in plain words
   for System Managers. Leave it empty for tests, CI and refactors.

## Releases

Versions are `15.MINOR.PATCH`, numbered by this repository. On each day with new merges into `version-15`, the
Prepare Release workflow opens a release pull request:
- a minor release when a merged pull request's title starts with `feat`, a patch release otherwise;
- the merged pull requests' release notes, collected into `portal/change_log/v15/v15_MINOR_PATCH.md`. Edit them in the
  release pull request if needed, keeping each item on one line (GitHub's release page shows every line break).
  System Managers see them after their site is updated.

Merging it publishes the [GitHub release](https://github.com/ParaLogicTech/portal/releases).

## License

GNU General Public License v3, see [license.txt](license.txt).
