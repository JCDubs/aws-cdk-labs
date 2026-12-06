import json
import os

import boto3
import pytest

from tests.unit.workflow_definition import make_template, workflow_definition

# TestState is an AWS API: these tests need your AWS credentials, but no deployed stack
pytestmark = pytest.mark.skipif(
    not (os.environ.get("AWS_PROFILE") or os.environ.get("AWS_ACCESS_KEY_ID")),
    reason="TestState calls AWS: sign in first",
)


@pytest.fixture(scope="module")
def run_state():
    """Test one state of the workflow with Step Functions' TestState API."""
    client = boto3.client("stepfunctions")
    definition = json.dumps(workflow_definition(make_template()))

    def call(state_name, variables, mock=None):
        options = {"mock": mock} if mock else {}
        return client.test_state(
            definition=definition,
            stateName=state_name,
            input="{}",
            variables=json.dumps(variables),
            inspectionLevel="DEBUG",
            **options,
        )

    return call


def test_big_orders_wait_for_approval(run_state):
    result = run_state("NeedsApproval", {"total": 150})
    assert result["nextState"] == "WaitForApproval"


def test_out_of_stock_orders_are_rejected(run_state):
    result = run_state(
        "CheckStock",
        {"orderId": "order-1", "items": [{"sku": "GADGET", "quantity": 50, "price": 10}]},
        mock={"errorOutput": {"error": "OutOfStock", "cause": "There are only 5 GADGET."}},
    )
    assert result["status"] == "CAUGHT_ERROR"
    assert result["nextState"] == "RejectOrder"


def test_small_orders_are_approved_straight_away(run_state):
    result = run_state("NeedsApproval", {"total": 40})
    assert result["nextState"] == "ApproveOrder"


def test_unanswered_approvals_are_rejected(run_state):
    result = run_state(
        "WaitForApproval",
        {"orderId": "order-2", "total": 150},
        mock={"errorOutput": {"error": "States.Timeout", "cause": "Nobody answered within an hour."}},
    )
    assert result["status"] == "CAUGHT_ERROR"
    assert result["nextState"] == "RejectOrder"
