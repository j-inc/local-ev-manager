# Moving from HMG Card or Local EVSE Charge Manager

EV Charge Manager replaces both. They were separate repositories; now one integration serves the card
and optionally controls charging.

## From HMG Card (or Ioniq 5 Card)

HMG Card was only a card. It's now part of an integration, so you add the integration once per car.
Your dashboards don't need to change: `custom:hmg-card` and `custom:ioniq5-card` keep working with
the same options.

1. Install **EV Charge Manager** (see the [README](../README.md#installation)) and restart Home Assistant.
2. Go to **Settings → Devices & services → Add integration → EV Charge Manager**. Choose
   **Read-only** and **Hyundai / Kia Connect**, then your car.
3. Remove **HMG Card** from the Marketplace, or delete `/config/www/hmg-card.js` if you copied it by
   hand. Under **Settings → Dashboards → ⋮ → Resources**, delete any entry ending in `hmg-card.js` or
   `ioniq5-card.js`.
4. Reload the browser. In the companion app, reset the frontend cache.

Do step 3 only after step 2: the card loads only once a car is added. If you skip step 3, the old
card may load first and you'd keep seeing it.

**What looks different:** the time left while charging is now next to the finish time instead of on the
right, and there's a new button showing how old the battery reading is. To hide it, list the buttons you
want in `chips` without `source`.

## From Local EVSE Charge Manager 0.1.0

It's the same integration under a new name. Its internal name (`local_evse_charge_manager`) hasn't
changed, so your settings, entities, services and automations carry over, and **charging control
stays on**.

1. In the Marketplace, remove the old repository's download, but **don't delete the integration** under
   **Devices & services**.
2. Install **EV Charge Manager** and restart Home Assistant. If you installed by hand, replace the
   `custom_components/local_evse_charge_manager` folder instead.

> [!IMPORTANT]
> Do this with the car unplugged. Nothing holds the car at your daily limit while the integration is
> missing.
