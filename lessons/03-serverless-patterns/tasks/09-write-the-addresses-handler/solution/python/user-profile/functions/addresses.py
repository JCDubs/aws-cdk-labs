import os
from datetime import UTC, datetime

import boto3
from aws_lambda_powertools import Logger

logger = Logger()
table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])
FIELDS = ("userId", "addressId", "line1", "city", "postcode")


@logger.inject_lambda_context
def handler(event, context):
    # EventBridge puts what the API received in the event's detail
    address = event["detail"]
    missing = [field for field in FIELDS if not address.get(field)]
    if missing:
        raise ValueError(f"The address is missing {', '.join(missing)}.")
    table.put_item(
        Item={
            **{field: address[field] for field in FIELDS},
            "itemId": f"address#{address['addressId']}",
            "addedAt": datetime.now(UTC).isoformat(),
        }
    )
    logger.info("Saved an address", user_id=address["userId"], address_id=address["addressId"])
