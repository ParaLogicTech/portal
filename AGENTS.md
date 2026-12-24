# Agent instructions

This repository is **portal** (title "Sales Portal"), ParaLogic's ordering app for sales persons and customers. It
runs on ParaLogic's forks of [Frappe](https://github.com/ParaLogicTech/frappe) and
[ERPNext](https://github.com/ParaLogicTech/erpnext), and on [ParaLogic CRM](https://github.com/ParaLogicTech/crm),
not on stock Frappe or ERPNext. Those forks differ from upstream, and ERPNext's in particular has diverged a lot.
Documentation for stock ERPNext, and your own knowledge of it, often doesn't match: read the code of the apps on this
bench.

## Where it sits

frappe fork → crm → ERPNext fork → **portal**. Dependencies point downward: portal may use erpnext, crm and frappe,
never an app above it.

## Layout

- `frontend/`: the Vue 3 + frappe-ui + Tailwind app. `yarn build` (run by `bench build --app portal`) writes it to
  `portal/public/sales-portal` and copies the page to `portal/www/sales-portal.html`. Both are build output and
  gitignored. `portal/www/sales_portal.py` gives the page its context and refuses guests and users who are neither
  system users nor Customers.
- `portal/sales_portal/api/`: the whitelisted endpoints the frontend calls (items, customers, cart, orders, sales
  persons, settings).
- `portal/sales_portal/doctype/`: Cart (with Cart Item), Customer Portal User and Sales Portal Settings. A Cart is a
  selling transaction (it subclasses erpnext's `SellingController`); placing an order submits it and maps it to a
  draft Sales Order.
- `portal/permissions.py`: what Customer users can see. `hooks.py` registers its `has_permission` and
  `permission_query_conditions` functions for Customer, Item, Item Group, Brand, Sales Person, Sales Order, Cart,
  Contact and Address.
- `portal/overrides/`: hooks into other apps' DocTypes, one `<doctype>_hooks.py` / `.js` per DocType (flat layout).
- `playwright/`: UI tests of the portal's pages. `support/` has the page helpers and makes each test's records,
  `portal/tests/ui_test_records.py` makes the ones they share. CI runs them (`ui-tests.yml`).

## Permissions

- System users keep their normal desk permissions. Customer users (Website Users listed in a Customer's Portal Users)
  are limited to their own customers' records and the items allowed for them.
- Every endpoint must check permission on what it reads or changes (`check_permission`, `check_customer_permission`,
  or `frappe.get_list`, which applies the permission query conditions). Don't use `ignore_permissions` or raw SQL on
  data a customer passes in without checking access first.
- Hide prices from responses with `remove_prices_from_transaction` / `are_item_prices_hidden`, not only in the
  frontend.

## Rules for changes

- **Branch** from `version-15` and target `version-15` in pull requests.
- **Style**: tabs, double quotes. ruff `check --fix` and ESLint (with ESLint Stylistic and eslint-plugin-vue) fix
  `.py`, `.js` and `.vue` files but don't reformat them. Run `pre-commit install` once per checkout. Code conventions (comments, names, rounding, form scripts, …) follow
  [erpnext's `AGENTS.md`](https://github.com/ParaLogicTech/erpnext/blob/version-15/AGENTS.md#conventions).
- **Tests**: add or update tests for changes to permissions, carts, orders and prices. Extend `PortalTestCase`
  (`portal/tests/utils.py`), which has customers, users and items to test with. A test goes in the test module of the
  DocType it's about, or in `portal/tests/`. Run them with `bench --site <test-site> run-tests --app portal` on a site
  with only portal and the apps it needs, never on a copy of a client's site. Changes to
  the portal's main flows get a UI test in `playwright/tests/`. Check other frontend changes in the portal itself, as a
  system user and as a customer user.
- **Custom Fields** on other apps' DocTypes are listed by name in the `fixtures` filter in `hooks.py`. Add new ones to
  that list and export with `bench --site <site> export-fixtures --app portal`.
- **Patches** go in `portal/patches.txt` and must be idempotent. Keep old patches.
- **DocType changes**: save through the Desk or `bench console` in developer mode, which exports the JSON. Don't
  hand-edit DocType JSON.
- **Commit messages** follow Conventional Commits (`fix: …`, `feat: …`, `docs: …`), one subject line. So do pull
  request titles: `feat` makes the next release a minor one, anything else a patch.
- **Release notes**: a pull request users will notice fills in the template's "Release notes" section with one short
  sentence for System Managers on what they'll notice, no code names. Leave it empty for tests, CI and refactors.
  Outside a release pull request, don't edit `__version__` or `portal/change_log/`: the Prepare Release workflow
  writes them (see README "Releases").
- **No customer details**: don't name clients or quote client data in code, comments, commits or pull requests.
  Describe cases generically.
