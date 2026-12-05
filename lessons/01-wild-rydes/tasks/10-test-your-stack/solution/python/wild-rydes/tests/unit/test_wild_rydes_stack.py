import aws_cdk as cdk
from aws_cdk.assertions import Match, Template

from wild_rydes.wild_rydes_stack import WildRydesStack


def make_template() -> Template:
    app = cdk.App()
    return Template.from_stack(WildRydesStack(app, "TestStack"))


def test_website_bucket_is_private():
    make_template().has_resource_properties(
        "AWS::S3::Bucket",
        {
            "PublicAccessBlockConfiguration": {
                "BlockPublicAcls": True,
                "BlockPublicPolicy": True,
                "IgnorePublicAcls": True,
                "RestrictPublicBuckets": True,
            }
        },
    )


def test_ride_needs_a_signed_in_rider():
    make_template().has_resource_properties(
        "AWS::ApiGateway::Method",
        {"HttpMethod": "POST", "AuthorizationType": "COGNITO_USER_POOLS"},
    )


def test_rides_are_keyed_by_ride_id():
    make_template().has_resource_properties(
        "AWS::DynamoDB::GlobalTable",
        {"KeySchema": [{"AttributeName": "RideId", "KeyType": "HASH"}]},
    )


def test_function_can_only_put_rides():
    make_template().has_resource_properties(
        "AWS::IAM::Policy",
        {
            "PolicyDocument": {
                "Statement": Match.array_with([Match.object_like({"Action": "dynamodb:PutItem", "Effect": "Allow"})])
            }
        },
    )
