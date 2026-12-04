import aws_cdk as cdk
from aws_cdk.assertions import Match, Template

from hello_cdk.hello_cdk_stack import HelloCdkStack


def make_template() -> Template:
    app = cdk.App()
    return Template.from_stack(HelloCdkStack(app, "TestStack"))


def test_function_says_hello():
    template = make_template()
    template.resource_count_is("AWS::Lambda::Function", 1)
    template.has_resource_properties(
        "AWS::Lambda::Function",
        {"Runtime": "python3.14", "Code": {"ZipFile": Match.string_like_regexp("Hello")}},
    )


def test_function_has_a_public_url():
    make_template().has_resource_properties("AWS::Lambda::Url", {"AuthType": "NONE"})


def test_logs_are_kept_for_a_week():
    make_template().has_resource_properties("AWS::Logs::LogGroup", {"RetentionInDays": 7})


def test_no_managed_policies():
    make_template().has_resource_properties("AWS::IAM::Role", {"ManagedPolicyArns": Match.absent()})
