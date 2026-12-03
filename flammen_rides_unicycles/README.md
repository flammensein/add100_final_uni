# Flammen Rides Unicycles

A Python-based prototype for configuring and customizing a unicycle build from a catalog of parts, brands, sizes, and options. This project models the core workflow of a product configurator: selecting a model, matching compatible components, generating a customized order summary, and preparing the data needed for checkout and invoicing.

## Overview

Flammen Rides Unicycles is a learning-focused project designed to demonstrate:

- structured product data in a JSON catalog
- menu generation from inventory catalogs
- component compatibility rules
- interactive customization flow
- order data collection for billing and shipping
- JSON export of configuration data

The project is built as a prototype and is intended to reflect best practices for maintainable, readable code and clear product-data organization.

## Streamlit web app

From the repository root, install the dependency and run the app:

```bash
python3 -m pip install -r flammen_rides_unicycles/requirements.txt
python3 -m streamlit run flammen_rides_unicycles/streamlit_app.py
```

The guided build uses the same catalog and component compatibility rules as the
command-line app. Customers confirm their build before entering billing and
shipping details. Payment selections are recorded but no payment is processed.
Separate shipping details are retained when toggling the billing-address
option. Switching sidebar views while an order is in progress asks for
confirmation before discarding the draft.

The **Manage orders** sidebar option allows an administrator to view, edit, and
delete saved orders. To enable it locally, create `.streamlit/secrets.toml` in
the repository root with a strong, unique password:

```toml
admin_password = "replace-with-a-strong-unique-password"
```

Keep this file out of Git; never commit a real password. In Streamlit Community
Cloud, set the same `admin_password` key in the app's secrets settings instead.
Without a valid secret, order management is disabled. The shared-password
login is for this prototype and does not provide production-grade
authentication, rate limiting, or individual administrator accounts.

Orders remain in the local `orders.json` file. Community Cloud's local storage
is not durable, and JSON file updates are not safe for concurrent writers.
Use fictional customer information for demonstrations; use durable,
appropriately protected storage and production authentication before handling
real customer orders.

## Project Status

This project is currently in an educational/prototype stage. It contains multiple iterative versions of the customization flow and archived backups, which is common in early-stage development. Some scripts are likely incomplete or transitional, and the codebase should be treated as a working learning project rather than a production e-commerce platform.

## Features

- Unicycle brand and model selection
- Wheel size and tire compatibility filtering
- Rim, saddle, seatpost, crank, and pedal selection
- Optional brake support logic
- Billing and shipping information collection
- Structured order data for final review
- Persistent order history in `orders.json`
- Top-level menu to create, view, update, and delete orders
- Versioned development history in the backup folder

Seatposts must match the selected frame model's `seatpost_diameter_mm` and the
saddle's mount style; seatpost `compatible_brands` entries are not used for
matching. Frames without an available compatible seatpost and saddle are
excluded from the frame menu, and saddles without a matching seatpost are
excluded from the saddle menu. Missing or invalid frame diameters are reported
as catalog errors rather than guessed. The QX RGB 29 currently has only a
Pivotal seatpost in the catalog.
After a configuration edit, existing components are checked for compatibility.
If another section must change, the customer can update it or cancel the edit.
Editing billing also prompts the customer to review shipping.
The configurator displays the selections made so far before each build section
and when editing sections.

Frame seatpost-diameter references:

- Nimbus [Hatchet 27.5](https://www.unicycle.co.uk/product/27-nimbus-hatchet-muni-unicycle-grey/)
  and [Oracle frames](https://www.unicycle.co.uk/product/nimbus-oracle-disc-unicycle-frame/):
  25.4 mm.
- [Kris Holm frames](https://www.krisholm.com/en/gear/component/frames):
  27.2 mm.
- QU-AX Muni [24](https://jwseurope.com/muni-mountain-unicycles/261-qu-ax-muni-24-unicycle.html)
  and [27.5](https://qu-ax.de/catalog/QU-AX-Muni-584-mm-275-black): 25.4 mm;
  [QX RGB 29](https://www.circus-expert.com/qx-rgb-muni-29-inch-with-disc-brake-red.html):
  31.6 mm.
- [Mad4One URC frames](https://www.mad4one.com/gb/frames/520-mad4one-frame-muni-m.html):
  25.4 mm.
- Club [20](https://www.unicycle.co.uk/product/20-club-freestyle-unicycle-with-white-tyre/)
  and [24](https://www.clubunicycles.com/24-club-freestyle-unicycle/):
  25.4 mm.
- The [QU-AX Pivotal seatpost](https://qu-ax.de/catalog/QU-AX-Pivotal-Seatpost-aluminum-316-mm)
  is 31.6 mm in diameter and 500 mm long.

The configurator checks the listed diameter and mount specifications, not every
physical fit or safety requirement. Verify parts and clamp compatibility against
the exact frame and component versions before assembly.

## Product Catalog

`product_catalog.json` is the current source of truth for product data.
`dictionaries.py` uses `get_catalog()` to lazily load and cache it via
`load_catalog()`, avoiding catalog disk I/O at import time. The loader validates
the JSON object and required sections, raising a clear `RuntimeError` if the
file is missing, unreadable, or invalid. The app does not need a database
connection in this mode.

Edit `product_catalog.json` when changing the catalog. The older `menu.json`
export and its menu utilities are archived in `backup003`.

## Order History

Submitted orders are appended to `orders.json` in this folder. Each order starts
with its invoice number, followed by the configuration, customer and shipping
details, and financial totals. The human-readable invoice, with the invoice
number at the top, is displayed before the customer confirms submission.
`order_storage.py` provides functions to read, create,
update, and delete saved orders; writes replace the JSON file atomically so an
interrupted save does not leave a partially written order history.

## Deferred MySQL Migration

The MySQL migration is paused. Its schema, seeder, optional driver requirements,
and related tests are archived in `backup003` for later. The application
currently reads from the JSON file.

## Directory Structure

```text
flammen_rides_unicycles/
├── backup001/                  # Archived project files
├── backup002/                  # Archived project files
├── backup003/                  # Deferred and unused files
├── checkout.py                # Billing, shipping, invoices, and totals
├── configurator.py            # Component selection and compatibility checks
├── dictionaries.py            # Loads the JSON catalog for Python callers
├── main.py                    # Application entry point and top-level menu
├── order_management.py        # Build, review, edit, and saved-order workflows
├── order_storage.py           # Persistent order history and CRUD operations
├── pos_defaults.py            # POS constants
├── product_catalog.json       # Source-of-truth product catalog
├── requirements.txt           # Streamlit dependency
├── streamlit_app.py           # Web configurator and order management
├── orders.json                # Created when the first order is submitted
├── ui.py                      # Shared prompts and configuration display
└── README.md                  # Project documentation
```