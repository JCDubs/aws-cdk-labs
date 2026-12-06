from aws_cdk.assertions import Match

from tests.unit.workflow_definition import make_template, workflow_definition


def test_table_is_keyed_on_order_id_and_deleted_with_the_stack():
    make_template().has_resource(
        "AWS::DynamoDB::GlobalTable",
        {
            "Properties": {"KeySchema": [{"AttributeName": "orderId", "KeyType": "HASH"}]},
            "DeletionPolicy": "Delete",
        },
    )


def test_workflow_is_logged_and_traced():
    make_template().has_resource_properties(
        "AWS::StepFunctions::StateMachine",
        {
            "LoggingConfiguration": Match.object_like({"Level": "ALL"}),
            "TracingConfiguration": {"Enabled": True},
        },
    )


def test_stock_checks_retry_when_the_service_is_down():
    states = workflow_definition(make_template())["States"]
    check_item = states["CheckStock"]["ItemProcessor"]["States"]["CheckItem"]
    assert {
        "ErrorEquals": ["StockServiceUnavailable"],
        "IntervalSeconds": 1,
        "MaxAttempts": 3,
        "BackoffRate": 2,
        "JitterStrategy": "FULL",
    } in check_item["Retry"]


def test_out_of_stock_orders_are_rejected():
    catches = workflow_definition(make_template())["States"]["CheckStock"]["Catch"]
    assert catches[0]["ErrorEquals"] == ["OutOfStock"]
    assert catches[0]["Next"] == "RejectOrder"


def test_approval_waits_for_a_task_token():
    wait = workflow_definition(make_template())["States"]["WaitForApproval"]
    assert wait["Resource"].endswith(":states:::sns:publish.waitForTaskToken")
    assert wait["TimeoutSeconds"] == 3600
