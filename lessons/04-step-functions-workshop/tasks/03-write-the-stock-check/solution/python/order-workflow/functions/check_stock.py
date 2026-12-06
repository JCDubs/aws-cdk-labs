# A pretend stock service: how many of each product the warehouse holds
STOCK = {"WIDGET": 100, "GADGET": 5}


class OutOfStock(Exception):
    """Not enough stock. Step Functions sees the class name as the error."""


class StockServiceUnavailable(Exception):
    """The stock service didn't answer. Worth trying again."""


def handler(event, context):
    sku = event["sku"]
    quantity = event["quantity"]
    if sku == "FLAKY":
        raise StockServiceUnavailable("The stock service didn't answer.")
    in_stock = STOCK.get(sku, 0)
    if quantity > in_stock:
        raise OutOfStock(f"The order wants {quantity} {sku}, but there are only {in_stock}.")
    return {"sku": sku, "quantity": quantity, "inStock": in_stock}
