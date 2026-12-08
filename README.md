# roofing-quote

How to run:
    python quote_calc.py

Keep prices.json and order.json in the same folder as this file.

What it does:
    Builds a roofing materials quote from the prices in prices.json and
    the order in order.json, then prints it with delivery, GST and PST.

    a - quote from area: works out shingles, capping, starter, bigfoot and
        ice and water from the roof size, then adds the accessories.
    l - quote from list: quotes the exact quantities in quote_from_list,
        plus the accessories.
    r - reset order file: writes a blank order.json to fill in.
    q - quit

    Edit order.json between quotes. It's reloaded each time, so you don't
    need to restart. Set delivery_type to "" for a materials-only quote
    with no delivery fee.
"""
