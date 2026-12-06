import aws_cdk as cdk
from aws_cdk.assertions import Match, Template

from items_api.items_api_stack import ItemsApiStack


def make_template() -> Template:
    app = cdk.App()
    return Template.from_stack(ItemsApiStack(app, "TestStack"))


def test_table_is_keyed_on_id_and_deleted_with_the_stack():
    make_template().has_resource(
        "AWS::DynamoDB::GlobalTable",
        {
            "Properties": {"KeySchema": [{"AttributeName": "id", "KeyType": "HASH"}]},
            "DeletionPolicy": "Delete",
        },
    )


def test_function_knows_the_table_name_and_is_traced():
    make_template().has_resource_properties(
        "AWS::Lambda::Function",
        {
            "Runtime": "python3.14",
            "Environment": {"Variables": {"TABLE_NAME": Match.any_value()}},
            "TracingConfig": {"Mode": "Active"},
        },
    )


def test_api_has_the_tutorials_four_routes():
    template = make_template()
    template.resource_count_is("AWS::ApiGatewayV2::Route", 4)
    for route_key in ("GET /items", "PUT /items", "GET /items/{id}", "DELETE /items/{id}"):
        template.has_resource_properties("AWS::ApiGatewayV2::Route", {"RouteKey": route_key})


def test_api_logs_every_request():
    make_template().has_resource_properties(
        "AWS::ApiGatewayV2::Stage", {"AccessLogSettings": {"DestinationArn": Match.any_value()}}
    )


def test_no_managed_policies():
    make_template().has_resource_properties("AWS::IAM::Role", {"ManagedPolicyArns": Match.absent()})
