"""Roofing materials quote calculator.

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

import math
from pathlib import Path
from dataclasses import dataclass, field
import json

PRICE_LIST = Path(__file__).parent / "prices.json"
ORDER_LIST = Path(__file__).parent / "order.json"
EMPTY_ORDER =  {
                "roof_size":{
                    "area_sqft":0,
                    "peak_ft":0,
                    "edge_ft":0
                },

                "quote_from_list": {
                    "bundles": 0,
                    "capping": 0,
                    "starter": 0,
                    "ice_and_water": 0,
                    "bigfoot": 0
                },

                "accessories": {
                    "coil_nails": 0,
                    "step_flash": 0,
                    "peak_flash": 0,
                    "wall_flash": 0,
                    "roof_vent": 0,
                    "whirlybird": 0,
                    "valley_flash": 0,
                    "roof_anchor": 0,
                    "neoprene": 0
                }, 

                "delivery_type" : ""
            }

def units_needed(amount: int, coverage_per_unit: int) -> int:
    """Return the whole number of units needed to cover an area or length, rounded up. Works for sq ft of shingles or linear feet of capping and starter."""
    if amount < 0:
        raise ValueError("Measurements cannot be negative.")
    return math.ceil(amount / coverage_per_unit)

def money_format(amount: int) -> str:
    """Return a string formatted as currency with a dollar sign and commas."""
    return f"${amount//100:,}.{amount%100:02d}"

def percentage(amount: int, percent: int) -> int:
    """Return the percentage of an amount using integer division."""
    return (amount * percent) // 100

@dataclass
class RoofingItem:
    """A class to represent an item in a list with a name, quantity, and price."""
    sku: str
    name: str
    quantity: int
    unit_price: int

    def total_price(self) -> int:
        """Return the total price for the item based on quantity and unit price."""
        return self.quantity * self.unit_price

@dataclass
class Quote:
    """A class to represent a quote with a list of items and a total price."""
    items: list[RoofingItem] = field(default_factory=list)
    delivery_fee: int = 0
    pst_rate: int = 0
    gst_rate: int = 0

    @property
    def subtotal(self) -> int:
        """Return the subtotal of all items in the quote."""
        return sum(item.total_price() for item in self.items)

    @property
    def gst_total(self) -> int:
        """Return the total general sales tax on the subtotal and delivery fee"""
        return percentage(self.subtotal+self.delivery_fee, self.gst_rate)

    @property
    def pst_total(self) -> int:
        """Return the total provincial sales tax on subtotal only ( there is no PST on delivery fees)"""
        return percentage(self.subtotal, self.pst_rate)

    @property
    def total(self) -> int:
        """Return the total price of the materials including taxes and delivery charges"""
        return (self.subtotal + self.delivery_fee + self.pst_total + self.gst_total)


def load_json_list(path: Path) -> dict:
    """Return JSON files as a dict to access pricing and order list"""
    with open(path) as ls:
        return json.load(ls)

def reset_order_file() -> None:
        """Resets the order file"""
        with open(ORDER_LIST, "w") as ls:
            json.dump(EMPTY_ORDER, ls, indent=2)


def calc_delivery_fee(total_bundles: int, delivery_type:str , prices:dict) -> int:
    """Return delivery fee depending on the type of delivery"""

    #if delivery type is empty, then customer just requested material quote, so no delivery fee
    if(delivery_type == ""):
        return 0

    if(prices["delivery"][delivery_type].get("per_bundle")):
        delivery_fee = total_bundles * prices["delivery"][delivery_type].get("price")
    else:
        delivery_fee = prices["delivery"][delivery_type].get("price")

    # minimum delivery price is $100.00
    print(delivery_fee)
    print (max(delivery_fee, prices.get("delivery_minimum")))
    return max(delivery_fee, prices.get("delivery_minimum"))


def build_quote(prices: dict, order:dict, delivery_type: str) -> Quote:
    """Calculate the shingle quote"""

    # removing zero values from the order list
    order = {sku : qty for sku, qty in order.items() if qty > 0}

    #total number of item for delivery charge 
    #(only add the quantity if the bundle property is true to make sure we only charge delivery for bundles )
    total_bundles = sum(qty for sku, qty in order.items() if prices["items"][sku].get("bundle"))

    # using order list to add items as list items to quote
    quote = Quote(gst_rate=prices["tax_gst"], pst_rate=prices["tax_pst"])

    for sku, qty in order.items():
        quote.items.append(RoofingItem(sku, prices["items"][sku].get("name"), qty, prices["items"][sku].get("price")))

    # figure out and add delivery fee
    quote.delivery_fee = calc_delivery_fee(total_bundles, delivery_type, prices)

    return quote


def quote_from_area(prices:dict, data:dict, shingle_type: str = "cambridge") -> Quote:
    """Calculate the shingle quote from area and lengths"""

    # order list of bundles and quantities from area
    order = {
            shingle_type    : units_needed(data["roof_size"].get("area_sqft"), prices["coverage"].get("shingle_sqft")),
            "capping"       : units_needed(data["roof_size"].get("peak_ft"), prices["coverage"].get("capping_ft")), 
            "starter"       : units_needed(data["roof_size"].get("edge_ft"), prices["coverage"].get("starter_ft")),
            "bigfoot"       : units_needed(data["roof_size"].get("area_sqft"), prices["coverage"].get("bigfoot_sqft")),
            "ice_and_water" : units_needed(data["roof_size"].get("edge_ft"), prices["coverage"].get("ice_and_water_ft"))
        }

    # adding accessories to order list
    order.update(data["accessories"])
    
    return build_quote(prices, order, data["delivery_type"])


def quote_from_item_list(prices:dict, data:dict, shingle_type: str = "cambridge") -> Quote:
    """Calculate the shingle quote from a given list of material by the customer"""

    # order list of bundles and quantities from list

    order = data.get("quote_from_list")

    # change bundle from roofing list to shingle type name and keeping insertion order

    order = {
        (shingle_type if sku == "bundles" else sku) : qty 
        for sku, qty in order.items()
    }

    # adding accessories to order list
    order.update(data["accessories"])

    return build_quote(prices, order, data["delivery_type"])

def print_quote(quote: Quote) -> None:
    """Prints the quote into the console using f string formatting"""
    print(f"{'Shingle Quote':^50}")
    print(f"{'':-^50}")
    print(f"{'Product':^30}{'Quantity':^10}{'Cost':>10}")

    # print all list items
    for item in quote.items:
        print(f"{item.name:<30}{item.quantity:^10}{money_format(item.total_price()):>10}")
    

    print(f"{'':-^50}")
    print(f"{'Subtotal':<40}{money_format(quote.subtotal):>10}")
    print(f"{'Delivery Fee(if applicable)':<40}{money_format(quote.delivery_fee):>10}")
    print(f"{'GST(%)':<30}{quote.gst_rate:^10}{money_format(quote.gst_total):>10}") 
    print(f"{'PST(%)':<30}{quote.pst_rate:^10}{money_format(quote.pst_total):>10}")  
    print(f"{'Total':<40}{money_format(quote.total):>10}")


def main():
    """Runs the quote menu until user quits"""

    prices = load_json_list(PRICE_LIST)


    #run the choice loop and check from wrong inputs
    choices = {"a", "l", "r", "q"}
    shingle_types = {"c" : "cambridge", "d" : "dynasty"}

    while True:

        while True:
            print("\nYour options are:")
            print("a - quote from area")   
            print("l - quote from list")  
            print("r - reset order file")  
            print("q - quit")

            choice = input("Choose an option:").strip().lower()

            if choice not in choices:
                print("Please choose a correct option!")
                continue

            break

        #quit the program
        if choice == "q":
            break

        # reset the file
        if choice == "r":
            reset_order_file()
            print("Reset complete, edit the file first and then select one of the options!")
            continue

        

        #Loop to ask for shingle type before checking for type of quote
        while True:
            shingle_type = input("Enter shingle type requested:[c : Cambridge, d : Dynasty]:").strip().lower()

            if(shingle_type not in shingle_types):
                print("Please choose a correct option!")
                continue

            break

        #run quote methods and check for any exceptions with bad input in order.json    
        try:
            data = load_json_list(ORDER_LIST)
            if choice == "a":
                quote = quote_from_area(prices, data, shingle_types[shingle_type])
            else:
                quote = quote_from_item_list(prices, data, shingle_types[shingle_type])
        except (KeyError, TypeError, ValueError) as e:
            print(f"Problem with order.json: {e}")
            continue

        #print the final quote
        print_quote(quote)

        


if __name__ == "__main__" :
    main()