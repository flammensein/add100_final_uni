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

The app's dark workshop theme is configured in `.streamlit/config.toml`.
Run it from the repository root so Streamlit loads that configuration.
The layout responds to screen width rather than identifying browsers by name:
on narrow screens, columns stack, buttons expand, and invoices wrap.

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

### Streamlit pricing

The web app uses the `PRICING` section of `product_catalog.json`, not the
command-line app's $450 placeholder. Reference prices include user-approved
entries and provisional estimates. Checkout and build-changing edits require
complete approved prices and included-component identities for the selected build.
`pricing-research.csv` records replacement estimates and
stock-component credits. Some catalog entries
do not identify a purchasable SKU.
This class project assumes all catalog inventory is available regardless of
supplier stock status. Supplier availability notes are historical research
context, not app inventory restrictions; compatibility and pricing still apply.
The KH20 trials rim requires a tire for a 19-inch rim: some tires called
"20-inch trials" fit it, but a regular 20-inch tire does not. The KH20
model offers the 19-inch Maxxis Creepy Crawler rather than generic 20-inch
tires. Its brake-free default is an app assignment; the listing does not
state whether a brake is included. Clamp and pedal credits use proxies.
Confirm model versions, specifications, fit and included parts before quoting.
Prices converted from EUR or GBP use the ECB's 2026-12-03
[USD](https://www.ecb.europa.eu/rss/fxref-usd.html) and
[GBP](https://www.ecb.europa.eu/rss/fxref-gbp.html) reference rates. Foreign
listings may include VAT; these reference prices exclude shipping and are not
U.S. retailer quotes. Source notes retain any product or availability caveats.
One price is applied to every listed saddle width when the source has only one
price. Brake-only and rotor reference prices are stored separately and do not
stand in for a complete brake-and-rotor price.
Replacement estimates include different-size or different-product proxies,
including a 19-inch trials tire as the price reference for a regular 20-inch
tire; they are not interchangeable. The custom handle-leather estimate uses a
kit that also contains a cushion and cover. Some saddle references already
include a leather strip, so charging the separate customization estimate may
overlap the reference bundle; these are classroom estimates, not verified
itemized prices. Brake combinations use a single brake plus a rotor estimate,
except the rim-brake HS33 and the half-set Bengal 160 mm reference. Some use
different-brand rotor or brake proxies. Adapters are excluded and neither rotor
nor mounting compatibility is established.
The Hatchet 27.5 app defaults to the user-identified black Nimbus Stadium
Medium saddle. Its app-assigned brake is a
Shimano Deore M6100 with a 180 mm
SM-RT66 rotor, assigned by user decision rather than verified as stock.
The user treats this brake and rotor as included in the $800 starter price;
the approved replacement credit is $124.50 and excludes the adapter.
Confirm the hub's rotor interface and the required IS-to-post mounting adapter
before installation; the app records rotor diameter rather than rotor model.
Nimbus removable-pin plastic pedals are selectable separately from the
molded-stud option. The user approved using them as the Hatchet stock default
and their $30 reference price as its credit; the starter listing gives no SKU.
The Hatchet's polished VCX Plus cranks are selectable with a $120 credit. The
current policy applies the $24 non-black surcharge to their silver finish.
Its 300 mm Nimbus seatpost and red DoubleQuick clamp are the app defaults;
the red clamp also incurs the $24 non-black surcharge. The app defaults to no
custom handle leather without claiming the factory handle material.
Its stock Maxxis Minion FBR 27.5 × 3.8 tire is selectable for the Hatchet
only; its $128.33 selling price and credit average three user-approved search-result prices
whose current values could not be verified directly. Other tire compatibility
checks still use wheel size and do not establish frame clearance.
The stock Hatchet 27.5 rim is selectable for that model; its $90 selling price
and replacement credit are user-approved provisional references from a 26-inch rim, not a
verified price for the 27.5-inch rim.
The Oracle 24 defaults to its listed Innova tire, 492 mm ERD rim, orange
clamp, and gray 150 mm cranks. Its orange Stadium Medium saddle, aluminum
seatpost, removable-pin pedals, and M6100/SM-RT66 brake are app assignments,
not verified factory specifications. The tire's $56.21 price uses a different
Duro tire as a proxy; the rim's $93.60 price uses a 482.5 mm ERD version as
a proxy. Both prices and their replacement credits are provisional. The
default subtotal includes $24 each for the orange saddle, orange clamp, and
gray cranks; brake mounting fit remains unverified.
Oracle 29 and 36 use app-assigned Stadium saddles, removable-pin pedals, and
Shimano brakes where the source does not identify an exact model. The Oracle
29 rim reference has no stated ERD. The Oracle 36 Stealth2 rim's $151.47
selling price and credit use a search-indexed black braking-surface version
as a provisional proxy; its page could not be verified directly. Brake
mounting fit remains unverified for both.
KH mountain and road defaults use app-assigned Medium Fusion One saddles,
clear Wellgo pedals, and Shimano M6100 brakes. The KH24 rim's credit and
selling price use a different-ERD rim as a provisional proxy. The KH36 tire
is app-assigned as the Lite version. Brake and rotor prices exclude adapters;
hub and mounting fit remain unverified.
Club 20 and 24 default to their listed sizes, steel posts and United cranks.
Club Logo saddle widths and the absence of brakes are app assignments.
Their tire and rim prices and replacement credits use different-product
proxies; the 24-inch tire proxy is half a bundle that also includes tubes.
Qu-Ax Muni 24 and 27.5 use assigned saddle widths, pedal models and no-brake
defaults; their rim and clamp credits use proxies. The RGB 29 specifications
are based on a search-indexed listing that may differ from the priced model;
its rim and 160 mm Shimano brake are app assignments and brake fit is unverified.
Mad4One 24 uses a non-disc Fat model as a provisional price and default-parts
reference; its match to the catalog frame and 4-inch tire clearance are
unverified. The 27.5 and 29 references are road models, not confirmed Muni
versions. Saddle, seatpost, clamp and rim prices use proxies; saddle width,
and for the road references pedals and no brakes, are app assignments.
The app warns about these uncertainties; disc and other physical fit must
be verified before assembly.
For the five previously listed price choices, the catalog uses the arithmetic
mean of the supplied USD prices, rounded half up to cents. The catalog retains
the individual prices and sources; one USD value was supplied by the user
without a recorded exchange rate.

The web quote adds the starter price and the difference between each selected
replacement and its original included component, avoiding double charging.
Cheaper replacements receive a credit for the approved price difference.
Each
selected non-black cushion, handle leather, clamp, rim, crank or pedal color
adds $24; frame colors are excluded. Tax is calculated at 8%, rounded to cents;
shipping is added afterward. A saved, unchanged build retains its original
subtotal and tax when shipping changes. Changed builds are repriced and must
be confirmed. Invoices include selected component colors, seatpost length and
brake rotor diameter. Orders with web pricing must be edited in Streamlit, not the
command-line app.

Prices are in integer cents. Within `PRICING`, `starters` maps the
compact JSON array key `[brand, model]` to `price_cents`, `source`, and an
`included` dictionary. That dictionary must contain `tire`, `saddle`,
`seat_post`, `clamp`, `rim`, `cranks`, `pedals`, `brakes`, and
`handle_leather`. Each entry has a compact JSON array `key` and a `source`;
replacements also require the original component's `price_cents` for its
credit. `parts` maps each category to compact JSON array keys with
`price_cents` and `source`. Generate keys with `pricing.part_key(...)`:

- Tire: tire display name; saddle: model and width; seatpost: model and length.
- Clamp and pedals: name; rim: model and wheel size; cranks: model and length.
- Brakes: model and rotor size, or `part_key("None")`.
- Handle leather: `part_key("Custom handle leather")` or `part_key("None")`.

An unselected option can have a zero original credit with an explanatory
source. Include a black/base price for selected custom handle leather; the
color surcharge is separate. Before quoting, verify product specifications,
fit, and stock-component identities, particularly where a reference listing
differs from the catalog. Existing orders without a financial snapshot cannot
be repriced silently.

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
as catalog errors rather than guessed. The QX RGB 29 offers both a Pivotal
seatpost and a standard-mount QX RGB seatpost.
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
- The [QX RGB standard seatpost](https://qu-ax.de/catalog/QX-rgb-seatpost-316-mm-blue)
  is 31.6 mm in diameter and 350 mm long.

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