"""RequestUnicorn: sends a unicorn to a signed-in rider and records the ride."""

import json
import os
import random
import uuid
from datetime import UTC, datetime

import boto3

rides = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])

FLEET = [
    {"Name": "Bucephalus", "Color": "Golden", "Gender": "Male"},
    {"Name": "Shadowfax", "Color": "White", "Gender": "Male"},
    {"Name": "Rocinante", "Color": "Yellow", "Gender": "Female"},
]


def handler(event, context):
    # API Gateway checked the rider's token; these are the claims inside it
    rider = event["requestContext"]["authorizer"]["claims"]["cognito:username"]
    pickup = json.loads(event["body"])["PickupLocation"]

    ride_id = str(uuid.uuid4())
    unicorn = random.choice(FLEET)
    print(f"Ride {ride_id}: {unicorn['Name']} picks up {rider} at {pickup}")

    rides.put_item(
        Item={
            "RideId": ride_id,
            "User": rider,
            "Unicorn": unicorn,
            "UnicornName": unicorn["Name"],
            "RequestTime": datetime.now(UTC).isoformat(),
        }
    )

    return {
        "statusCode": 201,
        "headers": {"Access-Control-Allow-Origin": os.environ["ALLOWED_ORIGIN"]},
        "body": json.dumps({"RideId": ride_id, "Unicorn": unicorn, "Eta": "30 seconds", "Rider": rider}),
    }
