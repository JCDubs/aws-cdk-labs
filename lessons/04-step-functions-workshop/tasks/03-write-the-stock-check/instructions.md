## Write the stock check

The error-handling tutorial starts with a Lambda function that throws a custom error. Yours is a pretend stock service. It throws two kinds of error, and Step Functions will treat them differently:

- **`OutOfStock`**: the warehouse doesn't have enough. Trying again won't help, so the workflow will **catch** it and reject the order.
- **`StockServiceUnavailable`**: the service didn't answer. That might pass, so the workflow will **retry** it.

The stock is hard-coded: 100 `WIDGET`, 5 `GADGET`, and nothing else. The product `FLAKY` always fails, so you can watch the retries.

::: python
Create the file `order-workflow/functions/check_stock.py` (a new `functions` folder beside `app.py`):

```python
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
```

### How Step Functions names the error

When a Python handler raises an exception, Lambda reports its **class name** as the error type: `OutOfStock`. Step Functions uses that name to decide whether to retry or catch. So the class name is part of the contract between your function and your workflow: rename it, and the workflow stops recognising it.
:::
::: typescript
Create the file `order-workflow/functions/check-stock.ts` (a new `functions` folder beside `lib`):

```typescript
// A pretend stock service: how many of each product the warehouse holds
const STOCK: Record<string, number> = { WIDGET: 100, GADGET: 5 };

// Not enough stock. Step Functions sees the error's name as the error.
class OutOfStock extends Error {
  constructor(message: string) {
    super(message);
    this.name = "OutOfStock";
  }
}

// The stock service didn't answer. Worth trying again.
class StockServiceUnavailable extends Error {
  constructor(message: string) {
    super(message);
    this.name = "StockServiceUnavailable";
  }
}

export const handler = async (event: { sku: string; quantity: number }) => {
  const { sku, quantity } = event;
  if (sku === "FLAKY") {
    throw new StockServiceUnavailable("The stock service didn't answer.");
  }
  const inStock = STOCK[sku] ?? 0;
  if (quantity > inStock) {
    throw new OutOfStock(`The order wants ${quantity} ${sku}, but there are only ${inStock}.`);
  }
  return { sku, quantity, inStock };
};
```

### How Step Functions names the error

When a Node.js handler throws, Lambda reports the error's **`name`** as the error type. A class that extends `Error` is still called `"Error"` unless you set `this.name`, which is why the tutorial's function sets `this.name = 'CustomError'`. Step Functions uses that name to decide whether to retry or catch. So the name is part of the contract between your function and your workflow: change it, and the workflow stops recognising it.
:::

The handler takes **one item**, not the whole order. The workflow's Map state will call it once per item, so the function stays small and knows nothing about orders.

Press **Check**. It calls your handler with 2 `WIDGET`, 50 `GADGET` and a `FLAKY`, and looks at what comes back.
