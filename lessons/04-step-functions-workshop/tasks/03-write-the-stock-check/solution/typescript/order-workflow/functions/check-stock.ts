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
