import json
import os
from datetime import UTC, datetime

import boto3
from aws_lambda_powertools import Logger
from aws_lambda_powertools.utilities.batch import BatchProcessor, EventType, process_partial_response
from aws_lambda_powertools.utilities.data_classes.sqs_event import SQSRecord

logger = Logger()
processor = BatchProcessor(event_type=EventType.SQS)
table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])


def save_favourite(record: SQSRecord) -> None:
    """Save one message. Raising an error marks just this message as failed."""
    favourite = json.loads(record.body)
    user_id = favourite.get("userId")
    property_id = favourite.get("propertyId")
    if not user_id or not property_id:
        raise ValueError("A favourite needs a userId and a propertyId.")
    table.put_item(
        Item={
            "userId": user_id,
            "itemId": f"favourite#{property_id}",
            "propertyId": property_id,
            "addedAt": datetime.now(UTC).isoformat(),
        }
    )
    logger.info("Saved a favourite", user_id=user_id, property_id=property_id)


@logger.inject_lambda_context
def handler(event, context):
    # Process each message in the batch, and tell SQS which ones failed
    return process_partial_response(event=event, record_handler=save_favourite, processor=processor, context=context)
